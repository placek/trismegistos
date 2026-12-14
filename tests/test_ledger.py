import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from escalate import outcomes, report, tool

ROOT = Path(__file__).resolve().parents[1]


def _load(name, relpath):
    """Import a module from a path not on sys.path (the shim), without polluting
    sys.path. Runs the module top-level, which is stdlib-only and side-effect-free
    at import time (no server, no torch)."""
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


shim = _load("effort_server_for_test", "effort/server.py")


@pytest.fixture
def world(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    return {"home": home}


def ledger_rows(world):
    return outcomes.load(world["home"] / "escalation" / "outcomes.jsonl")


def rec(esc, **over):
    args = {
        "ticket": "docs/issues/f/01-do-the-thing.md",
        "receiver": "child",
        "verdict": "pass",
        "acceptance": "make test",
        "effort": "medium",
        "turn": "Fix the failing test",
    }
    args.update(over)
    return json.loads(esc.record(args, session_id="s1"))


# -- the writer: one row per delegated attempt, written when the verdict is known -----

def test_record_writes_one_distinguishable_row(world):
    res = rec(tool.Escalator())
    assert res["status"] == "recorded"
    rows = ledger_rows(world)
    assert len(rows) == 1
    row = rows[0]
    assert row["ticket"] == "docs/issues/f/01-do-the-thing.md"
    assert row["receiver"] == "child"
    assert row["verdict"] == "pass"
    assert row["acceptance"] == "make test"
    assert row["effort"] == "medium"
    assert row["session_id"] == "s1"
    assert row["turn_key"] == outcomes.turn_key("Fix the failing test")
    assert row["ts"] > 0


def test_record_accepts_an_inline_task(world):
    """Inline work is checkable work, so it gets a row (ticket 02).

    01 scoped recording to delegated attempts on the premise that inline work had no
    acceptance check to pass. The working practice is inline-first, so that premise went
    stale and the ledger captured only the hardest tail -- the worst selection bias there
    is for calibrating HARD_THRESHOLD, since the routine turns that make up the bulk were
    never labelled.
    """
    res = rec(tool.Escalator(), receiver="inline")
    assert res["status"] == "recorded"
    [row] = ledger_rows(world)
    assert row["receiver"] == "inline"
    assert row["turn_key"] == outcomes.turn_key("Fix the failing test")


def test_record_is_append_only_and_distinguishable(world):
    esc = tool.Escalator()
    rec(esc, verdict="pass", receiver="child", turn="First turn")
    rec(esc, verdict="fail", receiver="claude", turn="Second turn")
    rows = ledger_rows(world)
    assert len(rows) == 2                       # append-only: nothing rewritten
    assert [r["verdict"] for r in rows] == ["pass", "fail"]
    assert [r["receiver"] for r in rows] == ["child", "claude"]
    assert rows[0]["turn_key"] != rows[1]["turn_key"]   # different turns -> different keys
    assert rows[0]["ts"] <= rows[1]["ts"]


def test_record_requires_the_fields(world):
    esc = tool.Escalator()
    assert "error" in rec(esc, receiver="")          # not a receiver
    assert "error" in rec(esc, verdict="maybe")      # not a verdict
    assert "error" in rec(esc, ticket="")
    assert "error" in rec(esc, acceptance="")
    assert "error" in rec(esc, turn="   ")
    assert ledger_rows(world) == []                  # a rejection writes nothing


def test_record_outcome_registers_into_coding():
    # AGENTS.md coupling rule: plugin tools register into the `coding` toolset.
    class Ctx:
        def __init__(self):
            self.tools = []

        def register_tool(self, **kw):
            self.tools.append(kw)

    ctx = Ctx()
    tool.register(ctx)
    names = {t["name"]: t for t in ctx.tools}
    assert names["record_outcome"]["toolset"] == "coding"
    assert "turn" in names["record_outcome"]["schema"]["parameters"]["required"]


# -- the join key: the shim's turn id must equal the ledger's, for the same turn ------

def test_turn_key_matches_the_shim():
    messages = [
        {"role": "user", "content": "Fix the failing test in tests/test_x.py"},
        {"role": "assistant", "content": "On it."},
        {"role": "user", "content": "Now also add a regression test."},
    ]
    last_user = "Now also add a regression test."
    assert shim.turn_key(messages) == outcomes.turn_key(last_user)
    assert len(shim.turn_key(messages)) == 16


def test_turn_key_trims_to_the_tail_like_the_judge():
    long_turn = "x" * 5000                       # over the 3000-char tail the judge trims to
    assert shim.turn_key([{"role": "user", "content": long_turn}]) == outcomes.turn_key(long_turn)


# -- the join and the bucketing, with fixture rows (the acceptance criterion) ----------

def test_analyze_buckets_and_joins():
    rows = [
        {"turn_key": "t1", "session_id": "s1", "verdict": "pass"},
        {"turn_key": "t2", "session_id": "s1", "verdict": "fail"},
        {"turn_key": "t3", "session_id": "s2", "verdict": "pass"},
        {"turn_key": "t4", "session_id": "s9", "verdict": "pass"},   # joins to no decision
    ]
    effort = [
        {"turn_key": "t1", "p": 0.65},
        {"turn_key": "t2", "p": 0.32},
        {"turn_key": "t3", "p": 0.90},
        {"turn_key": "t5", "p": 0.10},          # a decision with no outcome (uncovered)
    ]
    escalation = [
        {"session_id": "s1", "p_beyond": 0.70},
        {"session_id": "s2", "p_beyond": 0.20},
        {"session_id": "s3", "p_beyond": 0.80},  # no outcome (uncovered)
        {"session_id": "s9", "p_beyond": None},  # no numeric p -> not a decision
    ]
    a = report.analyze(rows, effort, escalation, 0.5, 0.5)

    # effort side
    assert a["effort"]["decisions"] == 4
    assert a["effort"]["decisions_above"] == 2       # t1, t3
    assert a["effort"]["decisions_below"] == 2       # t2, t5
    assert a["effort"]["above"]["joined"] == 2 and a["effort"]["above"]["rate"] == 1.0
    assert a["effort"]["below"]["joined"] == 1 and a["effort"]["below"]["rate"] == 0.0
    assert a["effort"]["unjoined_outcomes"] == 1     # t4
    assert a["effort"]["uncovered"] == 1            # t5

    # escalation side: s1 carries two outcomes (one pass, one fail)
    assert a["escalation"]["decisions"] == 3         # s1, s2, s3 (s9 has no numeric p)
    assert a["escalation"]["decisions_above"] == 2   # s1, s3
    assert a["escalation"]["decisions_below"] == 1   # s2
    assert a["escalation"]["above"]["joined"] == 2 and a["escalation"]["above"]["rate"] == 0.5
    assert a["escalation"]["below"]["joined"] == 1 and a["escalation"]["below"]["rate"] == 1.0
    assert a["escalation"]["unjoined_outcomes"] == 1  # t4/s9
    assert a["escalation"]["uncovered"] == 1          # s3


def test_inline_rows_count_for_effort_and_not_for_escalation():
    """Ticket 02: one ledger, two readings.

    HARD_THRESHOLD is about how hard a turn was, so every checkable task informs it.
    BEYOND_THRESHOLD is about whether work should have been handed off, so only rows where
    it WAS handed off can speak to it -- an inline row in those buckets would be evidence
    for a decision that was never faced.

    A row with no `receiver` still counts on both sides: every row written before this
    ticket was delegated by construction, since `inline` was not a value the recorder would
    accept, so dropping them would delete the escalation side's entire history.
    """
    rows = [
        {"turn_key": "t1", "session_id": "s1", "verdict": "pass", "receiver": "inline"},
        {"turn_key": "t2", "session_id": "s1", "verdict": "fail", "receiver": "child"},
        {"turn_key": "t3", "session_id": "s2", "verdict": "pass"},   # pre-02 row, no receiver
    ]
    effort = [{"turn_key": "t1", "p": 0.9}, {"turn_key": "t2", "p": 0.9}, {"turn_key": "t3", "p": 0.9}]
    escalation = [{"session_id": "s1", "p_beyond": 0.9}, {"session_id": "s2", "p_beyond": 0.9}]
    a = report.analyze(rows, effort, escalation, 0.5, 0.5)

    # Effort side counts all three: two passes and a fail above the cut.
    assert a["effort"]["above"]["joined"] == 3
    assert a["effort"]["above"]["rate"] == pytest.approx(2 / 3)

    # Escalation side drops the inline row only: the child's fail and the pre-02 pass stay.
    assert a["escalation"]["above"]["joined"] == 2
    assert a["escalation"]["above"]["rate"] == 0.5

    # ...and the inline row must not count as coverage of s1 either, or the ledger would
    # report an escalation decision as labelled when nothing labelled it.
    assert a["escalation"]["uncovered"] == 0   # s1 via the child row, s2 via the pre-02 row


def test_an_inline_only_session_leaves_its_escalation_decision_uncovered():
    """The coverage gap the narrowing exists to keep visible."""
    rows = [{"turn_key": "t1", "session_id": "s1", "verdict": "pass", "receiver": "inline"}]
    escalation = [{"session_id": "s1", "p_beyond": 0.9}]
    a = report.analyze(rows, [{"turn_key": "t1", "p": 0.9}], escalation, 0.5, 0.5)
    assert a["effort"]["above"]["joined"] == 1        # the task was checked
    assert a["escalation"]["above"]["joined"] == 0    # but nothing was handed off
    assert a["escalation"]["uncovered"] == 1


def test_analyze_is_empty_when_there_is_nothing():
    a = report.analyze([], [], [], 0.5, 0.5)
    assert a["effort"]["decisions"] == 0
    assert a["escalation"]["decisions"] == 0
    assert a["effort"]["above"]["rate"] is None      # no fabricated zeros


def test_build_report_states_counts_and_coverage():
    rows = [{"turn_key": "t1", "session_id": "s1", "verdict": "pass"}]
    effort = [{"turn_key": "t1", "p": 0.65}]
    escalation = [{"session_id": "s1", "p_beyond": 0.70},
                  {"session_id": "s2", "p_beyond": 0.90}]   # s2 has no outcome -> a miss
    text = report.build_report(rows, effort, escalation, 0.5, 0.5)
    assert "1 outcome row(s)" in text
    assert "effort decision(s)" in text
    assert "escalation decision(s)" in text
    assert "Coverage:" in text
    assert "with no recorded outcome" in text
    assert "100.0%" in text                          # the pass rate in the above bucket


# -- the driver (make report): reads both sides, and says so on an empty ledger --------

def test_report_driver_on_empty_ledger(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "home"))
    mod = _load("scripts_report_for_test", "scripts/report.py")
    rc = mod.main()
    out = capsys.readouterr().out
    assert rc == 0
    assert "No outcome rows recorded yet" in out


