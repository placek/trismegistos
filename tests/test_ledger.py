import json

import pytest

from escalate import outcomes, tool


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
        "ticket": ".todo/f/01-do-the-thing.md",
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
    assert row["ticket"] == ".todo/f/01-do-the-thing.md"
    assert row["receiver"] == "child"
    assert row["verdict"] == "pass"
    assert row["acceptance"] == "make test"
    assert row["effort"] == "medium"
    assert row["session_id"] == "s1"
    assert row["turn_key"] == outcomes.turn_key("Fix the failing test")
    assert row["ts"] > 0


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
