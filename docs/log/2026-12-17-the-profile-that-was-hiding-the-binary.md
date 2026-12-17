---
type: log
status: done
updated: 2026-12-17
---

# 2026-12-17 — the profile that was hiding the binary

The profile created this morning to execute Claude Code cards was called `claude`.
Four hours later `command -v claude` answered `/home/placek/.local/bin/claude`, and
that file is a Hermes launcher.

## What changed

- `profiles/claude/` → `profiles/claudius/`, and with it the Makefile tables
  (`PROFILE_IDS`, `LOCAL_ONLY_IDS`, `PROFILE_PLUGIN_*`, `PROFILE_BOARD_*`),
  `card.py`'s `ASSIGNEE`, `check.py`'s profile tables, `test_stack.py`,
  `skills/delegate`, `profile/SOUL.md` and the docs that name the receiver.
- `Makefile` — `CLAUDE_BIN` walks PATH itself and skips anything carrying the
  marker `bin/profile.in` writes; `CLAUDE_DIR` derives from it.
- `Makefile` — `make profiles` prunes plugin directories a profile does not
  declare and empties `plugins/.install-metadata.json` when it does.
- `scripts/check.py` — `check_claude` asserts the resolved binary reports
  "Claude Code"; `check_gateway_environment` asserts the first `claude` on the
  gateway's PATH is not one of our launchers (`_is_profile_wrapper`).
- `tests/test_stack.py` — a `PROFILE_IDS` entry may not be named after a binary
  it would shadow.
- Host: the `claude` wrapper and profile home deleted (1 session, 22 messages),
  `claudius` created, gateway restarted.

## What was learned

**A profile id is also an executable name.** `make profiles` writes one wrapper
per profile into `$BIN_DIR`, and `$BIN_DIR` precedes the nix profile on PATH —
for the shell, for `$(CLAUDE_DIR)` baked into the gateway's own drop-in, and for
`shutil.which("claude")`, which is how `runner.resolve_bin` finds the rung. The
profile whose single job is to start Claude Code would have started Hermes with
the profile whose single job is to start Claude Code. Nothing had run through it
in those four hours, so the damage is zero and the lesson is free.

**The check said `claude: 2.1.223` the whole time, and would have said the
wrapper's version just as happily.** `check_claude` asked whether something
answers `--version`, not whether that something is Claude Code. The same shape of
gap as 2026-12-16, when it reported 2.1.223 from a login shell while the gateway
could not find the binary at all: the check tested the easy half of the claim.
It now matches on "Claude Code" in the output and names the directory it found.

**Renaming fixes today's name; the guard fixes the class.** Hence three: the
binary discovered past our own launchers, the two live assertions, and a test
that refuses the next profile named `docker`, `graft` or `hermes`.

**A fresh profile home detaches in a way the switch does not stop.** The config
carried `allow_lazy_installs: false` and `_default_plugins_installed`, and the
gateway still enabled three bundled connectors into `plugins.enabled` at
13:25:25, between two MCP discovery passes — because `hermes profile create`
had installed them before the repo config was linked over its own. The switch
stops the fetching and the recording; it does not stop the gateway enabling what
is already on disk. The fix is to leave nothing on disk: `make profiles` prunes
what the profile does not declare. Verified by restarting the gateway twice with
the symlink intact afterwards.

## What is not covered

The prune trusts `PROFILE_PLUGIN_*` as the whole declaration, which it is today.
A profile that wanted a catalog plugin would have it removed on every `make
profiles` and would need a table of its own.

`_BIN_FALLBACKS` in `runner.resolve_bin` still lists `~/.local/bin`, so a
launcher there remains reachable if PATH carries no `claude` at all. It is
second to `shutil.which`, both are now checked, and the directory is right for
Claude Code's own native installer — but it is the one place a namesake could
still be picked up.