def _ledger_home(tmp_path):
    """A HERMES_HOME holding one outcome row joined to one escalation decision."""
    home = tmp_path / "home"
    esc = home / "escalation"
    esc.mkdir(parents=True)
    (esc / "outcomes.jsonl").write_text(
        '{"turn_key":"t1","session_id":"s1","verdict":"pass","ts":1}\n')
    (esc / "decisions.jsonl").write_text(
        '{"session_id":"s1","p_beyond":0.7,"ts":1}\n')
    return home


def _journal(monkeypatch, mod, stdout):
    """Answer the driver's one `journalctl` call with *stdout*, or with OSError when it is
    None (journalctl absent).

    The third side of the join is the shim's journal, and the driver shells out for it.
    That made the two branches below depend on the host: in the sandbox journalctl is
    missing, on the box running the real trismegistos-effort.service it answers with that
    service's own decisions -- for a HERMES_HOME under tmp_path, which has nothing to do
    with them. Both branches are pinned here instead.
    """
    def run(*_args, **_kwargs):
        if stdout is None:
            raise FileNotFoundError("journalctl")
        return subprocess.CompletedProcess([], 0, stdout=stdout, stderr="")

    monkeypatch.setattr(mod.subprocess, "run", run)


def test_report_driver_reads_the_ledger_and_reports(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HERMES_HOME", str(_ledger_home(tmp_path)))
    mod = _load("scripts_report_for_test", "scripts/report.py")
    _journal(monkeypatch, mod, None)
    rc = mod.main()
    out = capsys.readouterr().out
    assert rc == 0
    assert "1 outcome row(s)" in out
    assert "0 effort decision(s)" in out
    assert "effort decisions unavailable" in out


def test_report_driver_parses_the_shim_journal(tmp_path, monkeypatch, capsys):
    """The other branch: journalctl answers, so the effort side joins and is bucketed."""
    monkeypatch.setenv("HERMES_HOME", str(_ledger_home(tmp_path)))
    mod = _load("scripts_report_for_test", "scripts/report.py")
    _journal(monkeypatch, mod, "\n".join([
        "Dec 11 12:00:00 host trismegistos-effort[1]: effort=high turn=t1 (P(hard)=0.7 >= 0.5)",
        "Dec 11 12:00:01 host trismegistos-effort[1]: starting up",  # no match, skipped
    ]) + "\n")
    rc = mod.main()
    out = capsys.readouterr().out
    assert rc == 0
    assert "1 effort decision(s)" in out
    assert "effort decisions unavailable" not in out
    assert "100.0%" in out                           # the pass in the above-threshold bucket
    assert "unjoined outcome rows: 0" in out         # turn_key t1 joined both sides
