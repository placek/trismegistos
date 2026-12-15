---
type: runbook
status: current
updated: 2026-12-15
---

# Make targets and pinning

The Makefile is the stack's control surface. The one-line explanations of
why each rule is shaped the way it are in
[../makefile-notes.md](../makefile-notes.md).

## Everyday targets

| target | what it does |
|---|---|
| `make install` | build router + shim units, install the shim venv (Laya pinned), symlink the live home into the repo, restart running units |
| `make test` | graft plugin tests + `scripts/stack.py` consistency rules on the repo |
| `make check` | `make test` plus the install-side checks (needs a live install) |
| `make check-offline` | plugins load in the pinned Hermes, tools visible, profile wired — no live gateway needed |

## Pinning updates

- **Hermes** — pinned to a commit (see `hermes.rev` in the repo). Update by
  moving the pin, then `make install` and `make check`.
- **Graft** — a plugin in-repo; update by editing `plugins/graft/` and
  re-running `make test`.
- **llama.cpp / model image** — the router unit and `llama/presets.ini`
  move together; a new image changes startup env, so `make install` after.
- **Laya** — `LAYA_VERSION` in the Makefile; the venv stamps it
  (`$(EFFORT_VENV)/.laya-<version>`), so a version bump rebuilds the venv.
- **MTP** — speculative decoding is a router flag; on this 24 GB box it is
  expected to OOM (see [../state/known-limits.md](../state/known-limits.md)).
