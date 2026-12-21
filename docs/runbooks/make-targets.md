---
type: runbook
status: current
updated: 2026-12-21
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
| `make doctor` | all of the above plus the host checks and leftovers from older installs: `check-host`, `test`, `check`, `scripts/leftovers.py` |
| `make status` | are the units up, and is the model served |

## Targets that change the machine

| target | what it does |
|---|---|
| `make profiles` | rewrites EVERY profile — default, heavy, mail, calendar, buddy: links each `config.yaml`, `SOUL.md`, avatar and plugin namespace, strips remote keys from the local-only ones, rewrites `~/.local/bin/<name>` |
| `make reload-hermes` | `profiles`, then stops the gateway and brings it back so it rereads them. Refuses while a session is mid-turn; `FORCE=1` interrupts them |
| `make enable-gateway` | installs the gateway as a systemd service, writes the drop-in that gives it this repo's PATH, and reports `gateway service-status`. `FORCE=1` reinstalls over an existing unit |

`reload-hermes` stops the gateway **before** it tries to start it, so a failure
in the second half leaves the agent with no gateway at all. That is how the
`EnvironmentFile` trap bit ([../makefile-notes.md](../makefile-notes.md#gateway-env)).

## Pinning updates

- **Hermes** — pinned to a commit (see `hermes.rev` in the repo). Update by
  moving the pin, then `make install` and `make check`.
- **Graft** — `GRAFT_VERSION` in the Makefile, one pin for both the host CLI
  and the sandbox image; bump it and `make install` (the stamp
  `$(GRAFT_DIR)/.trismegistos-<version>` is what makes that idempotent). The
  Hermes-side plugin that exposes `graft_wire` is separate and lives in
  `plugins/trismegistos/graft/`.
- **llama.cpp / model image** — the router unit and `llama/presets.ini`
  move together; a new image changes startup env, so `make install` after.
- **Defuddle** — `DEFUDDLE_VERSION` in the Makefile, stamped the same way
  (`$(DEFUDDLE_DIR)/.trismegistos-<version>`). The stamp is what makes the bump
  happen at all: the target used to be the binary's own path, which carries no
  version, so a moved pin was a no-op and `check` — which only asks whether the
  binary runs — never said so.
- **Laya** — `LAYA_VERSION` in the Makefile; the venv stamps it
  (`$(EFFORT_VENV)/.laya-<version>`), so a version bump reinstalls laya. Check a
  bump in a throwaway venv first: the effort shim calls `Router.predict` per
  turn, and a renamed argument there takes the effort dial down with it.
- **MTP** — speculative decoding is a router flag; on this 24 GB box it is
  expected to OOM (see [../state/known-limits.md](../state/known-limits.md)).
