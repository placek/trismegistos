---
type: log
status: done
updated: 2026-12-16
---

# 2026-12-16 — the hand-off that could not find claude

The first real `claude_task` reached the gate, was approved, and died at launch:
`failed_to_start … "command not found: claude (is the claude CLI installed?)"` in
`$HERMES_HOME/escalation/decisions.jsonl`. The agent then did what the message
told it to and started installing the CLI through `terminal()` — the container,
where it would have changed nothing.

## Why

The run is a subprocess of **Hermes**, and Hermes under systemd has the unit's
PATH: graft, the system bins, and the FHS list Hermes bakes in. On this box
`claude` lives in the user's nix profile (`~/.nix-profile/bin`), which is on no
service PATH at all. `make check` reported `claude: 2.1.223` the whole time
because it resolved the binary in **its own** process, started from a login
shell — the same wrong-process mistake as the `EnvironmentFile` one earlier the
same day.

## What changed

- `runner.resolve_bin` resolves the CLI before any run: an absolute `bin` is
  taken as given, a bare name is looked up on PATH and then in known locations
  (nix profile, `~/.local/bin`, `~/.claude/local`, bun/npm global, the system
  bins). The plugin no longer depends on how the process that loaded it was
  started.
- The failure message says what it means: the run is a host subprocess, the
  terminal's container is the wrong place to look, installing it there changes
  nothing, and here is the PATH that was searched. The old wording is what sent
  the agent into the container.
- `make enable-gateway` puts `claude`'s own directory on the gateway's PATH,
  discovered with `command -v` like `SYSTEM_BINS` is, so the fallback is a
  safety net rather than the mechanism.
- `check_gateway_environment` now asks for `claude` on the **gateway's** PATH,
  beside docker and graft, instead of trusting `check_claude`'s own process.

## Verified

In the gateway's exact environment, `resolve_bin` returns
`/home/placek/.nix-profile/bin/claude`; with PATH stripped to `/usr/bin:/bin` it
still does, through the fallback. `make check` exits 0 and reports
`claude on the gateway's PATH (/home/placek/.nix-profile/bin)`. `make test`:
302 passed, 1 skipped — five new tests, including the one that pins the message
away from "install it".

## Related

- [../findings/toolsets-reach-a-session.md](../findings/toolsets-reach-a-session.md) — the other half of why the first hand-off took this long to attempt.
- [../makefile-notes.md](../makefile-notes.md#gateway-env) — what the gateway drop-in carries, and why.
