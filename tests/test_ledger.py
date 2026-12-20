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


def test_record_accepts_a_heavy_card_as_a_delegated_attempt(world):
    """The heavy profile is the second receiver of a card (claudius first, heavy when claudius
    fails). Before it was a value, a heavy outcome could not be recorded at all."""
    res = rec(tool.Escalator(), receiver="heavy")
    assert res["status"] == "recorded"
    [row] = ledger_rows(world)
    assert row["receiver"] == "heavy"
    assert "heavy" in outcomes.DELEGATED_RECEIVERS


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

# -- off-policy exploration: the counterfactual column (ticket 03) ---------------------

def test_exploration_is_off_by_default(monkeypatch):
    """The knob defaults to 0, and 0 must mean today's behaviour exactly.

    Exploration changes what effort REAL tasks run at: a hard task deliberately run at
    medium can fail because of the experiment rather than the model. So off is the default
    and the no-op has to be total -- the greedy pick, unflagged.
    """
    assert shim.EXPLORE == 0.0, "the exploration fraction must default to off"
    for greedy in ("medium", "xhigh"):
        for tkey in ("0" * 16, "f" * 16, shim.turn_key([{"role": "user", "content": "hi"}])):
            assert shim.explore(greedy, tkey) == (greedy, False)


def test_exploration_flips_a_fraction_deterministically(monkeypatch):
    """With the knob on: the OTHER level, for about epsilon of turns, reproducibly.

    Deterministic on the turn key rather than the clock, because `make test` has to be able
    to reproduce a decision, and because a turn replayed mid-task must not change effort
    under the model's feet.
    """
    monkeypatch.setattr(shim, "EXPLORE", 0.2)
    keys = [shim.turn_key([{"role": "user", "content": f"task {i}"}]) for i in range(2000)]

    flipped = [k for k in keys if shim.explore("medium", k)[1]]
    assert 0.17 < len(flipped) / len(keys) < 0.23, "the flipped fraction must track epsilon"

    # The flip is to the other member of the pair, both ways.
    assert shim.explore("medium", flipped[0]) == ("xhigh", True)
    assert shim.explore("xhigh", flipped[0]) == ("medium", True)

    # Same key, same verdict -- twice, and under a different greedy pick.
    for k in keys[:50]:
        assert shim.explore("medium", k)[1] == shim.explore("medium", k)[1]
        assert shim.explore("medium", k)[1] == shim.explore("xhigh", k)[1]

    # A different seed selects a different subset, which is what makes a run repeatable
    # rather than fixed forever.
    monkeypatch.setattr(shim, "EXPLORE_SEED", "other")
    assert [k for k in keys if shim.explore("medium", k)[1]] != flipped


def test_exploration_never_flips_outside_the_live_pair(monkeypatch):
    """`low` is not in the live set, so there is no counterfactual to ask for."""
    monkeypatch.setattr(shim, "EXPLORE", 1.0)
    key = shim.turn_key([{"role": "user", "content": "task"}])
    assert shim.explore("low", key) == ("low", False)
    assert shim.explore("medium", key) == ("xhigh", True)
    # No key means nothing to be deterministic on, so it cannot be explored either.
    assert shim.explore("medium", "") == ("medium", False)


def test_the_decision_carries_every_field_the_report_joins_on(monkeypatch):
    """One line per turn, and it has to answer the counterfactual question on its own.

    `make report` reads this line out of the shim's journal. Without greedy_effort and
    explored beside the actual effort, an explored turn is indistinguishable from a policy
    that simply chose differently -- and the on-policy pass rate would absorb the
    experiment it was supposed to be measured against.
    """
    body = {"messages": [{"role": "user", "content": "Fix the failing test"}]}
    monkeypatch.setattr(shim, "effort_for", lambda b: ("medium", "P(hard)=0.320 < 0.5"))

    monkeypatch.setattr(shim, "EXPLORE", 0.0)
    d = shim.decide(body)
    assert (d.actual, d.greedy, d.explored) == ("medium", "medium", False)
    assert d.turn_key == shim.turn_key(body["messages"])

    monkeypatch.setattr(shim, "EXPLORE", 1.0)
    d = shim.decide(body)
    assert (d.actual, d.greedy, d.explored) == ("xhigh", "medium", True)

    line = d.log_line()
    for field in (f"effort={d.actual}", f"turn={d.turn_key}", "P(hard)=0.320",
                  f"greedy={d.greedy}", "explored=true"):
        assert field in line, f"{field!r} missing from {line!r}"


