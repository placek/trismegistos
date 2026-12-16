"""One line per escalation decision, append-only.

Not a ledger: no tables, no schema migration, no reporting path, never read by this
plugin. It exists so the thresholds in effort/laya_judge.py can eventually be earned
rather than guessed — a refusal at a high P and a confirmation at a low one are both
calibration evidence, and collecting them costs nothing.

Read it with jq. Prune it by deleting lines.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

from . import settings

# Every exit path writes exactly one line, including the refusals and the failures to
# start. The stack this replaces wrote nothing when the backend raised, so "the claude
# binary is not installed" left no trace at all.
# The backgrounded door (handoff.py) splits the blocking door's single "ran" in two,
# because its decision and its outcome happen minutes or hours apart: "launched" when the
# gate answered yes, then "ran" (or "stopped") when the outcome is known. Both carry the
# same `run` id, which is what joins them -- and every row carries `door`, so a reader can
# tell which entry point it came through without inferring it from which fields are null.
DECISIONS = ("off", "disabled_mode", "bad_input", "locked_out", "in_flight", "refused",
             "blocked_no_human", "failed_to_start", "launched", "ran", "stopped")


def path() -> Path:
    return settings.state_dir() / "decisions.jsonl"


def append(decision: str, **fields: Any) -> None:
    """One JSON object, one line. Opened "a" so the single write is atomic enough for one
    process; a failure to log is swallowed, because losing a log line must never be the
    reason an escalation fails."""
    row: Dict[str, Optional[Any]] = {"ts": time.time(), "decision": decision}
    row.update(fields)
    try:
        target = path()
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, default=str) + "\n")
    except OSError:
        pass
