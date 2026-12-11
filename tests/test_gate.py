"""The orchestrator gate: what reaches the human, what passes, and what grants coverage.

The hook is the only thing standing between "the model decided to run /ship" and an hour
of work nobody ordered, so each rule here is one way that could go wrong: a procedure
gated by mistake, an orchestrator slipping through, a skill the agent wrote itself
granting passage, or a session's yes leaking into the next.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def gate():
    pkg_name = "gate_pkg"
    spec = importlib.util.spec_from_file_location(
        pkg_name, ROOT / "plugins/trismegistos/gate/__init__.py",
        submodule_search_locations=[str(ROOT / "plugins/trismegistos/gate")])
    pkg = importlib.util.module_from_spec(spec)
    sys.modules[pkg_name] = pkg
    spec.loader.exec_module(pkg)
    return pkg


def skill(root: Path, name: str, tag: str, body: str = "") -> Path:
    directory = root / name
    directory.mkdir(parents=True)
    (directory / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {name} does a thing. Second sentence.\n"
        f"metadata:\n  hermes:\n    tags: [{tag}]\n---\n\n# {name.title()}\n\n{body}\n",
        encoding="utf-8")
    return directory


@pytest.fixture
def tree(tmp_path, gate, monkeypatch):
    """A skills root with one of each shape, plus a curated skill that must not count."""
    root = tmp_path / "skills"
    root.mkdir()
    skill(root, "ship", "orchestrator", "Load the `implement` skill, then `review`.")
    skill(root, "implement", "orchestrator", "Work the tickets.")
    skill(root, "review", "orchestrator", "Three axes over one diff.")
    skill(root, "deepen", "orchestrator", "Scan for deepening opportunities.")
    skill(root, "tdd", "procedure", "Red, then green.")
    skill(root, "verify", "rule", "Evidence before claims.")
    skill(root / ".curated", "sneaky", "orchestrator", "Load `deepen` and `ship`.")
    monkeypatch.setenv("TRISMEGISTOS_GATE_CONFIG", str(tmp_path / "absent.yaml"))
    monkeypatch.setattr(gate.settings, "skills_root", lambda cfg=None: root)
    gate.hook.reset_caches()
    return root


def view(name, **extra):
    return {"tool_name": "skill_view", "args": {"name": name, **extra}, "session_id": "s1"}


def test_an_orchestrator_the_model_loads_reaches_the_gate(gate, tree):
    directive = gate.hook.pre_tool_call(**view("ship"))
    assert directive["action"] == "approve"
    assert directive["rule_key"] == "orchestrator:ship"
    # The reason has to tell the user what they are approving, in their terms.
    assert "ship" in directive["message"] and "orchestrator" in directive["message"]


def test_a_procedure_or_a_rule_never_reaches_the_gate(gate, tree):
    assert gate.hook.pre_tool_call(**view("tdd")) is None
    assert gate.hook.pre_tool_call(**view("verify")) is None


def test_reading_a_reference_file_of_a_loaded_skill_is_not_a_load(gate, tree):
    """`skill_view(name, file_path=...)` reaches into a skill already loaded: the gate for
    it was passed when SKILL.md was read, and asking twice teaches clicking yes."""
    assert gate.hook.pre_tool_call(**view("ship", file_path="references/x.md")) is None


def test_another_tool_is_not_the_gates_business(gate, tree):
    assert gate.hook.pre_tool_call(tool_name="terminal", args={"command": "ls"}) is None


def test_one_yes_covers_the_tree_the_orchestrator_announced(gate, tree):
    gate.hook.post_tool_call(**view("ship"))           # the load that was approved
    assert gate.hook.pre_tool_call(**view("implement")) is None   # named by ship
    assert gate.hook.pre_tool_call(**view("review")) is None      # named by ship
    # deepen is not in ship's body, so it is a second decision.
    assert gate.hook.pre_tool_call(**view("deepen"))["action"] == "approve"


def test_a_blocked_load_grants_nothing(gate, tree):
    """post_tool_call carries the error of a call that failed; it is not a yes."""
    gate.hook.post_tool_call(error_type="ToolError", **view("ship"))
    assert gate.hook.pre_tool_call(**view("implement"))["action"] == "approve"


def test_approval_does_not_leak_into_another_session(gate, tree):
    gate.hook.post_tool_call(**view("ship"))
    other = dict(view("implement"), session_id="s2")
    assert gate.hook.pre_tool_call(**other)["action"] == "approve"


def test_a_session_that_ended_is_forgotten(gate, tree):
    gate.hook.post_tool_call(**view("ship"))
    gate.hook.on_session_end(session_id="s1")
    assert gate.hook.pre_tool_call(**view("implement"))["action"] == "approve"


def test_a_curated_skill_is_neither_gated_nor_a_source_of_coverage(gate, tree):
    """Only `<root>/<name>/SKILL.md` is read. A skill the agent wrote into `.curated/`
    could otherwise name every orchestrator and hand itself the whole tree."""
    assert gate.hook.category(".curated/sneaky", tree) is None
    assert gate.hook.pre_tool_call(**view(".curated/sneaky")) is None
    gate.hook.post_tool_call(**view(".curated/sneaky"))
    assert gate.hook.pre_tool_call(**view("deepen"))["action"] == "approve"


def test_a_name_that_climbs_out_of_the_tree_gets_no_tag(gate, tree):
    for name in ("../ship", "plugin:ship", ".hidden", ""):
        assert gate.hook.category(name, tree) is None


def test_the_gate_can_be_switched_off(gate, tree, tmp_path, monkeypatch):
    off = tmp_path / "gate.yaml"
    off.write_text("enabled: false\n", encoding="utf-8")
    monkeypatch.setenv("TRISMEGISTOS_GATE_CONFIG", str(off))
    assert gate.hook.pre_tool_call(**view("ship")) is None


def test_the_sweep_moves_one_generation(gate, tmp_path):
    root = tmp_path / "scratch"
    (root / "sess-1").mkdir(parents=True)
    (root / "sess-1" / "probe.py").write_text("print(1)\n", encoding="utf-8")
    (root / ".last").mkdir()
    (root / ".last" / "older.txt").write_text("stale\n", encoding="utf-8")

    moved = gate.sweep.sweep("sess-1", root)

    assert moved == root / ".last"
    assert (root / ".last" / "probe.py").is_file()
    assert not (root / ".last" / "older.txt").exists()   # one generation, not a pile
    assert not (root / "sess-1").exists()


def test_the_sweep_touches_nothing_outside_the_scratch_root(gate, tmp_path):
    root = tmp_path / "scratch"
    root.mkdir()
    outside = tmp_path / "precious"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep\n", encoding="utf-8")

    for session in ("../precious", "/etc", ".last", "", "a/b"):
        assert gate.sweep.sweep(session, root) is None
    assert (outside / "keep.txt").is_file()


def test_an_empty_session_directory_leaves_no_generation(gate, tmp_path):
    root = tmp_path / "scratch"
    (root / "sess-2").mkdir(parents=True)
    assert gate.sweep.sweep("sess-2", root) is None
    assert not (root / "sess-2").exists()
    assert not (root / ".last").exists()


def test_a_missing_skills_root_is_reported_rather_than_silently_open(gate, tmp_path, monkeypatch, caplog):
    """Reading an absent tree makes every skill untagged, which would turn the gate off
    without a word. It still fails open -- blocking every skill load would be worse -- so
    the warning is the only way anyone finds out."""
    monkeypatch.setenv("TRISMEGISTOS_GATE_CONFIG", str(tmp_path / "absent.yaml"))
    monkeypatch.setattr(gate.settings, "skills_root", lambda cfg=None: tmp_path / "nowhere")
    gate.hook._warned_root = False
    with caplog.at_level("WARNING"):
        assert gate.hook.pre_tool_call(**view("ship")) is None
    assert any("skills root" in r.message for r in caplog.records)
