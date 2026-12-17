"""Audio shapes the robot can play, and where auto-TTS should write them.

Shared by the adapter (the spoken answer) and the body toolset (a line the agent interjects),
because both end up handing bytes to the same speaker through the same two headers.
"""
from __future__ import annotations

import io
import json
import logging
import os
import tempfile
import uuid
import wave
from typing import Any, Tuple

logger = logging.getLogger("hermes_plugins.private__stackchan.audio")

def wav_output_path(_platform: Any = None) -> str:
    """Where auto-TTS writes, for this platform: a WAV, so no container conversion happens.

    Mirrors ``gateway.platforms.base.build_auto_tts_output_path`` -- same directory, same
    uuid-suffixed name, so Hermes' own cleanup finds and removes it exactly as before -- and
    differs only in the extension.
    """
    audio_path = os.path.join(tempfile.gettempdir(), "hermes_voice",
                              f"tts_reply_{uuid.uuid4().hex[:12]}.wav")
    os.makedirs(os.path.dirname(audio_path), exist_ok=True)
    return audio_path


def as_wav(raw: bytes) -> Tuple[bytes, int, int]:
    """``(wav bytes, rate, channels)``, or ``(b"", 0, 0)`` when it is not audio we can serve.

    The happy path is a no-op: ``_wav_output_path`` means piper's own RIFF arrives here, and the
    rate comes out of its header. The transcode is insurance for a TTS provider that ignores the
    requested extension -- sniffed by the RIFF magic rather than by the file name, because the
    name was misleading in exactly the bug this replaces.
    """
    if raw[:4] == b"RIFF" and raw[8:12] == b"WAVE":
        try:
            with wave.open(io.BytesIO(raw), "rb") as wav:
                return raw, wav.getframerate(), wav.getnchannels()
        except wave.Error as exc:
            logger.warning("[buddy] a RIFF header that does not parse: %s", exc)
            return b"", 0, 0
    logger.warning("[buddy] auto-TTS wrote %s, not WAV -- transcoding", _sniff(raw))
    return _transcode(raw)


def _sniff(raw: bytes) -> str:
    """What the first bytes claim to be, for a log line that names the real problem."""
    if raw[:3] == b"ID3" or raw[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "MP3"
    if raw[:4] == b"OggS":
        return "Ogg"
    return f"{raw[:4]!r}"


def _transcode(raw: bytes) -> Tuple[bytes, int, int]:
    """Anything ffmpeg understands -> 16-bit mono WAV at the rate it came in with. Mono because
    the device has one speaker and buddy's bridge sends ``X-Buddy-Channels: 1``."""
    import shutil
    import subprocess

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        logger.error("[buddy] no ffmpeg, so a non-WAV reply cannot be played")
        return b"", 0, 0
    try:
        done = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", "pipe:0",
             "-ac", "1", "-c:a", "pcm_s16le", "-f", "wav", "pipe:1"],
            input=raw, capture_output=True, timeout=30, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        logger.error("[buddy] transcoding the reply failed: %s", exc)
        return b"", 0, 0
    out = done.stdout
    if out[:4] != b"RIFF":
        return b"", 0, 0
    try:
        with wave.open(io.BytesIO(out), "rb") as wav:
            return out, wav.getframerate(), wav.getnchannels()
    except wave.Error:
        return b"", 0, 0


def synthesize(text: str) -> tuple[bytes, int, int]:
    """One line through Hermes' own TTS, as WAV bytes.

    Two callers, and the second is the one that matters: ``stackchan_say`` interjecting a line,
    and the adapter's ``send`` when a turn produced text but auto-TTS did not produce audio for
    it. Measured on the live gateway, that second case is not rare -- overlapping turns answered
    "text reply with no audio" for replies that were perfectly good sentences, and a robot that
    sometimes forgets to open its mouth is broken.

    Asks for a ``.wav`` for the same reason the adapter does: piper writes one and ffmpeg only
    converts it because the requested extension says to. Synchronous because ``register_tool``
    handlers are, and because piper on CPU is ~0.2 s per sentence -- measured on this host, for
    the two or three sentences SOUL.md allows.
    """
    from tools.tts_tool import text_to_speech_tool

    path = wav_output_path()
    try:
        result = json.loads(text_to_speech_tool(text=text, output_path=path))
        if not result.get("success", True):
            logger.warning("[buddy] no audio from the speech engine: %s", result.get("error"))
            return b"", 0, 0
        written = (result.get("file_paths") or [result.get("file_path")] or [path])[0] or path
        with open(written, "rb") as handle:
            raw = handle.read()
    except (OSError, ValueError) as exc:
        logger.warning("[buddy] could not synthesise: %s", exc)
        return b"", 0, 0
    finally:
        for leftover in {path, locals().get("written")}:
            if leftover:
                try:
                    os.remove(leftover)
                except OSError:
                    pass
    return as_wav(raw)
