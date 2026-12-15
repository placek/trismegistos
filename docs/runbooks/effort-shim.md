---
type: runbook
status: current
updated: 2026-12-15
---

# Tuning the effort shim

The shim (8090) scores every turn with Laya and sets the reasoning effort
from the score. The knobs are environment variables on the shim unit
(`systemd/trismegistos-effort.service.in`):

| knob | meaning |
|---|---|
| `EFFORT=auto` | score every turn (the default) |
| `HARD_THRESHOLD` | `P(hard)` above this → xhigh (default 0.5, uncalibrated) |
| `BEYOND_THRESHOLD` | how far past a child the work is, for the escalation advice |
| `LAYA_CHECKPOINT` | the classifier checkpoint (default `typed-decisions`) |
| `LAYA_VERSION` | pinned in the Makefile; the venv stamps it |

## What is and is not tunable

- **Laya is static.** It does not learn from outcomes; the thresholds are
  the only thing that moves, and they are calibrated by hand from the
  journal.
- **`P(hard)` goes to the journal, not a file.** Read it with the journal
  tooling for the shim unit; there is no log file to tail.
- **The profile must name 8090, never 8088.** Every `base_url` in
  `profile/config.yaml` points at the shim (enforced by `scripts/stack.py`,
  run by `make test`).

## Changing a threshold

1. Edit `systemd/trismegistos-effort.service.in`.
2. `make install` (reinstalls the unit and restarts a running shim).
3. Confirm with `make check-offline`.

Calibrating from real data: collect journal `P(hard)` rows against the
outcome ledger, then move the threshold so easy turns stop paying xhigh.
