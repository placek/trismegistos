"""Host-side driver for `make report`.

Gathers the three sides of the join and prints escalate/report.build_report's table:
  - the outcome ledger      $HERMES_HOME/escalation/outcomes.jsonl
  - the escalation decisions $HERMES_HOME/escalation/decisions.jsonl
  - the effort decisions     the shim's journal (one line per turn: effort= turn= ... P(hard)=)

Pure stdlib and read-only; it does not touch Hermes. The thresholds are read from
HARD_THRESHOLD / BEYOND_THRESHOLD, the same env vars effort/laya_judge.py reads, so the
report buckets on the live numbers. On an empty or absent ledger it says so and exits 0.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "trismegistos"))
from escalate import outcomes, report  # noqa: E402  (path set above)

HOME = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))
ESCALATION = HOME / "escalation"


def _threshold(name: str) -> float:
    try:
        return float(os.environ.get(name, "0.5"))
    except ValueError:
        return 0.5


def _read_jsonl(path: Path) -> list:
    return outcomes.load(path)


_EFFORT_LINE = re.compile(r"effort=(\S+) turn=(\S+) \(")
_P_HARD = re.compile(r"P\(hard\)=[0-9.]+")
# Ticket 03's off-policy fields, appended AFTER the reason so the two patterns above keep
# matching adjacently. Optional on purpose: every line written before 03 lacks them, and a
# journal is append-only history -- those turns were on-policy, not unmeasured.
_GREEDY = re.compile(r"\bgreedy=(\S+)")
_EXPLORED = re.compile(r"\bexplored=(true|false)\b")


def _effort_decisions() -> tuple[list, bool]:
    """The shim's per-turn decisions, parsed from its journal. Returns (rows, unavailable).

    The line is `effort=<level> turn=<key> (P(hard)=0.654 >= 0.5)`; the probability is
    present only in auto mode -- a fixed mode logs no P, and such a turn simply has no
    probability to bucket on, which the report shows as 'n/a', not as 0.
    """
    try:
        proc = subprocess.run(
            ["journalctl", "--user", "-u", "trismegistos-effort.service", "--no-pager"],
            capture_output=True, text=True, timeout=30)
        text = proc.stdout
    except (OSError, subprocess.SubprocessError):
        return [], True

    rows = []
    for line in text.splitlines():
        m = _EFFORT_LINE.search(line)
        if not m:
            continue
        p = None
        pm = _P_HARD.search(line)
        if pm:
            p = float(pm.group(0).split("=", 1)[1])
        level = m.group(1)
        gm, em = _GREEDY.search(line), _EXPLORED.search(line)
        # No greedy logged means the policy's pick is the level it ran: before 03 there was
        # no other possibility. Defaulting to unknown would push pre-03 history out of the
        # on-policy column, which is most of the evidence there is.
        rows.append({"turn_key": m.group(2), "p": p, "level": level,
                     "greedy": gm.group(1) if gm else level,
                     "explored": em.group(1) == "true" if em else False})
    return rows, False


def main() -> int:
    out_path = ESCALATION / "outcomes.jsonl"
    ledger = _read_jsonl(out_path)
    if not ledger:
        print("No outcome rows recorded yet -- nothing to report.")
        print(f"  ledger: {out_path} (absent or empty)")
        return 0

    # Only escalation decisions with a numeric p_beyond can be bucketed.
    decisions = [d for d in _read_jsonl(ESCALATION / "decisions.jsonl")
                 if isinstance(d.get("p_beyond"), (int, float))]
    effort, unavailable = _effort_decisions()

    print(report.build_report(ledger, effort, decisions,
                              _threshold("HARD_THRESHOLD"), _threshold("BEYOND_THRESHOLD")))
    if unavailable:
        print("(effort decisions unavailable: journalctl did not answer; effort buckets are empty)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
