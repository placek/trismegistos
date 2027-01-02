---
name: setup
description: "Use when changing tooling, deps, env, secrets, or targets, and before running a command by hand: how a project runs."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [rule]
---

# Setup

A fresh clone reaches a working state in three moves: `direnv allow`, copy the
secrets template, `make`. Four files carry that, each the single home of one
concern.

| File | Owns |
|---|---|
| `shell.nix` (or `default.nix`, `flake.nix`) | every tool the project needs |
| `.envrc` | entering the project: loads the Nix shell and the secrets |
| `.env` (gitignored), `.env.example` (committed) | secrets and machine-local values |
| `Makefile` | every way of using the project |

## Dependencies: the Nix file

- The Nix file lists each tool that the Makefile, the scripts, or the tests
  invoke, and nothing else. A tool joins the file in the commit that first uses
  it.
- Pick one form per project and keep it: `flake.nix` with its lock when exact
  pins matter, `shell.nix` otherwise. Pin what Nix cannot pin (a base image, a
  git revision, a model) in a plain file such as `hermes.rev`, read by the
  Makefile.
- Name each deliberate absence in a header comment: what the host provides
  system-wide (a GPU driver, Docker, systemd) and what lives in a throwaway
  venv instead, so a reader never adds it by reflex.
- Entering the shell changes the environment and leaves the machine as it was:
  no downloads, no installs, no writes outside `.direnv/`.
- Verify a Nix file by building it: `nix-shell --run 'command -v <tool>'` for each
  declared tool, plus the version the project's targets expect. A file that
  evaluates in one environment can name attributes that do not resolve in
  another; a tool documented in the README (a CLI the reader is told to run) is
  a tool the project needs even when no script invokes it — the host's copy of
  the binary is not the shell's.

## Entry: `.envrc`

- `.envrc` is the preferred way to use the project. It holds `use nix` (or
  `use flake`) and `dotenv_if_exists .env`, plus a two-line comment saying what
  to run once (`direnv allow`).
- Non-secret defaults go in the Nix file's `shellHook` or in `.envrc` with a
  `${VAR:-default}` so a caller can override them.
- `.direnv/` belongs in `.gitignore`.
- Commands run inside the shell: from `direnv`, or through
  `nix-shell --run '<command>'` when direnv is absent.

## Secrets: `.env`

- `.env` holds every secret and every machine-local value (keys, tokens,
  hostnames, paths to local data). `.env` is in `.gitignore` from the first
  commit.
- `.env.example` is committed: one line per variable, an empty value, and a
  comment saying what the variable is for and what degrades without it.
- Where the real file lives outside the repo (this stack keeps it in
  `$HERMES_HOME/.env`, copied once from `profile/env.example` and never
  overwritten), the `.gitignore` line still names it and says where it lives.
- Storage, rotation and exposure rules belong to the `security` skill.

## Generated artifacts and whitelists: `.gitignore`

Ignoring generated files as patterns while un-ignoring the hand-maintained ones by
name, and proving a negation landed rather than trusting an exit code:
[`GITIGNORE.md`](GITIGNORE.md).

## Usage: the Makefile

- Every action a human or an agent performs against the project is a make
  target: set up, run, test, check, lint, build, deploy, clean. A raw command
  that is worth repeating becomes a target; docs, tickets, CI and skills cite
  the target.
- `make` with no arguments runs `help`, which lists each target with a
  one-line description. Write the description beside the target so it cannot
  drift from it. The recipe that prints them is silent when it does not match the
  layout this Makefile already uses (inline after the target, or a `##` line above
  it), when its character class misses a character a target name carries (a
  hyphen), or where a target has no description line at all. So after adding
  targets — a merge that brings in the other side's included — re-run `make` and
  count: every target appears, with its own description.
- Pin that default explicitly with `.DEFAULT_GOAL := help` in the root Makefile.
  When the Makefile `include`s other files, make's default goal is the first
  target defined in the first included file (parse order), not `help` — so a
  bare `make` can silently run a clean or download target from an included
  file. The declaration pins the entry point regardless of include order.
- One aggregate target (`check`) runs every gate that must hold before work is
  called done: tests, lint, types, consistency rules. That target is the
  command the `verify` skill runs, and so the one `branching` relies on before
  and after a merge.
- A test target invoking `node --test <dir>`: in the sandbox's node a bare directory argument is not expanded (it is loaded as a module and fails) — call it with a glob instead (`node --test test/*.test.js`).
- Targets are idempotent: a second run is a no-op. Slow steps leave a stamp
  file keyed on their inputs (a version, a hash) so they rerun only when the
  input changes.
- Targets that write outside the repo name the destination in their
  description, and a matching `uninstall`/`clean` target undoes them.
- A project with no `check` target: say so, propose adding one under this skill, and ask before doing it. For the current run only, find the gate commands in the config, README and CI.
- Mark non-file targets `.PHONY`. Expose paths and versions as variables a
  caller can override on the command line.

## Keeping the four in step

- A new variable lands in `.env.example` in the same commit that reads it.
- A new tool lands in the Nix file in the same commit as the target that calls
  it.
- A new target lands with its `help` line and, when it is part of the gate,
  inside `check`.
- `AGENTS.md` states the two or three commands an agent must know (`make test`,
  `make check`) and points here for the rest; it holds no list of targets.
