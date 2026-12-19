---
type: state
status: current
updated: 2026-12-16
---

# Overview

trismegistos is a local coding agent that runs entirely on one machine: a local
27B model, no cloud API, and no one watching the screen. It is the stack the
agent runs on — model server, agent runtime, its configuration, and the
instruments that measure and limit how much of a task it attempts on its own.

## The components

- **llama.cpp router** — serves the 27B model (Qwen3.5-27B, Q4, ~8.4 GB) on port
  8088 (verified: `Makefile`, `PORT ?= 8088`).
- **Hermes** — the agent runtime, pinned to a specific commit, with the
  `trismegistos` profile (its `config.yaml`, `SOUL.md`, skills and plugins live
  in this checkout and are symlinked into the running agent's home).
- **Reasoning-effort shim** — a small local server on port 8090 (verified:
  `Makefile`, `EFFORT_PORT ?= 8090`) that sits between the agent and the model
  and sets each turn's reasoning effort. It is the only `base_url` the profile
  ever names (verified: `profile/config.yaml`).
- **Laya** — a 421M local model (`typed-decisions` checkpoint; verified:
  `effort/laya_judge.py`, `Makefile` `LAYA_VERSION`) that the shim asks once per
  turn how hard the turn is, so easy turns run cheap.
- **Two plugins** — `graft` (a code-graph over the repo the agent works in) and
  `escalate` (Claude Code as a worker on this machine: `escalate` for work the
  local model tried and failed, `claude_task` for work you asked to hand over).
- **A docker sandbox** — the terminal the agent's tools run in; see
  [../runbooks/sandbox.md](../runbooks/sandbox.md) and
  [../decisions/0005-the-sandbox-with-named-exceptions.md](../decisions/0005-the-sandbox-with-named-exceptions.md).

## The box

A Ryzen 5600G, 24 GB of RAM, no discrete GPU, and 744 GB of disk. The model
fits with room to spare; the Laya classifier runs on CPU.

## How it runs locally

Install from Nix: `make install` (requirements and the full procedure:
[../runbooks/install.md](../runbooks/install.md)). After install, the checkout
is live — `skills/`, `plugins/` and `profile/` are the running agent's own
files; see [../../AGENTS.md](../../AGENTS.md) for what editing each one does.
