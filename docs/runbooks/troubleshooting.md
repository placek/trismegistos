---
type: runbook
status: current
updated: 2026-12-17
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
| A hand-off dies at launch with "command not found: claude" | the run is a subprocess of Hermes, whose systemd PATH is not a login shell's; on this box the binary is in `~/.nix-profile/bin` | nothing to install, least of all in the terminal's container: `make enable-gateway` puts its directory on the gateway's PATH, and `runner.resolve_bin` finds it anyway. `make check` asserts it on the GATEWAY's PATH |
| The agent loops on `tool_search`, says it "must use `tool_call`", and never calls the tool | the tool is deferred behind the tool_search bridge, which Hermes activates for every plugin/MCP tool; the local model cannot drive the two-step protocol | `tools.tool_search.enabled: "off"` in the profile ([../findings/toolsets-reach-a-session.md](../findings/toolsets-reach-a-session.md)); `defer` cannot exempt a plugin tool |
| The agent says it has no `claude_task` / `escalate` / `graft_wire` | its session was never given the `coding` toolset: no `platform_toolsets` for that surface, and the `focus` posture needs an interactive surface AND a code-workspace cwd (telegram is neither) | declare the surface in `platform_toolsets` with `coding` in the list; `make check`'s `default profile session` section asks the session rather than the registry ([../findings/toolsets-reach-a-session.md](../findings/toolsets-reach-a-session.md)) |
| A plugin tool silently vanishes | tools register into the `coding` toolset; `agent.coding_context: focus` collapses to that toolset | register the tool in `coding`; re-run `make check-offline` |
| `/diff` in Telegram shows the wrong repo (or "not a git repository") | `/diff` runs against the gateway process's cwd (host), not the sandbox terminal's cwd | ask the agent for the diff — its terminal runs in the sandbox; or set `TERMINAL_CWD` on the host gateway process |
| `make reload-hermes` exits 7 and the agent has NO gateway | `hermes gateway ensure` refuses a unit whose `EnvironmentFiles` is non-empty (`service_identity_unverified`), and the target stops the gateway before it starts it | the drop-in must carry no `EnvironmentFile=`; the gateway reads `$HERMES_HOME/.env` itself ([../makefile-notes.md](../makefile-notes.md#gateway-env)). `make check` fails on the line's return |
| Cron jobs and gateway notifications reach nobody on Telegram | no home channel: a bare `deliver="telegram"` has no destination | `platforms.telegram.home_channel` in `profile/config.yaml` plus `TELEGRAM_HOME_CHANNEL` in `.env` ([../issues/telegram-sethome-channel.md](../issues/telegram-sethome-channel.md)). Do not use `/sethome`: it rewrites `config.yaml` and detaches the symlink |
| The robot never announces anything | the gateway is running the plugin code from before the change (a Python change needs a new session), the `buddy` platform is not connected, or `announce.yaml` and `stackchan.yaml` disagree on `token` | `curl -s -X POST localhost:8701/announce -H 'Content-Type: application/json' -d '{"text":"test"}'` — a 404 means the gateway predates `/announce` (restart it), a 401 means the tokens disagree, and `{"spoken": false, ...}` names the policy that refused |
| The robot announces nothing after a long task, but `announce_done` was called | the stretch did not cross the floor (600 s AND 25 tool calls), or something else was announced inside the 45 s cooldown | the tool's own answer carries `measured` and `floor`; tune `work.floor_s` / `work.floor_tools` in `announce.yaml` or `cooldown_s` in `stackchan.yaml` |
| A finished `claude_task` is never announced | the run was killed before it printed its `result` envelope, it was already collected, or its record is older than `runs.stale_s` | all three are deliberate ([../state/known-limits.md](../state/known-limits.md)); `claude_status` is the channel for a run with no envelope, and a claim file under `$HERMES_HOME/announce/` says what was already said |
| Router and profile disagree on context/slots | hand-edit of `presets.ini` or `config.yaml` without the other | `scripts/stack.py` reports the mismatch via `make test`; fix both files to agree |
