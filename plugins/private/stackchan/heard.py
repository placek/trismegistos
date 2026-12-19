"""Whether the robot actually heard words, decided before a turn exists.

The device records on its own wake word, and that word fires on things that are not speech --
a door, a cough, the television. Each false firing used to become a full turn: Hermes
transcribed silence, core replaced the empty transcript with its own sentinel ("came through
empty or inaudible … ask the user to resend"), the model obeyed it, and the robot said "nie
słyszę" out loud. A dozen of those an hour, each one also a message in the chat.

So the gate: **transcribe first, start a turn only if there are words.**

Three things make this cheap and safe rather than clever.

* **STT runs once.** `transcribe_one_clip` is Hermes' own gate-time transcriber, and
  `remember_gate_transcript` hands the result to the turn that follows -- the same mechanism
  the group wake-word gate uses (`gateway/platforms/helpers.py: spoken_mention_clips`). A
  clip that passes is not transcribed again.
* **Only recognised silence is dropped.** Core returns `(None, note)` for BOTH an empty
  transcript and a failed one, and those are opposite situations: silence means nothing was
  said, a failure means the robot has gone deaf. The failure must still reach the agent, who
  can say so. They are told apart by the sentinel's own words (`SILENCE_MARKER`), and if
  upstream ever rewords it the gate stops dropping anything -- noisy, not deaf, which is the
  safe direction. `scripts/check.py` asserts the phrase still exists.
* **The window is the caller's to release.** A dropped clip must call `TurnWindow.finish()`,
  or the robot answers 409 to everything for the next `turn_ttl_s`. That wedge is this
  plugin's oldest bug and the one thing a gate can easily reintroduce.

What this does NOT catch: whisper hallucinating words onto silence ("dziękuję", "napisy
stworzone przez…"). Those have a transcript, so they are speech as far as this is concerned.
`ignore` takes regexes for the ones this room actually produces -- empty by default, because
a list invented without measuring is a list that silences real sentences.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("hermes_plugins.private__stackchan.heard")

#: Defaults for the ``gate`` block of stackchan.yaml.
DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # Regexes, matched against the whole transcript (case-insensitive, after trimming). For the
    # phrases this room's STT invents out of silence -- add them once they have been SEEN in the
    # log, never before: every entry here is a sentence the robot will refuse to hear.
    "ignore": [],
}

#: The distinctive words of core's empty-transcript sentinel
#: (`gateway/run_inbound_transcription.py`, `transcribe_one_clip`). Matching the SILENCE note
#: rather than the failure note is deliberate: an upstream rewording then costs a spoken "nie
#: słyszę", not a deaf robot.
SILENCE_MARKER = "empty or inaudible"

#: A transcript with no letter and no digit anywhere is not words: "...", "???", "   ".
#: Kept out of `ignore` because it needs no measuring and no configuration.
_WORDY = re.compile(r"[^\W_]", re.UNICODE)

#: A transcript that is NOTHING BUT a bracketed tag -- `[muzyka]`, `(śmiech)`, `[MUSIC]`. That
#: is the transcriber's own way of saying "this was not speech", so taking it as speech is
#: taking its word for the opposite of what it said. A sentence that merely contains brackets
#: is unaffected: the whole string has to be the tag.
_TAG_ONLY = re.compile(r"[\[(][^\[\]()]*[\])]", re.UNICODE)


@dataclass(frozen=True)
class Verdict:
    """What to do with a clip: ``transcript`` is set only when a turn should run."""

    action: str                      # "speak" | "drop" | "deaf"
    transcript: Optional[str] = None
    reason: str = ""

    @property
    def drop(self) -> bool:
        return self.action == "drop"


def judge(transcript: Optional[str], note: str = "",
          cfg: Optional[Dict[str, Any]] = None) -> Verdict:
    """Classify one gate transcription. Pure: no Hermes, no clock, no sockets.

    `deaf` is the honest third answer. The agent hears about a broken transcriber and the
    person in the room hears about it from the agent; silence is the only thing swallowed.
    """
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in (cfg or {}).items() if k in DEFAULTS})
    text = (transcript or "").strip()

    if transcript is None:
        # Core hands back None for silence AND for a failure, with the note as the only
        # difference. Recognised silence is dropped; everything else runs, because a
        # transcriber that has stopped working must not read as a quiet room.
        if SILENCE_MARKER in (note or ""):
            return Verdict("drop", reason="cisza")
        return Verdict("deaf", reason="transkrypcja nie powiodła się")
    if not text:
        # A transcriber that succeeded and produced nothing: silence, whatever the note says.
        return Verdict("drop", reason="cisza")
    if not _WORDY.search(text):
        return Verdict("drop", reason=f"bez słów: {text[:40]!r}")
    if _TAG_ONLY.fullmatch(text):
        return Verdict("drop", reason=f"sam znacznik: {text[:40]!r}")
    for pattern in merged["ignore"]:
        try:
            if re.fullmatch(str(pattern), text, re.IGNORECASE):
                return Verdict("drop", reason=f"wzorzec {pattern!r}: {text[:40]!r}")
        except re.error as exc:
            # A bad regex in the config must not make the robot deaf; it is reported and the
            # clip is treated as speech.
            logger.warning("[buddy] gate: nieprawidłowy wzorzec %r (%s)", pattern, exc)
    return Verdict("speak", transcript=text)


async def at_the_gate(path: str, *, adapter: Any = None, source: Any = None,
                      cfg: Optional[Dict[str, Any]] = None,
                      transcribe: Optional[Callable[[str], Any]] = None) -> Verdict:
    """Transcribe *path* in the routed profile's scope and judge it.

    The scope matters: STT settings are per profile (this one listens in Polish on `small`),
    and a gate that transcribed under the gateway's default would hear a different language.
    `_gate_stt_scope` is the same helper core's own gate uses; outside a runner it is a no-op,
    which is what makes this testable with nothing but a stub transcriber.
    """
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in (cfg or {}).items() if k in DEFAULTS})
    if not merged["enabled"]:
        return Verdict("deaf", reason="brama wyłączona")

    if transcribe is None:
        try:
            from gateway.run_inbound_transcription import transcribe_one_clip as transcribe
        except ImportError:                                 # pragma: no cover - outside Hermes
            return Verdict("deaf", reason="brak Hermesa")

    try:
        async with _stt_scope(adapter, source):
            transcript, note = await transcribe(path)
    except Exception as exc:                                # noqa: BLE001 - never wedge a clip
        logger.warning("[buddy] gate: transkrypcja się wywaliła (%s); przepuszczam", exc)
        return Verdict("deaf", reason=str(exc))
    return judge(transcript, note or "", merged)


def _stt_scope(adapter: Any, source: Any):
    """The routed profile's runtime scope, or nothing at all.

    Core's own helper outside a runner is already a no-op; the fallback here is for running
    without Hermes at all, which is how this module is tested.
    """
    try:
        from gateway.platforms.helpers import _gate_stt_scope
    except ImportError:                                     # pragma: no cover - outside Hermes
        import contextlib
        return contextlib.nullcontext()
    return _gate_stt_scope(adapter, source)


def bare(text: str) -> str:
    """Letters and single spaces, lowercased.

    Enough to tell two renderings of one sentence apart from two different sentences, and blind
    to the quotes, the punctuation and the `[User sent audio: ...]` tail that a message carries
    when it is handed back to the platform it came from.
    """
    text = re.sub(r"\[User sent audio:[^\]]*\]", " ", text or "")
    # Diacritics folded as well, because the two sides of this comparison do not have to agree
    # about them: one is whisper's spelling and the other is whatever handed it back, and
    # "imie" against "imię" is the same sentence by any reading that matters here. `ł` has no
    # decomposition, so it is spelled out.
    text = text.replace("ł", "l").replace("Ł", "L")
    text = "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return " ".join(text.lower().split())


def is_the_question_back(said: str, heard_text: str) -> bool:
    """Is this text the sentence the turn was asked?

    Reported from the room on 2026-12-17 and reproduced with buddy's bridge out of the path:
    about two seconds after a clip arrives -- before the agent has answered at all -- this
    platform is handed the transcript as something to say, synthesises it and offers it as the
    reply. The agent's real answer lands a second or two later, into a slot the device has
    already emptied, so the robot repeats you and the answer appears only in the chat.

    Which caller does it is not identified: the early offer runs in a scope where INFO logging
    is suppressed, so neither `send_voice` nor the fallback in `send` leaves a line behind. What
    is certain is that it carries the words of the question, and those are the one thing this
    speaker must never say.

    On the words, not the audio: what arrives is a fresh synthesis rather than a copy of the
    clip -- measured at 0.22 of loudness-outline difference against the recording it repeats,
    which no audio comparison would have caught.

    Substring either way, above a dozen characters, because the mirror and the transcript do not
    always agree about the tail: a trailing "..." or a dropped last word is the same sentence.
    """
    one, other = bare(said), bare(heard_text)
    if not one or not other:
        return False
    return one == other or (len(one) > 12 and (one in other or other in one))


def remember(path: str, transcript: str) -> None:
    """Hand the gate's transcript to the turn, so STT runs once per clip."""
    try:
        from gateway.run_inbound_transcription import remember_gate_transcript
    except ImportError:                                     # pragma: no cover - outside Hermes
        return
    remember_gate_transcript(path, transcript)


def heard_patterns(cfg: Optional[Dict[str, Any]] = None) -> List[str]:
    """The configured ignore list, for the self-check to print."""
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in (cfg or {}).items() if k in DEFAULTS})
    return [str(p) for p in merged["ignore"]]