def test_the_log_line_keeps_the_shape_the_report_already_parses(monkeypatch):
    """`effort=<level> turn=<key> (` is a parse the report driver already depends on.

    The new fields go after the reason, not between these two, because report.py matches
    them adjacently -- rearranging the prefix would break every existing journal line's
    reading as surely as not logging at all.
    """
    monkeypatch.setattr(shim, "effort_for", lambda b: ("xhigh", "P(hard)=0.900 >= 0.5"))
    monkeypatch.setattr(shim, "EXPLORE", 0.0)
    line = shim.decide({"messages": [{"role": "user", "content": "x"}]}).log_line()
    driver = _load("scripts_report_parse_check", "scripts/report.py")
    assert driver._EFFORT_LINE.search(line), "the report driver can no longer parse the line"
    assert driver._P_HARD.search(line), "the probability is no longer findable"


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


def test_an_explored_turn_does_not_move_the_on_policy_rate():
    """Ticket 03's whole point: the experiment must not contaminate what it measures.

    Both turns sit above the threshold. The on-policy one ran the greedy xhigh and passed;
    the explored one was flipped down to medium and failed. Averaged together that reads as
    a 50% pass rate above the cut -- which is neither the policy's rate nor the
    counterfactual's, and would make the threshold look worse the more you explored it.
    """
    rows = [
        {"turn_key": "t1", "session_id": "s1", "verdict": "pass", "receiver": "inline"},
        {"turn_key": "t2", "session_id": "s1", "verdict": "fail", "receiver": "inline"},
    ]
    effort = [
        {"turn_key": "t1", "p": 0.9, "greedy": "xhigh", "explored": False},
        {"turn_key": "t2", "p": 0.9, "greedy": "xhigh", "explored": True},
    ]
    a = report.analyze(rows, effort, [], 0.5, 0.5)

    # On-policy: the policy's own rate above the cut, with the experiment taken out.
    assert a["effort"]["above"]["joined"] == 1
    assert a["effort"]["above"]["rate"] == 1.0

    # Off-policy: the other column of the function, bucketed by the same P(hard) side so
    # the two are comparable.
    assert a["effort"]["explored"]["above"]["joined"] == 1
    assert a["effort"]["explored"]["above"]["rate"] == 0.0
    assert a["effort"]["explored"]["rows"] == 1

    # The decisions count is unchanged: both turns were still decisions the policy made.
    assert a["effort"]["decisions"] == 2
    assert a["effort"]["decisions_above"] == 2


def test_with_no_exploration_the_off_policy_side_is_empty():
    """The default has to read as absent, not as a zero that looks like a measurement."""
    rows = [{"turn_key": "t1", "session_id": "s1", "verdict": "pass"}]
    effort = [{"turn_key": "t1", "p": 0.9, "greedy": "xhigh", "explored": False}]
    a = report.analyze(rows, effort, [], 0.5, 0.5)
    assert a["effort"]["explored"]["rows"] == 0
    assert a["effort"]["explored"]["above"]["rate"] is None
    assert a["effort"]["above"]["rate"] == 1.0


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

