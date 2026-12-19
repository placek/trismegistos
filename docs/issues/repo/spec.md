# Pick the repository a session works in

Status: implemented (verify in a live Desktop: the steps under Verification)

## Problem Statement

The agent's working directory is a property of the process, not of the session:
`bin/trismegistos.in` sets `TERMINAL_CWD` once, from the directory the app was launched in,
and a launch from anywhere outside `/srv/data/projects` falls back to the projects root.
Working on one repository then means launching from it, and a session cannot be pointed at
another. Desktop's own branch and diff follow the session's directory, so a `cd` inside a
terminal call does not give them the repo either.

## Solution

Hermes already has the pieces: a per-session cwd (`explicit_cwd`, which the docker backend
turns into `docker run -w`) and first-class Projects that carry a folder. The built-in
`desktop_project` tool moves a session into one, but it needs the folder named by path and is
a GUI-only toolset. `trismegistos/repo` adds `repo_select(query)` in the `coding` toolset:

- scans `<root>/<org>/<repo>` (two levels, `.git` present, dot folders and symlinks skipped);
- narrows by the words typed, case-blind; an exact `org/repo` or repo name wins outright;
- one match: `project_create` (idempotent per folder) then `project_switch`, the two calls
  `desktop_project` makes; several or none: lists and asks; no query: always lists;
- only paths under `roots` (default `/srv/data/projects`, `repo.yaml` beside `config.yaml`).

A `/repo` skill is the typed entry point and the rules around the tool.

## Decisions (from the interview)

- Chosen **at session creation**; moving mid-session is allowed but not encouraged.
- Scan on demand, no registry to keep in step with `git clone`.
- Own plugin rather than the skill over `desktop_project`: the tool must exist under
  `agent.coding_context: focus` (the `project` toolset is not in `HERMES_TUI_TOOLSETS`).
- One repository per session. Multi-repo sessions (common parent as cwd) were considered
  and dropped: a parent above the repos makes every diff cover everything beneath it.
- No forcing: a session that never calls `/repo` stays in the projects root.

## Verification (needs the real Desktop)

1. `make install`, restart Desktop, new chat: `/repo <part of a name>`.
2. Status bar shows the repo's branch and Project; `pwd` in a terminal call prints the repo.
3. Ambiguous query lists matches; a second `/repo` with the exact name moves.
4. `moved: "pending"` really lands at the end of the turn (this is the one claim read from
   Hermes' source, not run).
