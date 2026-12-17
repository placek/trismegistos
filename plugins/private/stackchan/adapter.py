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

Two more overrides, both earning their keep against measured behaviour rather than taste:

* ``_synthesize_auto_tts`` asks for a ``.wav``. The base builds ``.ogg`` for the four Opus
  platforms and ``.mp3`` for everyone else (``base.py:202-218``), so this platform was being
  handed an MP3 and serving it as ``audio/wav`` -- which an ESP32 cannot decode. Piper writes a
  WAV and ffmpeg converts it (``speech/synthesis/delivery.py:232-244``); requesting ``.wav``
  makes ``_finalize_wav_output`` return early, so the robot gets piper's own bytes at piper's
  own rate and the stack pays for no conversion at all.
* ``send_voice`` reads the BYTES before returning. The file it is handed is deleted in a
  ``finally`` the moment it returns (``base.py:4300-4307``), so a path kept here is a path to
  nothing by the time the device asks.
"""
from __future__ import annotations

import asyncio
import re
import logging
from typing import Any, Dict, Optional, Tuple

from gateway.config import Platform, PlatformConfig
from gateway.platforms.base import BasePlatformAdapter, SendResult, cache_audio_from_bytes_async
from gateway.platforms.event import MessageEvent, MessageType

from . import announcer, audio, body, device, heard, http_api, settings, speech_text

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


def _forget_clip(path: str) -> None:
    """Remove a cached clip no turn will ever read. Never raises: a file that is already gone
    is the normal case when two drops race, and a cache that cannot be written to is Hermes'
    problem rather than this turn's."""
    import os
    try:
        os.remove(path)
    except OSError:
        pass


