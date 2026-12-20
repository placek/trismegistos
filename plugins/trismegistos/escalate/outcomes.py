"""One line per delegated attempt, append-only.

The ledger that ``decisions.jsonl`` lacks. ``decisions.jsonl`` records what was
PREDICTED (the p_beyond that preceded an escalation, the effort a turn ran at); this
records what HAPPENED (the acceptance check's pass/fail). A row is written when the
verdict is known, by a tool the orchestrator calls after each acceptance check — the
verdict exists only in the orchestrator's head (it runs the check itself and the
receiver's report is not evidence), so nothing can record it from outside.

Not a ledger in the database sense: no tables, no migration, never rewritten. One JSON
object, one line, opened "a". It is the input to ``make report`` (report.py), which joins
it to the two prediction logs and buckets by threshold.

Two correlation keys, so a row joins to the probability that preceded it with no manual
guesswork about which decision it belongs to:
  - ``turn_key``    sha256 of the last user turn, truncated — the id the effort shim
                    logs for the same turn (effort/server.py). Must match that.
  - ``session_id``  the conversation id the escalation decision carries.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import settings

# How the work was done. `inline` joined in ticket 02: the effort threshold is calibrated
# from every checkable task, and inline-first working practice means the delegated rows are
# the hardest tail rather than a sample. The escalation side of the report still reads only
# the delegated receivers -- see DELEGATED_RECEIVERS. `claude` is Claude Code on the
# subscription, by either door (a `claudius` card or `escalate`); `heavy` is the heavy
# profile on the metered API. `child` is kept for the rows written while delegate_task was
# the handoff: nothing new should record it.
RECEIVERS = ("child", "claude", "heavy", "inline")
# The receivers that represent work handed off, which is the only kind BEYOND_THRESHOLD is
# about. Narrower than RECEIVERS on purpose, and not derived from it: a receiver added for
# the effort side must not silently widen the escalation side too.
DELEGATED_RECEIVERS = ("child", "claude", "heavy")
VERDICTS = ("pass", "fail")

# The last user turn is hashed to its tail, exactly as effort/laya_judge.TAIL_CHARS
# trims state before the ask. The two must agree or the join silently finds nothing.
_TAIL = 3000


def path() -> Path:
    return settings.state_dir() / "outcomes.jsonl"


def turn_key(turn: str) -> str:
    """The join key to the effort decision for this turn.

    Must produce the same value effort/server.py logs for the same last-user-message, so
    the two sides of the join are computed identically. Keep in lockstep with the shim.
    """
    return hashlib.sha256(turn.strip()[-_TAIL:].encode("utf-8")).hexdigest()[:16]


def append(**fields: Any) -> None:
    """One JSON object, one line. A failure to log is swallowed, exactly as in log.py:
    losing a ledger line must never be the reason an acceptance check is not recorded."""
    row: Dict[str, Optional[Any]] = {"ts": time.time()}
    row.update(fields)
    try:
        target = path()
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, default=str) + "\n")
    except OSError:
        pass


def load(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """The rows of one ledger, as a list of dicts. Blank and unparseable lines are
    skipped, so a torn last write (the one way an append can be partial) is tolerated
    rather than fatal. An absent file is an empty ledger, not an error."""
    p = Path(path) if path is not None else path()
    if not p.is_file():
        return []
    rows: List[Dict[str, Any]] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows
