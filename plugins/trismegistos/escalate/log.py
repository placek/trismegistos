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
DECISIONS = ("off", "disabled_mode", "bad_input", "locked_out", "in_flight", "refused",
             "blocked_no_human", "failed_to_start", "ran")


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
