"""A prompt nobody has answered, and the twenty seconds that decide whether it is news.

``approval/human_input_hooks.py`` is the whole mechanism this trigger needed and it is already
there: ``on_human_input_request`` fires immediately before EVERY point the agent blocks on a
person -- the dangerous-command gate, the orchestrator gate this repo installed, the agent's
own clarify questions, a sudo password, an MCP server's elicitation -- and
``on_human_input_resolved`` fires exactly once when the wait ends, with the same
``request_id``. So no model has to remember to say that it is waiting, and nothing has to be
inferred from a turn that went quiet.

**The delay is the feature.** Announcing at the moment the prompt opens would speak over every
approval answered in two seconds by somebody already watching the screen, which is most of
them, and a robot that comments on things you have already done gets switched off. So the line
is scheduled and cancelled: if ``resolved`` arrives first, nothing is ever said. What survives
the delay is, by definition, a prompt that is sitting there unnoticed -- which is the only case
worth a voice in the room.

The payload is an observer's: return values are ignored and nothing here can affect the prompt
(``_fire`` swallows exceptions, and so does every method below). ``prompt`` is force-redacted
upstream and is NOT read here -- the wording says what kind of answer is wanted and nothing
about the question, because a command read aloud in a room is a different privacy decision
than a command drawn on the screen of the person who typed it.
"""
from __future__ import annotations

import logging
import threading
from typing import Any, Callable, Dict, Optional

from . import lines

logger = logging.getLogger(__name__)


class Decisions:
    """The pending announcements, by request id. One timer each, cancelled on resolve."""

    def __init__(self, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]], *,
                 timer: Optional[Callable[[float, Callable[[], None]], Any]] = None) -> None:
        section = dict(cfg.get("decisions") or {})
        self._enabled = bool(section.get("enabled", True))
        self._delay_s = float(section.get("delay_s", 20))
        self._kinds = {str(k).strip().lower() for k in (section.get("kinds") or [])}
        self._skip = {str(p).strip().lower() for p in (cfg.get("skip_platforms") or [])}
        self._speak = speak
        self._timer = timer or _timer
        self._lock = threading.Lock()
        self._pending: Dict[str, Any] = {}

    # -- the hooks ------------------------------------------------------------

    def requested(self, kind: str = "", request_id: str = "", platform: str = "",
                  **_: Any) -> None:
        """``on_human_input_request``: a person is about to be asked something."""
        try:
            if not self._enabled or not request_id:
                return
            if kind.strip().lower() not in self._kinds:
                return
            if platform.strip().lower() in self._skip:
                # This prompt is already going out through the robot's own speaker: the
                # gateway draws it on the platform the session belongs to.
                return
            line = lines.decision(kind)
            handle = self._timer(self._delay_s, lambda: self._fire(request_id, line, kind))
            with self._lock:
                self._pending[request_id] = handle
        except Exception:                                   # noqa: BLE001 - an observer
            logger.debug("announce: scheduling a decision line failed", exc_info=True)

    def resolved(self, request_id: str = "", outcome: str = "", **_: Any) -> None:
        """``on_human_input_resolved``: answered, cancelled, or it errored. Either way the
        room does not need to hear about it any more."""
        try:
            with self._lock:
                handle = self._pending.pop(request_id, None)
            if handle is not None:
                handle.cancel()
                logger.debug("announce: %s was answered (%s) inside the delay; staying quiet",
                             request_id, outcome or "-")
        except Exception:                                   # noqa: BLE001 - an observer
            logger.debug("announce: cancelling a decision line failed", exc_info=True)

    # -- what the timer does ---------------------------------------------------

    def _fire(self, request_id: str, line: str, kind: str) -> None:
        with self._lock:
            # Dropped by `resolved` between the timer firing and this lock: the answer came in
            # during the handful of milliseconds it took to get here.
            if self._pending.pop(request_id, None) is None:
                return
        self._speak(line, kind=f"decision:{kind}", key=f"decision:{request_id}")

    def cancel_all(self) -> None:
        """Nothing pending survives a plugin unload: a timer firing after the hooks are gone
        would announce a prompt whose session no longer exists."""
        with self._lock:
            pending, self._pending = list(self._pending.values()), {}
        for handle in pending:
            handle.cancel()


def _timer(delay: float, fire: Callable[[], None]) -> threading.Timer:
    handle = threading.Timer(delay, fire)
    handle.daemon = True
    handle.start()
    return handle


def register(ctx, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]]) -> Decisions:
    decisions = Decisions(cfg, speak)
    ctx.register_hook("on_human_input_request", decisions.requested)
    ctx.register_hook("on_human_input_resolved", decisions.resolved)
    return decisions
