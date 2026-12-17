"""``announce_done``: the agent saying out loud that a long piece of work is finished.

This is the one trigger that cannot be a hook, and the division of labour is the point.

**"Is it done" is the model's.** Nothing in the harness knows it. A turn that ends is not a
task that ended; a tool that returned 0 is not a check that passed; a session that goes quiet
is a model waiting for the next instruction. The only thing in the stack that knows a piece of
work reached its acceptance check and the check passed is the agent that ran it -- which is
exactly the argument escalate/outcomes.py makes about `record_outcome`, in the same stack, for
the same reason: "the verdict exists only in the orchestrator's head".

**"Was it long" is not.** Left to the model, "a longer task" is whatever it feels like, and the
cost of getting it wrong is a figurine that comments on every two-minute edit until somebody
unplugs it. So the floor is measured here and the tool is REFUSED below it, by counting what
actually happened: how long ago the current stretch of work started, and how many tools it
took. Both have to be crossed -- a long wait with two calls in it is a model thinking, and
thirty greps in ninety seconds is a model searching -- and the refusal names the floor, so an
agent that tried early learns why rather than trying again.

A stretch starts at the first tool call after a session opens or after the last announcement,
and that is deliberately not "a turn": the work this is for (grill, tickets, implement, verify)
spans many turns, and resetting per turn would mean the floor is never reached on the turn that
actually finishes.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from typing import Any, Callable, Dict, Optional

from . import lines

logger = logging.getLogger(__name__)

SCHEMA = {
    "description": (
        "Tell the robot on the desk, out loud, that a LONG piece of work is finished. Use it "
        "once, when the work is actually done and its check has been run and passed -- not to "
        "report progress, not for a quick edit, and never for something that failed. The "
        "person may be in another room; this is the only thing that reaches them there. It is "
        "refused automatically if too little work has happened to be worth interrupting for."),
    "parameters": {
        "type": "object",
        "properties": {
            "text": {
                "type": "string",
                "description": ("Polish, ONE short sentence, said out loud. What is finished, "
                                "in the user's own vocabulary. No lists, no markdown, no "
                                "emoji, no file paths, no identifiers."),
            },
        },
        "required": ["text"],
    },
}


class Work:
    """The floor, measured per session, plus the handler that speaks or refuses."""

    def __init__(self, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]], *,
                 clock: Callable[[], float] = time.monotonic) -> None:
        section = dict(cfg.get("work") or {})
        self._enabled = bool(section.get("enabled", True))
        self._floor_s = float(section.get("floor_s", 600))
        self._floor_tools = int(section.get("floor_tools", 25))
        self._speak = speak
        self._clock = clock
        self._lock = threading.Lock()
        #: session id -> [when the stretch started, tool calls in it]
        self._stretch: Dict[str, list] = {}

    # -- measuring -------------------------------------------------------------

    def counted(self, tool_name: str = "", session_id: str = "", error_type: str = "",
                error_message: str = "", **_: Any) -> None:
        """``post_tool_call``: one tool call happened. The cheapest honest unit of work.

        Failed calls count too. A long stretch of work that failed its way to a result is
        exactly as long as one that did not, and the tool refuses on LENGTH -- whether the
        work succeeded is the model's claim, made separately, below.
        """
        try:
            if not self._enabled or not session_id:
                return
            with self._lock:
                stretch = self._stretch.get(session_id)
                if stretch is None:
                    self._stretch[session_id] = [self._clock(), 1]
                else:
                    stretch[1] += 1
        except Exception:                                   # noqa: BLE001 - an observer
            logger.debug("announce: counting a tool call failed", exc_info=True)

    def forget(self, session_id: str = "", **_: Any) -> None:
        with self._lock:
            self._stretch.pop(session_id, None)

    def measured(self, session_id: str) -> Dict[str, Any]:
        """What this session has done since its stretch began."""
        with self._lock:
            stretch = self._stretch.get(session_id)
            if stretch is None:
                return {"seconds": 0.0, "tools": 0}
            return {"seconds": round(self._clock() - stretch[0], 1), "tools": stretch[1]}

    # -- the tool ----------------------------------------------------------------

    def announce(self, args: Dict[str, Any], **kwargs: Any) -> str:
        session_id = str(kwargs.get("session_id") or "")
        text = lines.one_sentence(str(args.get("text") or ""))
        if not self._enabled:
            return _json({"spoken": False,
                          "reason": "announcements of finished work are switched off"})
        if not text:
            return _json({"spoken": False, "reason": "there was no sentence to say"})

        done = self.measured(session_id)
        if done["seconds"] < self._floor_s or done["tools"] < self._floor_tools:
            # Not an error. The agent did the right thing by trying; this work was simply not
            # the kind somebody has to be interrupted for, and the numbers say so.
            return _json({
                "spoken": False,
                "reason": "too little work in this stretch to be worth saying out loud",
                "measured": done,
                "floor": {"seconds": self._floor_s, "tools": self._floor_tools},
            })

        answer = self._speak(text, kind="work_done", key="")
        if answer.get("spoken"):
            # The stretch is over: the next thing the agent does is the next piece of work,
            # and it has to cross the floor on its own.
            with self._lock:
                self._stretch.pop(session_id, None)
        return _json({**answer, "measured": done})


def _json(data: Any) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False, default=str)


def register(ctx, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]],
             work: Optional[Work] = None) -> Work:
    """Into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes collapses the
    tool list to that toolset, so a tool registered anywhere else disappears."""
    work = work or Work(cfg, speak)
    ctx.register_tool(name="announce_done", toolset="coding", schema=SCHEMA,
                      handler=work.announce, description="Say out loud that long work is done.",
                      emoji="📣")
    ctx.register_hook("post_tool_call", work.counted)
    ctx.register_hook("on_session_end", work.forget)
    return work
