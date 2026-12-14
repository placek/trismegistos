"""Join the outcome ledger to the two prediction logs and bucket by threshold.

Pure functions over lists of rows: no Hermes, no files, no network. ``make report``
(scripts/report.py) gathers the real files and the shim's journal and calls
``build_report``. The join and the bucketing are what ``make test`` covers, with fixture
rows, so the instrument is verifiable before a single real row has accumulated.

The join. Each prediction lives in one of two logs, and each carries a key the ledger
row also carries:
  - effort     effort/server.py logs one line per turn with a ``turn_key`` and P(hard).
               A ledger row joins to it by ``turn_key``.
  - escalation ``decisions.jsonl`` carries the conversation id and p_beyond.
               A ledger row joins to it by ``session_id``.

Reading the table. Per threshold it prints the decisions above and below it, and the
pass rate of the outcomes that joined into each bucket. A prediction with no matching
ledger row is a MISS — a delegated attempt whose outcome was never recorded — and the
total of the misses is the ledger's own coverage gap, measurable rather than assumed.

The thresholds are read by the caller (scripts/report.py) from HARD_THRESHOLD /
BEYOND_THRESHOLD, the same env vars effort/laya_judge.py reads, so the report buckets on
the live numbers and never a stale copy.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

# Aliased: `outcomes` is the name of analyze's own row-list parameter, and the
# receiver sets have to stay readable from inside it.
from . import outcomes as outcomes_mod


def _side(value: Optional[float], threshold: float) -> Optional[str]:
    """Which bucket a probability falls in; None when there is no probability to bucket."""
    if value is None:
        return None
    return "above" if value >= threshold else "below"


def _rate(rows: List[Dict[str, Any]]) -> Optional[float]:
    """Pass rate over outcome rows. None (not 0.0) when there are none: a table of zeros
    that reads like evidence is the exact thing this must not print."""
    if not rows:
        return None
    passed = sum(1 for r in rows if r.get("verdict") == "pass")
    return passed / len(rows)


def _first_by_key(rows: List[Dict[str, Any]], key: str, field: str) -> Dict[Any, float]:
    """A map key -> probability, keeping the FIRST numeric one per key.

    A key identifies one turn / one conversation, so the decision that preceded it is the
    first one logged; a later retry of the same turn is not the probability this joins to.
    """
    out: Dict[Any, float] = {}
    for r in rows:
        k = r.get(key)
        v = r.get(field)
        if k is None or not isinstance(v, (int, float)):
            continue
        out.setdefault(k, float(v))
    return out


def _first_row_by_key(rows: List[Dict[str, Any]], key: str,
                      field: str) -> Dict[Any, Dict[str, Any]]:
    """`_first_by_key`, keeping the row rather than the probability -- same selection, so
    the two cannot disagree about which decision a turn joins to."""
    out: Dict[Any, Dict[str, Any]] = {}
    for r in rows:
        k, v = r.get(key), r.get(field)
        if k is None or not isinstance(v, (int, float)) or k in out:
            continue
        out[k] = r
    return out


def analyze(outcomes: List[Dict[str, Any]], effort: List[Dict[str, Any]],
            escalation: List[Dict[str, Any]], hard_threshold: float,
            beyond_threshold: float) -> Dict[str, Any]:
    """The join and the bucketing, as a dict. build_report renders it; tests assert on it.

    ``effort`` rows: {turn_key, p}. ``escalation`` rows: {session_id, p_beyond}.
    """
    # The effort side needs the whole row, not just the probability: `explored` rides on it
    # and decides which column a turn's outcome belongs to.
    effort_rows = _first_row_by_key(effort, "turn_key", "p")
    effort_by_turn = {k: r["p"] for k, r in effort_rows.items()}
    esc_by_session = _first_by_key(escalation, "session_id", "p_beyond")
    explored_turns = {k for k, r in effort_rows.items() if r.get("explored")}

    # Bucket the DECISIONS (how many the report had to work with, per side of the cut).
    def _decision_buckets(probs: Dict[Any, float], threshold: float):
        above = sum(1 for v in probs.values() if v >= threshold)
        return {"above": above, "below": len(probs) - above}

    effort_dec = _decision_buckets(effort_by_turn, hard_threshold)
    esc_dec = _decision_buckets(esc_by_session, beyond_threshold)

    # One ledger, two readings. Every checkable task speaks to HARD_THRESHOLD, which is
    # about how hard a turn was; only work that was actually handed off speaks to
    # BEYOND_THRESHOLD, which is about whether it should have been. An inline row in the
    # escalation buckets would be evidence for a decision nobody faced.
    #
    # A row with no `receiver` reads as delegated: every row written before ticket 02 was,
    # by construction -- `inline` was not a value the recorder accepted -- so defaulting the
    # other way would delete the escalation side's whole history on upgrade.
    delegated = [o for o in outcomes
                 if str(o.get("receiver") or outcomes_mod.DELEGATED_RECEIVERS[0])
                 in outcomes_mod.DELEGATED_RECEIVERS]

    # Bucket the OUTCOMES by the decision they join to. A row with no match is unjoined.
    def _outcome_buckets(rows: List[Dict[str, Any]], key: str, lookup: Dict[Any, float],
                         threshold: float):
        above, below, unjoined = [], [], 0
        for o in rows:
            side = _side(lookup.get(o.get(key)), threshold)
            if side is None:
                unjoined += 1
            elif side == "above":
                above.append(o)
            else:
                below.append(o)
        return {"above": above, "below": below, "unjoined": unjoined}

    # On-policy and off-policy are bucketed by the same P(hard) side so the two are
    # comparable, but counted apart. Averaged together an explored turn would move the
    # policy's own rate -- the threshold would look worse the more it was measured, which
    # is the one reading this experiment must not produce.
    on_policy = [o for o in outcomes if o.get("turn_key") not in explored_turns]
    off_policy = [o for o in outcomes if o.get("turn_key") in explored_turns]
    eff_out = _outcome_buckets(on_policy, "turn_key", effort_by_turn, hard_threshold)
    exp_out = _outcome_buckets(off_policy, "turn_key", effort_by_turn, hard_threshold)
    esc_out = _outcome_buckets(delegated, "session_id", esc_by_session, beyond_threshold)

    # A decision with no matching ledger row is a miss — the ledger's coverage gap. The
    # escalation side counts only delegated rows here too: an inline row sharing a session
    # would otherwise mask a handoff nobody ever labelled, and the gap this number exists
    # to show is exactly that.
    def _uncovered(rows: List[Dict[str, Any]], lookup: Dict[Any, float], key: str) -> int:
        matched = {o.get(key) for o in rows}
        return sum(1 for k in lookup if k not in matched)

    return {
        "outcomes": len(outcomes),
        "effort": {
            "decisions": len(effort_by_turn),
            "decisions_above": effort_dec["above"],
            "decisions_below": effort_dec["below"],
            "above": {"joined": len(eff_out["above"]), "rate": _rate(eff_out["above"])},
            "below": {"joined": len(eff_out["below"]), "rate": _rate(eff_out["below"])},
            "unjoined_outcomes": eff_out["unjoined"],
            # Coverage counts every row: an explored turn that recorded an outcome is
            # covered, whichever effort it ran at.
            "uncovered": _uncovered(outcomes, effort_by_turn, "turn_key"),
            "explored": {
                "rows": len(off_policy),
                "above": {"joined": len(exp_out["above"]), "rate": _rate(exp_out["above"])},
                "below": {"joined": len(exp_out["below"]), "rate": _rate(exp_out["below"])},
            },
        },
        "escalation": {
            "decisions": len(esc_by_session),
            "decisions_above": esc_dec["above"],
            "decisions_below": esc_dec["below"],
            "above": {"joined": len(esc_out["above"]), "rate": _rate(esc_out["above"])},
            "below": {"joined": len(esc_out["below"]), "rate": _rate(esc_out["below"])},
            "unjoined_outcomes": esc_out["unjoined"],
            "uncovered": _uncovered(delegated, esc_by_session, "session_id"),
        },
    }


def _explored_lines(explored: Dict[str, Any], threshold: float) -> List[str]:
    """The off-policy column, rendered only when there is one.

    With exploration off this is zero rows, and printing `n/a` against a cut nobody
    deviated from would read as a measurement that came back empty rather than as an
    experiment that was never run. The counts above and below are the point of the block:
    a difference is only worth reading with enough turns in a band to carry it.
    """
    if not explored.get("rows"):
        return []
    return [
        f"  off-policy (explored, {explored['rows']} row(s)) -- the other effort, same turns:",
        f"    above  P(hard) >= {threshold:g}: {explored['above']['joined']} row(s), "
        f"pass rate {_fmt_rate(explored['above']['rate'])}",
        f"    below  P(hard) <  {threshold:g}: {explored['below']['joined']} row(s), "
        f"pass rate {_fmt_rate(explored['below']['rate'])}",
    ]


def _fmt_rate(rate: Optional[float]) -> str:
    return "n/a" if rate is None else f"{rate * 100:5.1f}%"


def _fmt_bucket(b: Dict[str, Any], decisions: int) -> str:
    joined = b["joined"]
    return f"{decisions} decision(s), {joined} joined, pass rate {_fmt_rate(b['rate'])}"


def build_report(outcomes: List[Dict[str, Any]], effort: List[Dict[str, Any]],
                 escalation: List[Dict[str, Any]], hard_threshold: float,
                 beyond_threshold: float) -> str:
    """The whole point of the ledger, as text a person can read off.

    Says plainly how many decisions it had to work with, the pass rate in each bucket,
    and how many predictions went unrecorded (the coverage gap).
    """
    a = analyze(outcomes, effort, escalation, hard_threshold, beyond_threshold)
    eff, esc = a["effort"], a["escalation"]

    lines = [
        f"Ledger: {a['outcomes']} outcome row(s); "
        f"{eff['decisions']} effort decision(s); {esc['decisions']} escalation decision(s).",
        "",
        f"Effort threshold (HARD_THRESHOLD = {hard_threshold:g}):",
        f"  above  P(hard) >= {hard_threshold:g}: "
        f"{_fmt_bucket(eff['above'], eff['decisions_above'])}",
        f"  below  P(hard) <  {hard_threshold:g}: "
        f"{_fmt_bucket(eff['below'], eff['decisions_below'])}",
        f"  unjoined outcome rows: {eff['unjoined_outcomes']}",
        f"  effort decisions with no recorded outcome: {eff['uncovered']}",
        *_explored_lines(eff["explored"], hard_threshold),
        "",
        f"Escalation threshold (BEYOND_THRESHOLD = {beyond_threshold:g}):",
        f"  above  p_beyond >= {beyond_threshold:g}: "
        f"{_fmt_bucket(esc['above'], esc['decisions_above'])}",
        f"  below  p_beyond <  {beyond_threshold:g}: "
        f"{_fmt_bucket(esc['below'], esc['decisions_below'])}",
        f"  unjoined outcome rows: {esc['unjoined_outcomes']}",
        f"  escalation decisions with no recorded outcome: {esc['uncovered']}",
        "",
        f"Coverage: {eff['decisions'] + esc['decisions']} prediction(s), "
        f"{eff['uncovered'] + esc['uncovered']} with no recorded outcome "
        f"(a delegated attempt whose outcome was never logged).",
    ]
    return "\n".join(lines)
