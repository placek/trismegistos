import importlib.util
import json
from pathlib import Path

import pytest

from escalate import outcomes, tool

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
