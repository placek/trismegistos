---
type: runbook
status: current
updated: 2026-12-15
---

# Troubleshooting

Symptoms seen on this box and their fixes.

| symptom | cause | fix |
|---|---|---|
| Agent has no model, shim reports healthy | profile `base_url` names 8088 (llama) directly, or the shim unit is down | every `base_url` must name 8090; `make check` catches the mismatch; restart the shim unit |
| `make test` fails in the sandbox | uv cannot spawn pytest in the container | run `uv run --no-project --quiet --with pytest --with pyyaml python -m pytest -q tests` instead; expect the 25 known environmental failures |
| Tests fail with PermissionError on scripts in `/tmp` | the container's `/tmp` is `noexec` | put venvs and harness scripts under the project tree, not `/tmp` |
| Edits to `profile/config.yaml` have no effect | Hermes detached the symlink (an atomic rewrite replaced it with a regular file) | `make check` fails on this; port the change by hand into the repo copy and `make install` to relink |
| A skill does not appear in `skills list` | skill discovery refuses to descend into symlinked directories; only the root may be a link | also check `name` matches the directory and frontmatter YAML parses (see AGENTS.md, "Discovery traps") |
| A plugin tool silently vanishes | tools register into the `coding` toolset; `agent.coding_context: focus` collapses to that toolset | register the tool in `coding`; re-run `make check-offline` |
| `/diff` in Telegram shows the wrong repo (or "not a git repository") | `/diff` runs against the gateway process's cwd (host), not the sandbox terminal's cwd | ask the agent for the diff — its terminal runs in the sandbox; or set `TERMINAL_CWD` on the host gateway process |
| Router and profile disagree on context/slots | hand-edit of `presets.ini` or `config.yaml` without the other | `scripts/stack.py` reports the mismatch via `make test`; fix both files to agree |
