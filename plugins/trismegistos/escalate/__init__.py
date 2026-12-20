"""trismegistos escalate: Claude Code as a worker on this machine, and the outcome ledger.

Two doors onto one rung. `claude_task` is the one the user opens: work handed over whole,
backgrounded, polled with `claude_status`. `claude_card` is the same hand-off shaped as a
kanban card, executed by the `claudius` profile and waited on with `kanban_await` -- which
buys a row you can look at, a workspace for the report, and a summary the robot can read out
loud when nobody is waiting any more. (A third, failure-driven door, `escalate`, asked Laya
and then the user after a local attempt failed. It was removed: delegation is claudius first,
heavy second.)

Both share the subprocess, the stripped environment, the workdir roots, the run-lock, the
limit lockout and the decision log. `record_outcome` is the ledger the effort threshold is
calibrated from. The card door also carries the approval differently,
and that is the one thing worth knowing before reading further: a dispatched worker has no
human in front of it, so the yes is taken in the session that writes the card and carried to
the run as a one-time token (`approval_token.py`). `claude_task` consumes it instead of
asking, and only when it is really running as a worker -- the branch is on the environment,
not on an argument.
"""
from __future__ import annotations

from .card import register as _register_card
from .handoff import register as _register_handoff
from .ledger import register as _register_ledger


def register(ctx) -> None:
    _register_ledger(ctx)
    _register_handoff(ctx)
    _register_card(ctx)
