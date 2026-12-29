"""``record_outcome``: the outcome ledger.

One row per checkable task, written by the orchestrator after it has run the acceptance
check itself: the verdict is its own, never the receiver's. The rows join the effort
decisions by turn key, so the effort threshold can be read rather than guessed (see
``outcomes.py`` and ``report.py``).

This module used to hold the failure-driven `escalate` door and its `escalation_mode` and
`escalation_status` companions. They are gone: delegation is a card for `claudius`, then
`heavy`, and the one hand-off to Claude Code left is `claude_card` / `claude_task`.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from . import outcomes

# `description` and `parameters`, not a bare JSON Schema: the registry splices this in as
# the `function` object and schema_sanitizer replaces a missing `parameters` with {}, so a
# bare schema would advertise no arguments at all. register_tool's description= kwarg never
# reaches the model -- it only feeds tool_search.
RECORD_SCHEMA = {
    "description": "Record a checkable task's outcome AFTER you have run its acceptance "
                   "check yourself — your own inline work as well as a delegated attempt. "
                   "One row per task, written when the verdict is known; it joins the Laya "
                   "probability that preceded the turn so the effort threshold can "
                   "be read, not guessed. Checkable means there is an acceptance command to "
                   "run, with or without a ticket: a conversational turn records no row, but "
                   "a ticketless change whose check you ran does. A checkable task with no "
                   "row is itself a finding.",
    "parameters": {
    "type": "object",
    "properties": {
        "ticket": {"type": "string",
                   "description": "The docs/issues/ ticket path the attempt was working, when "
                                  "there is one. Omit it for work that had no ticket — most "
                                  "of what this agent is asked for — rather than inventing a "
                                  "path: the row's evidence is the acceptance command and the "
                                  "verdict, and nothing downstream groups on the ticket."},
        "receiver": {"type": "string", "enum": list(outcomes.RECEIVERS),
                     "description": "Who did the work: 'inline' (you, directly), 'claude' (Claude "
                                    "Code: a claudius card or a claude_task run), 'heavy' (a "
                                    "heavy card), or 'child' (legacy: a delegate_task child, "
                                    "no longer used)."},
        "verdict": {"type": "string", "enum": list(outcomes.VERDICTS),
                    "description": "The verdict YOUR OWN run of the acceptance check gave: "
                                   "'pass' or 'fail'. The receiver's report is not evidence."},
        "acceptance": {"type": "string",
                       "description": "The acceptance command that produced the verdict."},
        "effort": {"type": "string",
                   "description": "The reasoning-effort level the turn ran at "
                                  "(low/medium/xhigh). Best-effort: the authoritative level "
                                  "is the shim's, reached through the turn join."},
        "turn": {"type": "string",
                 "description": "The last user message of the turn the attempt answered. "
                                "Hashed to the correlation key that joins this row to the "
                                "effort decision for that turn."},
    },
    # `ticket` is NOT required, and that is the whole reason this ledger has rows. It was
    # required until 2026-12-29, and the effect was an empty ledger: almost nothing the
    # operator asks for carries a docs/issues/ path, so the rule in `verify` was being
    # followed exactly and recorded nothing, and the effort threshold had no evidence to be
    # calibrated from (docs/findings/the-label-phase-e-cannot-borrow.md).
    "required": ["receiver", "verdict", "acceptance", "turn"],
    },
}



def _json(data: Any) -> str:
    return json.dumps(data, indent=1, default=str)


def _error(message: str) -> str:
    return _json({"error": message})



class Ledger:
    # -- the outcome ledger -----------------------------------------------------------

    def record(self, args: Dict[str, Any], **kwargs: Any) -> str:
        """One ledger row per delegated attempt, written by the orchestrator after it has
        run the acceptance check itself. The verdict is the caller's, not the receiver's:
        this exists so the two thresholds stop being guesses (see outcomes.py)."""
        receiver = str(args.get("receiver") or "").strip()
        verdict = str(args.get("verdict") or "").strip()
        ticket = str(args.get("ticket") or "").strip()
        acceptance = str(args.get("acceptance") or "").strip()
        effort = str(args.get("effort") or "").strip()
        turn = str(args.get("turn") or "")

        if receiver not in outcomes.RECEIVERS:
            return _error(f"receiver must be one of {list(outcomes.RECEIVERS)}")
        if verdict not in outcomes.VERDICTS:
            return _error(f"verdict must be one of {list(outcomes.VERDICTS)}")
        if not acceptance:
            return _error("acceptance is required: the command that produced the verdict")
        if not turn.strip():
            return _error("turn is required: the last user message, so the row joins to "
                          "the effort decision for that turn")

        key = outcomes.turn_key(turn)
        outcomes.append(ticket=ticket, receiver=receiver, verdict=verdict,
                        acceptance=acceptance, effort=effort, turn_key=key,
                        session_id=kwargs.get("session_id"))
        return _json({"status": "recorded", "verdict": verdict, "receiver": receiver,
                      "turn_key": key})


def register(ctx, ledger: Optional[Ledger] = None) -> Ledger:
    """Register into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes
    collapses the tool list to that toolset, so a tool anywhere else silently disappears.

    Not async, on purpose: ``model_tools._run_async`` caps an async handler at 300 s.
    """
    ledger = ledger or Ledger()
    ctx.register_tool(name="record_outcome", toolset="coding", schema=RECORD_SCHEMA,
                      handler=ledger.record,
                      description="Record a checkable task's pass/fail after you ran its "
                                  "acceptance check, inline or delegated; joins the Laya "
                                  "probability that preceded it.",
                      emoji="📒")
    return ledger
