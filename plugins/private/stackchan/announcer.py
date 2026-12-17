"""A line pushed at the robot from outside the conversation.

Not ``stackchan_say``, and the difference is where the caller is standing. That tool is the
agent choosing to speak inside a turn it is already running -- a reminder, a remark while a
tool call grinds -- so it is a Python handler reached through the body toolset. An
announcement comes from somewhere there is no turn and usually no model at all: a hook that
fired because a human prompt opened, a watcher over Claude Code runs, a session in the TUI or
the desktop app, which are OTHER PROCESSES. The desk's robot lives in the gateway; the work
that is worth announcing mostly does not. So the way in is the platform's own socket
(``POST /announce``) and the only thing that crosses it is a sentence.

Everything here is about WHEN the robot may speak. The words are the caller's -- the triggers
and their wording live in the `trismegistos/announce` plugin, which is the only thing that
knows what finished or what is being asked. Two refusals and one wait, and the wait is the one
that matters:

* **the same thing twice** -- a dedupe key. An approval announced, answered, and re-opened by
  a retry is one prompt to the person in the room, not two.
* **chatter** -- a cooldown. Three lines inside a minute is a robot nobody will leave switched
  on, and the third is never the important one.
* **a turn in flight** -- the WAIT. Hermes may be answering somebody out loud through this same
  speaker; an announcement that lands on top of that is two voices at once. So it holds until
  the window frees, and speaks late rather than over. Past ``defer_s`` it speaks anyway: a turn
  can hold the window for its full ``turn_ttl_s``, and news nobody hears is worse than news that
  arrives in a gap.

What is deliberately NOT checked here is whether anybody is at the desk. The only liveness this
process can see is the ``/commands`` poll, and the poller is buddy's bridge, not the robot --
the bridge keeps polling with the figurine unplugged. Refusing on it would read as "the robot
is away" and mean "the bridge is up", which is the kind of check that silently disables a
feature for a week. It is left out; what reaches an empty room is a clip, and clips are
one-shot and bounded.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Dict, Optional

from . import audio, speech_text

logger = logging.getLogger("hermes_plugins.private__stackchan.announcer")

#: Defaults for the ``announce`` block of stackchan.yaml. Here rather than in settings.py
#: because every one of them is a statement about this file's policy.
DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # Shortest gap between two announcements. A spoken line is two or three seconds and the
    # person is working; anything tighter than this is interruption rather than information.
    "cooldown_s": 45,
    # How long an announcement waits for a running turn before it is spoken anyway.
    "defer_s": 30,
    # How long a dedupe key is remembered. Long enough to cover an approval that is re-asked
    # by a retry, short enough that a run id reused by a later session is not swallowed.
    "dedupe_ttl_s": 900,
    # Longest line that will be synthesised. The caller is supposed to send one sentence;
    # this is the backstop for a caller that sends a paragraph, and it TRUNCATES rather than
    # refuses -- a clipped announcement still carries the news.
    "max_chars": 220,
}


class Announcer:
    """The policy, with the sockets, the clock and the speaker injected.

    Holds no Hermes import and no HTTP: the adapter hands it three callables onto the clip
    store and the command queue, so the whole of this is testable against a fake robot.
    """

    def __init__(self, cfg: Optional[Dict[str, Any]] = None, *,
                 offer_clip: Callable[[bytes, int, int], str],
                 queue_clip: Callable[[str], None],
                 queue_face: Optional[Callable[[str], None]] = None,
                 is_busy: Callable[[], bool] = lambda: False,
                 synth: Callable[[str], Any] = audio.synthesize,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep,
                 spawn: Optional[Callable[[Callable[[], None]], None]] = None) -> None:
        merged = dict(DEFAULTS)
        merged.update({k: v for k, v in (cfg or {}).items() if k in DEFAULTS})
        self._cfg = merged
        self._offer_clip = offer_clip
        self._queue_clip = queue_clip
        self._queue_face = queue_face or (lambda _emotion: None)
        self._is_busy = is_busy
        self._synth = synth
        self._clock = clock
        self._sleep = sleep
        self._spawn = spawn or _thread
        self._lock = threading.Lock()
        self._last_at: float = 0.0
        #: dedupe key -> when it was accepted. Bounded by the TTL sweep, not by a count:
        #: the keys are small and the TTL is the thing that decides.
        self._recent: "OrderedDict[str, float]" = OrderedDict()

    # -- the one way in ------------------------------------------------------

    def submit(self, text: str, *, kind: str = "", key: str = "") -> Dict[str, Any]:
        """Accept or refuse one announcement. Returns the answer the caller gets as JSON.

        Never raises. A trigger that cannot be told why it was refused keeps firing; a
        trigger that is told "cooldown" has learned something, so every refusal names itself.
        """
        try:
            return self._submit(text, kind=kind, key=key)
        except Exception as exc:                        # noqa: BLE001 - a socket handler
            logger.error("[buddy] an announcement fell over: %s", exc, exc_info=True)
            return {"spoken": False, "reason": "announcement failed"}

    def _submit(self, text: str, *, kind: str, key: str) -> Dict[str, Any]:
        if not self._cfg["enabled"]:
            return _no("announcements are switched off in stackchan.yaml")

        raw, emotion = speech_text.split_expression(str(text or ""))
        spoken = speech_text.for_speech(raw)[: int(self._cfg["max_chars"])].strip()
        if not spoken or speech_text.is_silence(raw):
            # The caller asked to announce nothing. Not an error: a template with an empty
            # slot is a bug worth seeing in the answer rather than hearing in the room.
            return _no("nie zostało nic do powiedzenia")

        with self._lock:
            now = self._clock()
            self._sweep(now)
            if key and key in self._recent:
                return _no("already announced", key=key)
            since = now - self._last_at
            cooldown = float(self._cfg["cooldown_s"])
            if self._last_at and since < cooldown:
                return _no("cooldown", wait_s=round(cooldown - since, 1))
            # Claimed BEFORE the audio exists. Synthesis takes a fraction of a second and two
            # hooks firing together would otherwise both pass the cooldown and both speak.
            self._last_at = now
            if key:
                self._recent[key] = now

        if self._is_busy():
            self._spawn(lambda: self._deliver_when_free(spoken, emotion, kind))
            return {"spoken": True, "deferred": True, "text": spoken, "kind": kind}
        return self._deliver(spoken, emotion, kind)

    # -- delivery ------------------------------------------------------------

    def _deliver(self, spoken: str, emotion: Optional[str], kind: str) -> Dict[str, Any]:
        wav, rate, channels = self._synth(spoken)
        if not wav:
            # The claim stands: a speech engine that is down will be down for the next one
            # too, and a caller retrying every twenty seconds would be the worse failure.
            return _no("synteza mowy nie odpowiedziała")
        clip_id = self._offer_clip(wav, rate, channels)
        if emotion:
            self._queue_face(emotion)           # ahead of the clip: the face, then the mouth
        self._queue_clip(clip_id)
        logger.info("[buddy] announced (%s): %s", kind or "-", spoken)
        return {"spoken": True, "text": spoken, "kind": kind, "expression": emotion}

    def _deliver_when_free(self, spoken: str, emotion: Optional[str], kind: str) -> None:
        """Wait out a running turn, then speak. Runs on its own thread; answers nobody."""
        deadline = self._clock() + float(self._cfg["defer_s"])
        while self._is_busy() and self._clock() < deadline:
            self._sleep(0.5)
        if self._is_busy():
            logger.info("[buddy] the turn outlasted the wait; announcing over it: %s", spoken)
        self._deliver(spoken, emotion, kind)

    # -- housekeeping ---------------------------------------------------------

    def _sweep(self, now: float) -> None:
        """Forget dedupe keys past their TTL. Called under the lock, on every submit, which
        is rare enough that nothing needs a timer."""
        ttl = float(self._cfg["dedupe_ttl_s"])
        for key in [k for k, at in self._recent.items() if now - at > ttl]:
            self._recent.pop(key, None)


def _no(reason: str, **extra: Any) -> Dict[str, Any]:
    return {"spoken": False, "reason": reason, **extra}


def _thread(target: Callable[[], None]) -> None:
    threading.Thread(target=target, name="stackchan-announce", daemon=True).start()
