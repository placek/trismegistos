import json

import pytest

from repo import scan, settings, tool


def make(root, *labels, worktree=()):
    for label in labels:
        (root / label / ".git").mkdir(parents=True)
    for label in worktree:
        (root / label).mkdir(parents=True)
        (root / label / ".git").write_text("gitdir: elsewhere")


class FakeProjects:
    """Stands in for tools.project_tools: the same two calls, the same JSON."""

    def __init__(self, switch=None):
        self.calls = []
        self.switch = switch or {"success": True, "moved": "pending", "note": "moves when the turn ends"}

    def project_create(self, name, path=None, task_id=None):
        self.calls.append(("create", name, path, task_id))
        return json.dumps({"success": True, "id": "p1", "name": name})

    def project_switch(self, project, task_id=None):
        self.calls.append(("switch", project, task_id))
        return json.dumps(self.switch)


@pytest.fixture
def root(tmp_path, monkeypatch):
    cfg = tmp_path / "repo.yaml"
    cfg.write_text(f"roots: ['{tmp_path / 'projects'}']\nlist_limit: 2\n")
    monkeypatch.setenv("TRISMEGISTOS_REPO_CONFIG", str(cfg))
    (tmp_path / "projects").mkdir()
    return tmp_path / "projects"


def run(args, projects=None, task_id="t1"):
    return json.loads(tool.Picker(projects or FakeProjects()).select(args, task_id=task_id))


def test_scan_finds_org_repo_pairs_and_skips_dot_dirs_and_non_repos(root):
    make(root, "acme/api", "acme/web", ".scratch/s1", "solo")
    make(root, worktree=["acme/wt"])
    (root / "acme" / "notes").mkdir()
    found = [r.label for r in scan.scan([str(root)])]
    assert found == ["acme/api", "acme/web", "acme/wt"]


def test_scan_goes_two_levels_and_no_deeper(root):
    make(root, "acme/api/vendor/lib")
    assert [r.label for r in scan.scan([str(root)])] == []


def test_match_needs_every_word_and_ignores_case_and_slash(root):
    make(root, "Acme/Api", "acme/web", "other/api")
    repos = scan.scan([str(root)])
    assert [r.label for r in scan.match(repos, "acme api")] == ["Acme/Api"]
    assert [r.label for r in scan.match(repos, "ACME/api")] == ["Acme/Api"]
    assert len(scan.match(repos, "api")) == 2
    assert len(scan.match(repos, "")) == 3


def test_exact_name_beats_a_longer_name_that_contains_it(root):
    make(root, "acme/api", "acme/api-gateway")
    repos = scan.scan([str(root)])
    assert [r.label for r in scan.match(repos, "api")] == ["acme/api"]
    assert [r.label for r in scan.match(repos, "acme/api")] == ["acme/api"]
    assert len(scan.match(repos, "api-")) == 1


def test_one_match_creates_the_project_then_switches_this_task_into_it(root):
    make(root, "acme/api", "acme/web")
    projects = FakeProjects()
    out = run({"query": "web"}, projects)
    assert out["selected"] == "acme/web" and out["moved"] == "pending"
    assert out["path"].endswith("projects/acme/web") and "turn ends" in out["note"]
    assert projects.calls == [("create", "acme/web", out["path"], "t1"), ("switch", "p1", "t1")]


def test_several_matches_are_listed_and_nothing_moves(root):
    make(root, "acme/api", "acme/app", "other/apple")
    projects = FakeProjects()
    out = run({"query": "ap"}, projects)
    assert out["selected"] is None and out["total"] == 3
    assert out["matches"] == ["acme/api", "acme/app"] and out["truncated"] is True  # list_limit: 2
    assert projects.calls == []


def test_no_query_lists_everything_and_no_match_says_so(root):
    make(root, "acme/api")
    assert run({})["matches"] == ["acme/api"]
    none = run({"query": "zzz"})
    assert none["selected"] is None and none["total"] == 0 and "no repository" in none["note"]


def test_a_symlinked_repo_is_not_offered_at_all(root, tmp_path):
    (tmp_path / "outside" / ".git").mkdir(parents=True)
    (root / "acme").mkdir()
    (root / "acme" / "evil").symlink_to(tmp_path / "outside")
    projects = FakeProjects()
    out = run({"query": "evil"}, projects)
    assert out["selected"] is None and out["total"] == 0 and projects.calls == []
    assert scan.inside(str(root / "acme" / "evil"), [str(root)]) is False  # and the guard agrees


def test_a_switch_that_cannot_move_reports_why(root):
    make(root, "acme/api")
    out = run({"query": "api"}, FakeProjects({"success": True, "moved": False,
                                              "not_moved_reason": "no live GUI session"}))
    assert out["selected"] == "acme/api" and out["moved"] is False and "no live GUI" in out["not_moved_reason"]


def test_a_failed_create_is_an_error_not_a_selection(root):
    make(root, "acme/api")

    class Broken(FakeProjects):
        def project_create(self, name, path=None, task_id=None):
            return json.dumps({"success": False, "error": "slug taken"})

    out = run({"query": "api"}, Broken())
    assert out["selected"] is None and out["error"] == "slug taken"


def test_outside_hermes_the_tool_says_it_cannot_move(root, monkeypatch):
    make(root, "acme/api")
    monkeypatch.setattr(tool, "_projects", lambda: None)
    out = json.loads(tool.Picker().select({"query": "api"}))
    assert out["selected"] is None and "not running inside Hermes" in out["error"]


def test_it_registers_into_the_coding_toolset():
    seen = {}

    class Ctx:
        def register_tool(self, **kw):
            seen.update(kw)

    tool.register(Ctx())
    assert seen["name"] == "repo_select" and seen["toolset"] == "coding"
    assert seen["schema"]["parameters"]["properties"]["query"]


def test_defaults_name_the_projects_tree(monkeypatch, tmp_path):
    monkeypatch.setenv("TRISMEGISTOS_REPO_CONFIG", str(tmp_path / "absent.yaml"))
    assert settings.load()["roots"] == ["/srv/data/projects"]
