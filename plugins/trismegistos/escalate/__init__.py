"""trismegistos escalate: Claude Code as a worker on this machine.

Two doors onto one rung. `escalate` is the failure-driven one -- a local attempt failed its
acceptance check, Laya weighs it, the user confirms, the call waits. `claude_task` is the
one the user opens: work handed over whole, no judge, backgrounded, polled with
`claude_status`. They share the subprocess, the stripped environment, the workdir roots,
the run-lock, the limit lockout and the decision log.
"""
from __future__ import annotations

from .handoff import register as _register_handoff
from .tool import register as _register_tools


def register(ctx) -> None:
    escalator = _register_tools(ctx)
    # The session's escalation mode lives in the Escalator; `local` turns the whole rung
    # off, so the hand-off door reads the same switch rather than keeping its own.
    _register_handoff(ctx, mode_of=escalator.mode_for)