class StackchanAdapter(BasePlatformAdapter):
    """Voice in, voice out, plus the command queue the device polls."""

    MAX_MESSAGE_LENGTH = MAX_MESSAGE_LENGTH

    def __init__(self, platform_config: PlatformConfig) -> None:
        super().__init__(config=platform_config, platform=Platform(PLATFORM))
        self._cfg = settings.load()
        self._window = device.TurnWindow(turn_ttl_s=float(self._cfg["turn_ttl_s"]),
                                         reply_ttl_s=float(self._cfg["reply_ttl_s"]))
        self._queue = device.CommandQueue(limit=int(self._cfg["queue_limit"]))
        self._telemetry: Dict[str, Any] = {}
        self._clips = device.ClipStore()
        self._announcer = announcer.Announcer(
            self._cfg.get("announce") or {}, offer_clip=self.offer_clip,
            queue_clip=self.queue_clip, queue_face=self.queue_face,
            is_busy=lambda: self._window.busy)
        self._api: Optional[http_api.DeviceAPI] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        #: Whether this turn already handed over audio, so ``send`` knows it is the tail of a
        #: spoken turn rather than a text-only one. Both run on every voice turn.
        self._spoke = False

    # -- lifecycle ----------------------------------------------------------

    async def connect(self, *, is_reconnect: bool = False) -> bool:
        """Open the socket the robot calls. Unlike buddy's adapter this one really does
        connect to something -- itself -- so a failure here is a bound-port failure and worth
        reporting as one."""
        self._loop = asyncio.get_running_loop()
        self._api = http_api.DeviceAPI(
            self._cfg, on_turn=self._on_turn, on_reply=self._on_reply,
            on_commands=self._queue.drain, on_telemetry=self._telemetry.update,
            on_interrupt=self._window.interrupt, on_wait=self._queue.wait,
            is_busy=lambda: self._window.busy, on_clip=self._clips.take,
            on_announce=self._on_announce)
        try:
            self._api.start()
        except OSError as exc:
            logger.error("[buddy] could not bind %s:%s -- %s",
                         self._cfg["bind"], self._cfg["port"], exc)
            self._api = None
            return False
        # The body toolset reaches the device through here; registration happened at plugin
        # load, when there was no adapter to hand it.
        body.attach(self)
        self._mark_connected()
        return True

    async def disconnect(self) -> None:
        body.detach()
        if self._api is not None:
            self._api.stop()
            self._api = None

    # -- what the body toolset needs, and nothing more -----------------------

    @property
    def telemetry(self) -> Dict[str, Any]:
        """Whatever the bridge last posted to /telemetry. Interpreted on that side, where the
        liveness signal is; see `body.Body.battery`."""
        return self._telemetry

    def offer_clip(self, wav: bytes, rate: int, channels: int = 1) -> str:
        """Park audio for the device to fetch, outside the turn window. Returns its id."""
        return self._clips.put(wav, rate, channels)

    def queue_clip(self, clip_id: str) -> None:
        self._queue.put({"type": "speak", "url": f"/clip/{clip_id}"})

    def queue_face(self, emotion: str) -> None:
        self._queue.put_first({"type": "face", "emotion": emotion})

    def _on_announce(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """``POST /announce``: a line the rest of the stack pushed at this speaker.

        Runs on the HTTP thread, like every other hook here, and does not touch the event
        loop: synthesis is a subprocess and the clip store is a lock, so there is nothing
        here that needs to be on Hermes' loop -- and a trigger waiting on a loop that is
        busy answering a turn would be waiting for exactly the thing it defers to.
        """
        return self._announcer.submit(str(payload.get("text") or ""),
                                      kind=str(payload.get("kind") or ""),
                                      key=str(payload.get("key") or ""))

    # -- inbound ------------------------------------------------------------

    def _on_turn(self, audio: bytes) -> bool:
        """Called on the HTTP thread. Returns False when a turn is already running.

        The window check happens HERE rather than in the handler so that a refused clip costs
        no audio cache entry and no event: the device records whenever somebody speaks, and a
        person talking over the answer is the normal case, not an error.
        """
        if not self._window.begin():
            return False
        self._spoke = False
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
            source = self.build_source(CHAT_ID, chat_name="Stack-chan", chat_type="dm")

            # The gate. The wake word fires on doors, coughs and the television, and each of
            # those used to become a turn whose transcript core replaced with "came through
            # empty or inaudible", which the model dutifully read out as "nie słyszę" -- a
            # dozen an hour, each one also a line in the chat. Transcribe first; start a turn
            # only if there were words. See `heard.py` for what is and is not dropped.
            verdict = await heard.at_the_gate(
                path, adapter=self, source=source, cfg=self._cfg.get("gate") or {})
            if verdict.drop:
                logger.info("[buddy] nothing was said (%s) -- no turn", verdict.reason)
                # Both halves matter. The clip is removed because nothing will ever read it
                # (core's own gate does the same with the clips it fetched only to check), and
                # the window is released because `_on_turn` took it -- leaving it held answers
                # 409 to every later clip until `turn_ttl_s`, which is this plugin's oldest bug.
                await asyncio.to_thread(_forget_clip, path)
                self._window.finish()
                return
            if verdict.transcript:
                # One STT call per clip: the turn reuses this instead of transcribing again.
                heard.remember(path, verdict.transcript)
            # And kept for the length of this turn, because the one thing that must never be
            # spoken out of this speaker is the sentence that was just said into it. See
            # `_is_the_question_back`.
            self._heard = verdict.transcript or ""

            event = MessageEvent(
                text="",
                message_type=MessageType.VOICE,     # the ONLY type Hermes auto-transcribes
                source=source,
                media_urls=[str(path)],
                media_types=["audio/wav"])
            logger.info("[buddy] handing %d bytes of speech to Hermes", len(audio))
            await self.handle_message(event)
            # `handle_message` reports its disposition on the event rather than by raising: it
            # has several silent early returns (no handler installed, an unresolved identity, a
            # session key that does not match an internal route). Not reading it is how a clip
            # Hermes declined left this window BUSY until the wedge-breaker, with nothing in any
            # log to say so -- every later clip answered 409 and the robot looked deaf.
            if not getattr(event, "_gateway_accepted", False):
                logger.error("[buddy] Hermes did not accept the clip -- no turn will run, and "
                             "no reply will arrive. The window is being released.")
                self._window.finish()
        except Exception as exc:                           # noqa: BLE001 - never wedge the window
            logger.error("[buddy] the turn fell over: %s", exc, exc_info=True)
            self._window.finish()

    @staticmethod
    def _bare(text: str) -> str:
        """Letters and single spaces, lowercased: enough to tell two renderings of the same
        sentence apart from two different sentences, and blind to the quotes, the punctuation
        and the `[User sent audio: ...]` tail a mirrored message carries."""
        text = re.sub(r"\[User sent audio:[^\]]*\]", " ", text or "")
        text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
        return " ".join(text.lower().split())

    def _is_the_question_back(self, text: str) -> bool:
        """Is this text the sentence this turn was asked?

        Reported from the room on 2026-12-17 and reproduced with the bridge out of the path:
        about two seconds after a clip arrives -- before the agent has answered at all -- this
        platform is handed the transcript as something to say, synthesises it, and offers it as
        the reply. The real answer arrives a second or two later, into a slot the device has
        already emptied, so the robot repeats you and the answer shows up only in the chat.

        Which caller does it is still unidentified: the early offer runs inside a scope where
        INFO logging is suppressed, so neither `send_voice` nor the fallback in `send` leaves a
        line. What is certain is that it carries the words of the question, and those are the
        one thing this speaker must never say. Comparison is on the words alone, because the
        audio is a fresh synthesis rather than a copy of the clip -- 0.22 of outline difference
        when measured, which no audio comparison would have caught.
        """
        heard = self._bare(getattr(self, "_heard", ""))
        said = self._bare(text)
        if not heard or not said:
            return False
        return said == heard or (len(said) > 12 and (said in heard or heard in said))

    def _on_reply(self) -> Optional[device.Reply]:
        """The finished audio, once. Freshness is the window's business, not the socket's."""
        return self._window.take_reply()

    # -- outbound -----------------------------------------------------------

    async def _synthesize_auto_tts(self, text_content: str,
                                   source: Optional[Any] = None) -> Tuple[list, Optional[str]]:
        """Auto-TTS, into a ``.wav`` rather than the base class's ``.mp3``.

        The base passes ``build_auto_tts_output_path``, which knows about Opus platforms and
        nothing else; the injected ``output_path_for`` is the seam. Asking for WAV is what keeps
        piper's bytes unconverted -- see this module's docstring.
        """
        from gateway.platforms.base_auto_tts import synthesize_auto_tts
        return await synthesize_auto_tts(self, text_content, source, audio.wav_output_path)

    async def send_voice(self, chat_id: str, audio_path: str, caption: Optional[str] = None,
                         reply_to: Optional[str] = None,
                         metadata: Optional[Dict[str, Any]] = None, **kwargs: Any) -> SendResult:
        """Hand the synthesised answer to the device. THE override that makes voice work.

        Reads the file HERE. It is removed as soon as this returns, so the window takes bytes.
        """
        try:
            with open(audio_path, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            logger.error("[buddy] could not read the synthesised reply: %s", exc)
            self._window.finish()
            return SendResult(success=False, error=str(exc))

        wav, rate, channels = await asyncio.to_thread(audio.as_wav, raw)
        if not wav:
            logger.error("[buddy] the synthesised reply was not audio this robot can play")
            self._window.finish()
            return SendResult(success=False, error="unplayable audio")

        logger.info("[buddy] reply ready: %d bytes of WAV at %d Hz", len(wav), rate)
        self._spoke = True
        self._window.offer_reply(wav, rate, channels)
        self._window.finish()
        self._queue.put({"type": "speak"})
        return SendResult(success=True)

    async def send(self, chat_id: str, content: str, reply_to: Optional[str] = None,
                   metadata: Optional[Dict[str, Any]] = None) -> SendResult:
        """Text, which for this platform means "something that is not the spoken answer".

        It runs on EVERY voice turn, right after ``send_voice`` (``base.py:4323-4326``), because
        ``voice_reply_consumed`` takes the turn out of ``voice_only``. So the first thing it
        does is recognise that tail: the expression it carries is the only place the emotion
        appears -- ``caption`` is None for every platform but Telegram -- and it goes to the
        FRONT of the queue, so the face is on before the mouth moves.

        The two real text-only cases are left: the silence token, and a reply auto-TTS declined.
        Either way the window has to be released, or a turn that ends in text and never calls
        ``send_voice`` leaves the robot deaf.
        """
        text, emotion = speech_text.split_expression(content or "")
        if self._is_the_question_back(text):
            logger.warning("[buddy] refusing to say the question back: %r", text[:60])
            self._window.finish()
            return SendResult(success=True)
        if self._spoke:
            self._spoke = False
            if emotion:
                self._queue.put_first({"type": "face", "emotion": emotion})
            return SendResult(success=True)
        # Released AFTER the decision about audio, never before it. Releasing first and
        # synthesising afterwards leaves a second or more in which the window reads idle with
        # no reply in it, and a client that believes `X-Buddy-Turn` gives up there. Measured at
        # 100 ms through a turn that worked: idle at 0.99 s, answer at 2.21 s.
        if emotion:
            self._queue.put({"type": "face", "emotion": emotion})
        if speech_text.is_silence(text):
            logger.info("[buddy] the agent chose to say nothing")
            self._window.finish()
            return SendResult(success=True)

        # A reply with no audio reaches a robot that cannot read. Auto-TTS declines more often
        # than its gates suggest -- measured on the live gateway, overlapping turns produced
        # "text reply with no audio" for replies that were perfectly good sentences -- so the
        # mouth is opened here rather than left shut. This is the one guarantee the old bridge
        # made that Hermes does not: a turn that produced words always produces speech.
        spoken = speech_text.for_speech(text)
        wav, rate, channels = await asyncio.to_thread(audio.synthesize, spoken) if spoken \
            else (b"", 0, 0)
        if wav:
            logger.info("[buddy] auto-TTS declined; synthesised %d bytes here instead", len(wav))
            self._window.offer_reply(wav, rate, channels)
            self._window.finish()
            self._queue.put({"type": "speak"})
            return SendResult(success=True)

        logger.warning("[buddy] a text reply this robot cannot speak: %r", text[:80])
        self._window.finish()
        return SendResult(success=True)

    def prepare_tts_text(self, text: str) -> str:
        """What auto-TTS synthesises. The base class returns the reply unchanged; this strips
        the markdown, bullets, emoji and stray body tags that a speaker cannot pronounce.

        And returns nothing at all for the question itself, which is the other way the echo
        reaches the speaker: an empty string here is auto-TTS declining, which this adapter
        already handles."""
        if self._is_the_question_back(text):
            logger.warning("[buddy] refusing to synthesise the question back: %r", (text or "")[:60])
            return ""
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
        # THE flag that makes an inbound clip reach the agent, and it took an afternoon to
        # find because its absence is a `logger.debug` and nothing else.
        #
        # `_hm_admit_event` authorizes every non-internal event, and an unauthorized one with
        # no `user_id` is dropped with "Ignoring message with no user_id" and a bare `return
        # None` (run_inbound.py:235-240). This source HAS no user_id -- there is no person
        # behind it to allowlist or pair, only a figurine -- so every clip was admitted by the
        # adapter, dropped by the runner, and left the turn window busy with no reply, no
        # session, and no line above DEBUG to say why.
        #
        # `trusted_inbound` is the registry's answer to exactly that shape: "every inbound
        # event is produced by the service the adapter authenticated to (an event bus, not a
        # person), so user allowlists and pairing do not apply" (platform_registry.py:123).
        # It is refused for a core platform and allowed here because `buddy` is not one.
        #
        # What it costs, stated plainly: the socket becomes the trust boundary. It binds
        # loopback, buddy's bridge is its only client, and the LAN hop in front of it carries
        # `BRIDGE_TOKEN`. Put a token in stackchan.yaml too if this ever faces the wire again.
        trusted_inbound=True,
        platform_hint=(
            "Twoja odpowiedź zostanie wypowiedziana na głos przez małą figurkę na biurku. "
            "Dwa, trzy zdania. Bez list, bez formatowania, bez emoji."))