def test_the_report_shows_the_off_policy_column_only_when_it_exists():
    """Zero explored rows must read as an experiment never run, not one that came back empty."""
    rows = [{"turn_key": "t1", "session_id": "s1", "verdict": "pass"}]
    on_policy_only = report.build_report(
        rows, [{"turn_key": "t1", "p": 0.9, "greedy": "xhigh", "explored": False}], [], 0.5, 0.5)
    assert "off-policy" not in on_policy_only

    with_exploration = report.build_report(
        rows + [{"turn_key": "t2", "session_id": "s1", "verdict": "fail"}],
        [{"turn_key": "t1", "p": 0.9, "greedy": "xhigh", "explored": False},
         {"turn_key": "t2", "p": 0.9, "greedy": "xhigh", "explored": True}],
        [], 0.5, 0.5)
    assert "off-policy (explored, 1 row(s))" in with_exploration
    assert "None" not in with_exploration, "a rendered None is a formatting bug, not a datum"
    # The experiment's failure must not appear in the policy's own rate.
    above = [ln for ln in with_exploration.splitlines() if "above  P(hard) >=" in ln]
    assert "100.0%" in above[0], f"on-policy rate absorbed the explored row: {above[0]}"
    assert "0.0%" in above[1], f"off-policy rate not rendered: {above[1]}"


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


def test_report_driver_reads_the_exploration_fields(tmp_path, monkeypatch, capsys):
    """The split only exists if the driver carries `explored` out of the journal.

    analyze can separate the columns, but it is handed rows -- if the parse drops the flag,
    every explored turn arrives looking on-policy and the contamination the split exists to
    prevent happens one layer earlier, silently.
    """
    monkeypatch.setenv("HERMES_HOME", str(_ledger_home(tmp_path)))
    mod = _load("scripts_report_explore", "scripts/report.py")
    _journal(monkeypatch, mod, "\n".join([
        "Dec 14 06:00:00 host trismegistos-effort[1]: "
        "effort=xhigh turn=t1 (P(hard)=0.900 >= 0.5) greedy=xhigh explored=false",
        "Dec 14 06:00:01 host trismegistos-effort[1]: "
        "effort=medium turn=t2 (P(hard)=0.900 >= 0.5) greedy=xhigh explored=true",
        # A line from before ticket 03: no new fields at all. It must still parse, and
        # must read as on-policy rather than as missing data.
        "Dec 14 05:00:00 host trismegistos-effort[1]: "
        "effort=medium turn=t3 (P(hard)=0.320 < 0.5)",
    ]) + "\n")

    rows, unavailable = mod._effort_decisions()
    assert not unavailable
    by_turn = {r["turn_key"]: r for r in rows}
    assert by_turn["t1"]["explored"] is False and by_turn["t1"]["greedy"] == "xhigh"
    assert by_turn["t2"]["explored"] is True and by_turn["t2"]["greedy"] == "xhigh"
    assert by_turn["t2"]["level"] == "medium", "the level logged is the one it actually ran"
    assert by_turn["t3"]["explored"] is False, "a pre-03 line is on-policy, not unknown"
    assert by_turn["t3"]["greedy"] == "medium", "with no greedy logged, the level it ran is it"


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


# -- no-think: the floor below `low`, for a profile that answers out loud -------------

def test_no_think_mode_disables_thinking_instead_of_setting_a_level():
    """`low` is not the floor. Qwen3.8's template reads two keys out of
    chat_template_kwargs, and measured on this host against the live model:

        reasoning_effort=low    -> 155 chars of reasoning, 52 completion tokens
        enable_thinking=false   ->   0 chars,              24 completion tokens

    Both reach the model the same way, so the shim is where the choice belongs. A profile
    whose answers are spoken aloud pays for every thinking token in latency, and buddy's
    llm-proxy reached this conclusion first with the same numbers.
    """
    assert shim.template_kwargs("none") == {"enable_thinking": False}
    # And it must not ALSO send a level: the template would then think at that level.
    assert "reasoning_effort" not in shim.template_kwargs("none")
    for level in shim.LEVELS:
        assert shim.template_kwargs(level) == {"reasoning_effort": level}


def test_no_think_is_an_accepted_fixed_mode_but_never_an_explored_one():
    """Accepted as a human-set mode, excluded from the flip for the reason `low` is: the
    greedy policy never picks it, so flipping into it would compare against a level nothing
    would have chosen."""
    assert "none" in shim.MODES
    assert "none" not in shim.EXPLORE_PAIR
