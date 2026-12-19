"""trismegistos escalate: Claude Code as a worker on this machine.

Three doors onto one rung. `escalate` is the failure-driven one -- a local attempt failed its
acceptance check, Laya weighs it, the user confirms, the call waits. `claude_task` is the
one the user opens: work handed over whole, no judge, backgrounded, polled with
`claude_status`. `claude_card` is the same hand-off shaped as a kanban card, executed by the
`claudius` profile and waited on with `kanban_await` -- which buys a row you can look at, a
workspace for the report, and a summary the robot can read out loud when nobody is waiting
any more.

All three share the subprocess, the stripped environment, the workdir roots, the run-lock,
the limit lockout and the decision log. The card door also carries the approval differently,
and that is the one thing worth knowing before reading further: a dispatched worker has no
human in front of it, so the yes is taken in the session that writes the card and carried to
the run as a one-time token (`approval_token.py`). `claude_task` consumes it instead of
asking, and only when it is really running as a worker -- the branch is on the environment,
not on an argument.
"""
from __future__ import annotations

from .card import register as _register_card
from .handoff import register as _register_handoff
from .tool import register as _register_tools


def register(ctx) -> None:
    escalator = _register_tools(ctx)
    # The session's escalation mode lives in the Escalator; `local` turns the whole rung
    # off, so the hand-off door reads the same switch rather than keeping its own.
    _register_handoff(ctx, mode_of=escalator.mode_for)
    _register_card(ctx)
