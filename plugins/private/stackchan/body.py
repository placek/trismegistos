"""The body as a toolset: a line the agent chose to say, and what the robot reports about itself.

Three tools, and the profile carries three toolsets on purpose -- tool schemas were measured at
10,918 of 14,882 prompt tokens on this model, so each one has to say what it buys:

* ``stackchan_say`` is the only way for the agent to speak outside a turn. Everything else it
  says is an answer to something; a scheduled job's reminder and a line interjected while a long
  tool call runs are neither.
* ``stackchan_status`` is the only window onto a device that cannot be watched over serial --
  opening the ESP32-S3's USB port resets it into the ROM loader, so boot-time hardware results
  and the live loop stage arrive over HTTP or not at all.
* ``stackchan_battery`` exists because one number is genuinely ambiguous and the model cannot
  disambiguate it. See the schema.

The adapter is reached through a module-level handle rather than passed in, because
``register_tool`` happens at plugin load and the adapter is built later by the gateway. A
singleton is honest here: one robot, one desk, one conversation.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, Optional

from . import audio, speech_text

logger = logging.getLogger("hermes_plugins.private__stackchan.body")

#: The connected adapter, or None while the gateway has not built one. Set in ``connect``.
_adapter: Optional[Any] = None


def attach(adapter: Any) -> None:
    global _adapter
    _adapter = adapter


def detach() -> None:
    global _adapter
    _adapter = None


SAY_SCHEMA = {
    "description": (
        "Say one short line out loud, now, without waiting to be asked. For a reminder or a "
        "remark while something else is running. Do NOT use it to answer a question -- the "
        "answer is spoken already, and this would say it twice."),
    "parameters": {
        "type": "object",
        "properties": {
            "text": {
                "type": "string",
                "description": "Polish, one or two sentences. No lists, no markdown, no emoji.",
            },
        },
        "required": ["text"],
    },
}

STATUS_SCHEMA = {
    "description": (
        "What the robot last reported about itself: whether it is reachable, which firmware it "
        "runs, whether its servos and lamp came up, and where its main loop is."),
    "parameters": {"type": "object", "properties": {}},
}

BATTERY_SCHEMA = {
    "description": (
        "Power, interpreted rather than relayed. TRUST the `state` field over `percent`: this "
        "robot reports 0% while sitting on a USB cable in perfect health, and `state` of "
        "`usb_no_battery` means exactly that -- no cell is fitted, nothing is wrong, and it is "
        "not about to die. `low` is only ever true for a cell that is really discharging."),
    "parameters": {"type": "object", "properties": {}},
}

#: What the robot is told when nothing is listening. Not an error: the gateway outlives the
#: bridge and the device, and the agent asking after a robot that is unplugged is reasonable.
_NO_DEVICE = {"connected": False, "reason": "nikt nie zgłosił się jako urządzenie"}


class Body:
    """Handlers. One instance, held by the registration, so tests can build their own."""

    def say(self, args: Dict[str, Any], **_: Any) -> str:
        text, emotion = speech_text.split_expression(str(args.get("text") or ""))
        spoken = speech_text.for_speech(text)
        if not spoken or speech_text.is_silence(text):
            # The agent asked to speak and then said nothing worth speaking. Not an error.
            return json.dumps({"spoken": False, "reason": "nie zostało nic do powiedzenia"},
                              ensure_ascii=False)
        if _adapter is None:
            return json.dumps({"spoken": False, **_NO_DEVICE}, ensure_ascii=False)

        wav, rate, channels = _synthesize(spoken)
        if not wav:
            return json.dumps({"spoken": False, "reason": "synteza mowy nie odpowiedziała"},
                              ensure_ascii=False)

        clip_id = _adapter.offer_clip(wav, rate, channels)
        if emotion:
            # Ahead of the clip, so the expression is on before the mouth moves.
            _adapter.queue_face(emotion)
        _adapter.queue_clip(clip_id)
        return json.dumps({"spoken": True, "text": spoken, "expression": emotion},
                          ensure_ascii=False)

    def status(self, _args: Dict[str, Any], **__: Any) -> str:
        if _adapter is None:
            return json.dumps(_NO_DEVICE, ensure_ascii=False)
        return json.dumps(_adapter.telemetry.get("device") or _NO_DEVICE, ensure_ascii=False)

    def battery(self, _args: Dict[str, Any], **__: Any) -> str:
        """Reported by the bridge, which interpreted it.

        The interpretation is NOT repeated here, and that is the point. The bridge sees the
        `X-Buddy-Battery` header on every call the device makes and knows whether it is still
        answering; this side sees whatever last arrived. Two readings of one gauge drift, and
        the one with the liveness signal is the one that can tell a flat cell from no cell.
        """
        if _adapter is None:
            return json.dumps({"state": "unknown", **_NO_DEVICE}, ensure_ascii=False)
        reported = _adapter.telemetry.get("battery")
        if not reported:
            return json.dumps({"state": "unknown", "reason": "urządzenie nic jeszcze nie zgłosiło"},
                              ensure_ascii=False)
        return json.dumps(reported, ensure_ascii=False)


def _synthesize(text: str) -> tuple[bytes, int, int]:
    """One line through Hermes' own TTS, as WAV bytes.

    Asks for a ``.wav`` for the same reason the adapter does: piper writes one and ffmpeg only
    converts it because the requested extension says to. Synchronous because ``register_tool``
    handlers are, and because piper on CPU is ~0.2 s per sentence -- measured on this host, for
    the two or three sentences SOUL.md allows.
    """
    from tools.tts_tool import text_to_speech_tool

    path = audio.wav_output_path()
    try:
        result = json.loads(text_to_speech_tool(text=text, output_path=path))
        if not result.get("success", True):
            logger.warning("[buddy] stackchan_say got no audio: %s", result.get("error"))
            return b"", 0, 0
        written = (result.get("file_paths") or [result.get("file_path")] or [path])[0] or path
        with open(written, "rb") as handle:
            raw = handle.read()
    except (OSError, ValueError) as exc:
        logger.warning("[buddy] stackchan_say could not synthesise: %s", exc)
        return b"", 0, 0
    finally:
        for leftover in {path, locals().get("written")}:
            if leftover:
                try:
                    os.remove(leftover)
                except OSError:
                    pass
    return audio.as_wav(raw)


def register(ctx, body: Body | None = None) -> Body:
    """Register into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes
    collapses the tool list to that toolset, so a tool anywhere else disappears."""
    body = body or Body()
    ctx.register_tool(name="stackchan_say", toolset="coding", schema=SAY_SCHEMA,
                      handler=body.say, description="Say a line out loud.", emoji="🗣️")
    ctx.register_tool(name="stackchan_status", toolset="coding", schema=STATUS_SCHEMA,
                      handler=body.status, description="What the robot reports.", emoji="🤖")
    ctx.register_tool(name="stackchan_battery", toolset="coding", schema=BATTERY_SCHEMA,
                      handler=body.battery, description="Power, interpreted.", emoji="🔋")
    return body
