"""``graft_wire(workdir)``: wire graft into the repository holding *workdir*.

This used to happen as a side effect of route(), the first time a task was delegated into
a checkout. With one model and no rungs there is no route() to hang it on, so it is an
explicit tool: the orchestrator calls it once per new project, and wiring.py still refuses
rather than risk mixing graft's files with uncommitted work.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional, Set

from . import settings, wiring

# The registry splices this in as the `function` object ({**entry.schema, "name": ...}),
# and schema_sanitizer replaces a missing `parameters` with an empty object -- so a bare
# JSON Schema here advertises NO arguments and no description to the model. The
# description= kwarg on register_tool only ever reaches tool_search, never the API.
WIRE_SCHEMA = {
    "description": "Wire graft into a project (AGENTS.md, MCP, graph) and commit only graft's files.",
    "parameters": {
        "type": "object",
        "properties": {
            "workdir": {
                "type": "string",
                "description": "A path inside the git checkout to wire. Must be under graft.workdir_roots.",
            },
        },
        "required": ["workdir"],
    },
}


class Wirer:
    def __init__(self) -> None:
        # A root that failed once is not retried for the life of this process: the failure is
        # almost always the environment (no graft binary, no write access), not the repo.
        self._failed: Set[str] = set()

    def wire(self, args: Dict[str, Any], **_: Any) -> str:
        cfg = settings.load()
        result = wiring.ensure(args.get("workdir") or None, cfg, self._failed)
        return json.dumps(result)


def register(ctx, wirer: Optional[Wirer] = None) -> Wirer:
    """Register into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes collapses
    the tool list to that toolset (plus MCP), so a tool anywhere else would silently disappear."""
    wirer = wirer or Wirer()
    ctx.register_tool(name="graft_wire", toolset="coding", schema=WIRE_SCHEMA, handler=wirer.wire,
                      description="Wire graft into a project (AGENTS.md, MCP, graph) and commit it.",
                      emoji="🌱")
    return wirer
