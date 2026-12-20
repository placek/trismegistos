---
type: state
status: current
updated: 2026-12-20
---

# Overview

trismegistos is a local-first coding agent on one machine: a local 27B model driving Hermes,
plus a supporting role as the owner's assistant for his own tasks. Big work is handed to
Claude through cards, always behind the user's yes; that part (and image reading) runs on
Anthropic, because the operator holds those subscriptions today. The Desktop app is the
primary surface, Telegram the secondary one, the TUI an occasional third; a robot (`buddy`)
answers out loud, read-only.

## The components

- **llama.cpp router** — serves the local model (a Qwen3.8 27B, IQ3_S with an MTP head;
  verified: `llama/presets.ini`) on port 8088 (`Makefile`, `PORT ?= 8088`).
- **Hermes** — the agent runtime, pinned to a specific commit, with the `trismegistos`
  profile (its `config.yaml`, `SOUL.md`, skills and plugins live in this checkout and are
  symlinked into the running agent's home).
- **Reasoning-effort shim** — a small local server on port 8090 that sits between the agent
  and the model and sets each turn's reasoning effort. It is the only `base_url` the profile
  ever names.
- **Laya** — a 421M local model (`typed-decisions` checkpoint; `effort/laya_judge.py`) that
  the shim asks once per turn how hard the turn is, so easy turns run cheap.
- **Profiles** — `trismegistos` (the default: the local orchestrator), `claudius` (runs one
  Claude Code job per card), `heavy` (Claude on the metered API), `buddy` (the robot).
  See [../decisions/0006-a-profile-per-role-and-two-boards.md](../decisions/0006-a-profile-per-role-and-two-boards.md).
- **Local plugins** — `graft` (a code graph over the repo; `graft_wire`), `repo` (`repo_select`:
  which repository a session works in), `escalate` (the hand-off tools: `claude_card`,
  `heavy_card`, `claude_task`/`claude_status`/`claude_stop`, `kanban_await`, and the outcome
  ledger `record_outcome`), `gate` (approvals for the orchestrators), `announce` (the robot
  speaks unasked); plus the private readers and writers the named profiles carry (mail,
  calendar, the diurnus journal, the corpus, the robot's body).
- **A docker sandbox** — the terminal the agent's tools run in; see
  [../runbooks/sandbox.md](../runbooks/sandbox.md) and
  [../decisions/0005-the-sandbox-with-named-exceptions.md](../decisions/0005-the-sandbox-with-named-exceptions.md).

## The box

The host is `alpha`, built from parts (per the operator's invoice, 2026-12-20):

| part | what |
|---|---|
| CPU | AMD Ryzen 9 9950X3D (16 cores, 128 MB cache) |
| GPU | MSI GeForce RTX 5080 Suprim Liquid SOC, 16 GB GDDR7 |
| RAM | 192 GB DDR5-5200 (Corsair Vengeance, 4 x 48 GB) |
| Disk | Patriot VP4300 Lite 4 TB, M.2 NVMe, PCIe Gen4 |
| Board | ASRock B650M PRO RS |
| Network | Intel X550 (10 GbE) |
| Power | Gigabyte UD1300GM PG5, 1300 W, ATX 3.0 |

The model sits entirely on the GPU (a dense 27B at IQ3_S with a 128k q4_0 KV cache; the VRAM
arithmetic is in `llama/presets.ini`); Laya and the rest run on the CPU. Note that
`presets.ini` still says "123 GiB RAM", which does not match 192 GB installed; the comment
predates this and is left for the operator to confirm which figure the OS reports.

## How it runs locally

Install from Nix: `make install` (requirements and the full procedure:
[../runbooks/install.md](../runbooks/install.md)). After install, the checkout
is live — `skills/`, `plugins/` and `profile/` are the running agent's own
files; see [../../AGENTS.md](../../AGENTS.md) for what editing each one does.
