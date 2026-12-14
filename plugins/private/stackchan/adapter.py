"""`buddy` as a Hermes gateway platform: the robot's ears and mouth.

Modelled on placek/buddy's `hermes/plugins/voice/adapter.py`, which is already a correct
``BasePlatformAdapter`` -- but that one is send-only ("It has no inbox: nothing arrives here"),
because the bridge owned the conversation. Here the conversation is Hermes': a clip arrives as
``MessageType.VOICE``, Hermes transcribes it on the way in (deterministically -- there is no STT
tool to forget), the agent answers, and auto-TTS synthesises the reply before it is sent.

``send_voice`` MUST be overridden and that is not a style note. There is no adapter capability
check anywhere in the auto-TTS gates: the base class synthesises first and then falls through to
``_send_media_fallback_notice``, which posts TEXT. An adapter without this override pays for the
synthesis and the robot stays silent.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, Optional

from gateway.config import Platform, PlatformConfig
from gateway.platforms.base import BasePlatformAdapter, SendResult, cache_audio_from_bytes_async
from gateway.platforms.event import MessageEvent, MessageType

from . import device, http_api, settings, speech_text

logger = logging.getLogger(__name__)

PLATFORM = "buddy"
#: No chunking. ``truncate_message`` appends "(1/3)" part indicators and this platform reads
#: what it is handed OUT LOUD -- the robot would announce its own pagination. Length is the
#: agent's problem (SOUL.md: two or three sentences), not the transport's.
MAX_MESSAGE_LENGTH = 0
#: One desk, one robot, one conversation.
CHAT_ID = "stackchan"


def check_requirements() -> bool:
    """Nothing to install: a socket and the standard library."""
    return True


class StackchanAdapter(BasePlatformAdapter):
    """Voice in, voice out, plus the command queue the device polls."""

    MAX_MESSAGE_LENGTH = MAX_MESSAGE_LENGTH

    def __init__(self, platform_config: PlatformConfig) -> None:
        super().__init__(config=platform_config, platform=Platform(PLATFORM))
        self._cfg = settings.load()
        self._window = device.TurnWindow()
        self._queue = device.CommandQueue(limit=int(self._cfg["queue_limit"]))
        self._telemetry: Dict[str, Any] = {}
        self._api: Optional[http_api.DeviceAPI] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._reply_at = 0.0

    # -- lifecycle ----------------------------------------------------------

    async def connect(self, *, is_reconnect: bool = False) -> bool:
        """Open the socket the robot calls. Unlike buddy's adapter this one really does
        connect to something -- itself -- so a failure here is a bound-port failure and worth
        reporting as one."""
        self._loop = asyncio.get_running_loop()
        self._api = http_api.DeviceAPI(
            self._cfg, on_turn=self._on_turn, on_reply=self._on_reply,
            on_commands=self._queue.drain, on_telemetry=self._telemetry.update,
            on_interrupt=self._window.interrupt)
        try:
            self._api.start()
        except OSError as exc:
            logger.error("[buddy] could not bind %s:%s -- %s",
                         self._cfg["bind"], self._cfg["port"], exc)
            self._api = None
            return False
        self._mark_connected()
        return True

    async def disconnect(self) -> None:
        if self._api is not None:
            self._api.stop()
            self._api = None

    # -- inbound ------------------------------------------------------------

    def _on_turn(self, audio: bytes) -> bool:
        """Called on the HTTP thread. Returns False when a turn is already running.

        The window check happens HERE rather than in the handler so that a refused clip costs
        no audio cache entry and no event: the device records whenever somebody speaks, and a
        person talking over the answer is the normal case, not an error.
        """
        if not self._window.begin():
            return False
        loop = self._loop
        if loop is None:                                   # pragma: no cover - connect() sets it
            self._window.finish()
            return False
        asyncio.run_coroutine_threadsafe(self._handle_clip(audio), loop)
        return True

    async def _handle_clip(self, audio: bytes) -> None:
        try:
            # A module-level function, not a method, and the async variant because we are in
            # a coroutine -- the same pair the telegram adapter uses (adapter.py:6096). Calling
            # it as `self.cache_audio_from_bytes` raises AttributeError inside this try, which
            # would drop EVERY clip and log it as "the turn fell over".
            path = await cache_audio_from_bytes_async(audio, ext=".wav")
            event = MessageEvent(
                text="",
                message_type=MessageType.VOICE,     # the ONLY type Hermes auto-transcribes
                source=self.build_source(CHAT_ID, chat_name="Stack-chan", chat_type="dm"),
                media_urls=[str(path)],
                media_types=["audio/wav"])
            await self.handle_message(event)
        except Exception as exc:                           # noqa: BLE001 - never wedge the window
            logger.error("[buddy] the turn fell over: %s", exc, exc_info=True)
            self._window.finish()

    def _on_reply(self) -> Optional[str]:
        """The finished audio, once, and only while it is still worth hearing."""
        path = self._window.take_reply()
        if path and (time.monotonic() - self._reply_at) > float(self._cfg["reply_ttl_s"]):
            logger.info("[buddy] dropped a reply the robot never collected")
            return None
        return path

    # -- outbound -----------------------------------------------------------

    async def send_voice(self, chat_id: str, audio_path: str, caption: Optional[str] = None,
                         reply_to: Optional[str] = None,
                         metadata: Optional[Dict[str, Any]] = None, **kwargs: Any) -> SendResult:
        """Hand the synthesised answer to the device. THE override that makes voice work."""
        self._reply_at = time.monotonic()
        self._window.offer_reply(str(audio_path))
        self._window.finish()
        self._queue.put({"type": "speak"})
        return SendResult(success=True)

    async def send(self, chat_id: str, content: str, reply_to: Optional[str] = None,
                   metadata: Optional[Dict[str, Any]] = None) -> SendResult:
        """Text, which for this platform means "something that is not the spoken answer".

        Two real cases: the silence token, and a reply that auto-TTS declined. Either way the
        window has to be released -- a turn that ends in text and never calls send_voice would
        otherwise leave the robot deaf until the next restart.
        """
        text, emotion = speech_text.split_expression(content or "")
        if emotion:
            self._queue.put({"type": "face", "emotion": emotion})
        self._window.finish()
        if speech_text.is_silence(text):
            logger.info("[buddy] the agent chose to say nothing")
            return SendResult(success=True)
        logger.info("[buddy] text reply with no audio: %r", text[:80])
        return SendResult(success=True)

    def prepare_tts_text(self, text: str) -> str:
        """What auto-TTS synthesises. The base class returns the reply unchanged; this strips
        the markdown, bullets, emoji and stray body tags that a speaker cannot pronounce."""
        return speech_text.for_speech(speech_text.split_expression(text or "")[0])

    async def send_typing(self, chat_id: str, metadata=None) -> None:
        """A robot that is about to talk shows it with its face, not a spinner."""
        return None

    async def get_chat_info(self, chat_id: str) -> Dict[str, Any]:
        return {"name": "Stack-chan", "type": "dm"}


def register_platform(ctx) -> None:
    ctx.register_platform(
        name=PLATFORM, label="Stack-chan",
        adapter_factory=lambda platform_config: StackchanAdapter(platform_config),
        check_fn=check_requirements, required_env=[],
        max_message_length=MAX_MESSAGE_LENGTH, emoji="🤖", pii_safe=True,
        platform_hint=(
            "Twoja odpowiedź zostanie wypowiedziana na głos przez małą figurkę na biurku. "
            "Dwa, trzy zdania. Bez list, bez formatowania, bez emoji."))
