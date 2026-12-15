---
type: runbook
status: current
updated: 2026-12-15
---

# Install

Get the stack running on the box.

## Requirements

- **Nix** — the only supported way in. The Makefile provisions every
  dependency (llama.cpp, the shim venv, systemd units) through Nix; a
  hand-rolled venv will drift from the pinned versions.
- **The model** — Qwen3.5-27B Q4 (~8.4 GB) under `llama/`. The router serves
  it on 8088.
- **No GPU required** — everything runs on CPU. A GPU changes the
  `n_gpu_layers` story (see the operations runbook), but the default
  install has none.

## Install

```sh
make install
```

This builds the router and shim units, installs the shim venv with Laya,
and **symlinks the running agent's home straight into this repo** —
`skills/`, `plugins/`, `profile/config.yaml`, `profile/SOUL.md` become the
live files. What that means for editing: [../../AGENTS.md](../../AGENTS.md),
section "This checkout is live".

## Migrating from a `home.nix` install

If the stack previously lived in a NixOS `home.nix`:

1. `make install` from this repo (units and venv are repo-provisioned now).
2. Remove the old `home.nix` blocks for the router/shim so two unit sets
   do not fight.
3. Port any hand-edits in the old home's `config.yaml` into
   `profile/config.yaml` by hand (the symlink replacement detaches silently —
   see AGENTS.md), then `make install` again to relink.

## Verify

```sh
make check-offline   # plugins load in the pinned Hermes, tools visible, profile wired
make test             # graft plugin + stack-consistency rules
```
