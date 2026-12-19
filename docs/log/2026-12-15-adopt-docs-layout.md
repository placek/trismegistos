---
type: log
status: done
updated: 2026-12-15
---

# 2026-12-15 — adopt the full docs layout

Ticket: [../issues/adopt-docs-layout.md](../issues/adopt-docs-layout.md).

## What changed

- Created `state/` — `overview.md` (scope, stack, the box),
  `architecture.md` (work flow, shim, graft, layout), `status.md`
  (frontier indexed from `issues/`), `known-limits.md` (carried over from
  the README, runtime claims marked `TODO(verify)`).
- Created `runbooks/` — `install.md`, `effort-shim.md`, `sandbox.md`,
  `operations.md` (launch, change pipeline, graft, live-checkout edits),
  `make-targets.md`, `troubleshooting.md`.
- Created `log/` with this entry as the first.
- Split the root `README.md` down to a non-technical page: what the stack
  is, in plain words, no commands or file paths, linking
  [INDEX.md](../INDEX.md).
- Restructured `INDEX.md`: State, Decisions, Log, Findings, Runbooks and
  Issues sections; the old closing note ("adopting the full layout is
  itself a planned task") is gone — it is done.
- The `AGENTS.md` docs pointer block was **not** added: the write is
  approval-gated and the prompt timed out without a user response. It
  remains an open item on the ticket.

## Fixes found by the audit

- The old `INDEX.md` linked decision files that do not exist
  (`0001-pin-everything.md` et al.) and omitted `0006-a-profile-per-role-and-two-boards.md`.
  All decision links now match the real filenames; 0006 is indexed.
- `decisions/0004` carried `status: superseded by <file>` — an invalid
  status value. Now `status: superseded` with a `superseded_by` field.
- `findings/hermes-desktop-control-surfaces.md` used `status: current`,
  which is not a finding status. Now `confirmed` (it is measured).
- `makefile-notes.md` had no front matter and no index line. Now
  `type: finding`, `status: confirmed`, indexed.
- `INDEX.md` Issues section was missing lines for `graft/`, `escalation/`,
  `ledger/`, `retire-custom-providers.md` and `telegram-sethome-channel.md`.
  All top-level work items are indexed.

## Verification

- No broken relative links under `docs/` (checked programmatically).
- No sensitive data in `docs/` or the README (grep for keys, IPs,
  credentials).
- Spot-checked state claims against the code: ports 8088/8090
  (`Makefile` `PORT` / `EFFORT_PORT`), `base_url` 8090 in
  `profile/config.yaml`, Laya 421M / `typed-decisions` /
  `LAYA_VERSION` (`effort/laya_judge.py`, `Makefile`).
- Test suite: `uv run --no-project --quiet --with pytest --with pyyaml
  python -m pytest -q tests` — 147 passed, 25 environmental failures
  identical to the known sandbox baseline (`/tmp` noexec); no new failures.

## Related

- `3b80470` — merge of the previous docs work (docs skill language rule,
  Telegram sethome note).
- Decision [0005](../decisions/0005-the-sandbox-with-named-exceptions.md) —
  the sandbox layout the runbook documents.
