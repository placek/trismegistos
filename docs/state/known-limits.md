---
type: state
status: current
updated: 2026-12-15
---

# Known limits

What is true about this box and this stack today. Carried over from the root
README at the docs migration (2026-12-15); runtime claims that cannot be
checked from the checkout are marked `TODO(verify)`.

## Memory

- The 27B model (Q4, ~8.4 GB) fits in 24 GB of RAM with room for the KV cache
  and Laya.
- MTP (speculative decoding) is off: TODO(verify) — a runtime state of the
  router, not checkable from this checkout.
- MTP on 24 GB: the extra draft-head weights plus a second KV cache do not
  fit comfortably; enabling MTP is expected to OOM this box. TODO(verify) —
  last measured 2026-12.

## Concurrency

- One active agent session at a time. The model is a single 8.4 GB resident
  load; a second concurrent session doubles KV-cache pressure and the box
  starts swapping.
- `delegate_task` children run one at a time by design (the slot is held
  while the parent waits), so delegation does not add model pressure.

## The sandbox

- The container's `/tmp` is `noexec`: venvs and scripts must live outside it
  (e.g. under the project tree). TODO(verify) per box — it is a property of
  the mount, not of the image.
- The sandbox cannot see host-only resources (systemd, the running agent's
  home). Anything host-side is reached through the Makefile targets, not
  from inside the container.

## The model

- The local model is a 27B with a 128k context: enough to plan, decide and
  make surgical edits; not enough to hold a large feature in one context.
  Work that does not fit is cut into tickets (see the architecture state
  file).
- Local models drift: re-read the task before declaring it done; reconcile
  the claim against the actual diff.

## Escalation

- Escalation is the only rung that leaves this machine's models: Claude Code
  on the user's subscription, behind a gate, proposed never taken. The
  outcome ledger is what calibrates the effort threshold; with mostly
  inline work the ledger stays thin and the threshold stays uncalibrated.
