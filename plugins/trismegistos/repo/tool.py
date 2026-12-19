"""``repo_select(query)``: choose the repository this session works in.

A skill cannot move a session's working directory; only Hermes' project machinery can,
because the GUI gateway owns the session's cwd and the terminal's ``docker run -w`` follows
it. So this tool does the finding (``<org>/<repo>`` under the roots, narrowed by a typed
query) and hands the moving to the same two calls the built-in ``desktop_project`` tool
makes: create a Project anchored at the repo (idempotent per folder), then switch this chat
into it. Desktop's status bar and diff follow the Project; the terminal follows the cwd.

On the GUI the move lands when the calling turn ends, so the commands of that turn still run
in the old folder. The result says so, and ``/repo`` should be the whole turn.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from . import scan, settings

SCHEMA = {
    "description": ("Choose the repository this session works in. Pass words of the repo's "
                    "<org>/<repo>; one match moves the session's working directory there, several "
                    "are listed for the user to pick, none says so. No query lists everything."),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string",
                      "description": "Words to find in <org>/<repo>, e.g. 'acme api'. Empty lists all."},
        },
    },
}


def _projects():
    """Hermes' project tools, or None outside Hermes (the tests inject a stand-in)."""
    try:
        from tools import project_tools
    except ImportError:
        return None
    return project_tools


def _move(repo: scan.Repo, task_id: Optional[str], projects: Any) -> Dict[str, Any]:
    created = json.loads(projects.project_create(name=repo.label, path=repo.path, task_id=task_id))
    if not created.get("success"):
        return {"selected": None, "error": created.get("error", "could not create the project")}
    moved = json.loads(projects.project_switch(project=created["id"], task_id=task_id))
    if not moved.get("success"):
        return {"selected": None, "error": moved.get("error", "could not switch the project")}
    out: Dict[str, Any] = {"selected": repo.label, "path": repo.path, "moved": moved.get("moved")}
    if moved.get("note"):
        out["note"] = moved["note"]
    if moved.get("not_moved_reason"):
        out["not_moved_reason"] = moved["not_moved_reason"]
    return out


class Picker:
    def __init__(self, projects: Any = None) -> None:
        self._projects = projects

    def select(self, args: Dict[str, Any], task_id: Optional[str] = None, **_: Any) -> str:
        cfg = settings.load()
        roots = cfg["roots"]
        repos = scan.scan(roots)
        query = str(args.get("query") or "").strip()
        hits = scan.match(repos, query)
        limit = int(cfg["list_limit"])
        # An empty query lists even when one repo exists: moving a session is not a default.
        if len(hits) != 1 or not query:
            return json.dumps({
                "selected": None, "total": len(hits),
                "matches": [r.label for r in hits[:limit]],
                "truncated": len(hits) > limit,
                "note": ("no repository matches" if not hits else
                         "ask the user which one, then call repo_select again with that exact "
                         "<org>/<repo>")})
        repo = hits[0]
        if not scan.inside(repo.path, roots):  # a symlinked repo can point out of the mount
            return json.dumps({"selected": None, "error": f"{repo.path} resolves outside {roots}: "
                               "the sandbox cannot see it"})
        projects = self._projects or _projects()
        if projects is None:
            return json.dumps({"selected": None, "path": repo.path,
                               "error": "not running inside Hermes: the working directory cannot be moved"})
        return json.dumps(_move(repo, task_id, projects))


def register(ctx, picker: Optional[Picker] = None) -> Picker:
    """Register into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes collapses
    the tool list to that toolset (plus MCP), so a tool anywhere else would silently disappear."""
    picker = picker or Picker()
    ctx.register_tool(name="repo_select", toolset="coding", schema=SCHEMA, handler=picker.select,
                      description="Choose the repository this session works in.", emoji="📂")
    return picker
