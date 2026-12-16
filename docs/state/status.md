---
type: state
status: current
updated: 2026-12-16
---

# Status

Where the work stands, indexed from [../issues/](../issues/). Full ticket
text lives in `docs/issues/`; this is the frontier.

## In progress

- [adopt-docs-layout.md](../issues/adopt-docs-layout.md) — adopt the full
  docs layout (state/, log/, runbooks/, split README).

## Implemented, verification pending

- [escalation/spec.md](../issues/escalation/spec.md) — the escalation
  instrument is built and live; the four verification steps still run on
  alpha.
- [handoff/spec.md](../issues/handoff/spec.md) — `claude_task` /
  `claude_status` / `claude_stop`: the user-asked hand-off, backgrounded.
  Built and tested; the live walk-through on alpha is pending.
- [graft/spec.md](../issues/graft/spec.md) — the graft plugin is implemented.

## Ready for an agent

- [escalation/01-non-blocking-escalation.md](../issues/escalation/01-non-blocking-escalation.md)
- [escalation/02-prove-the-tui-gate.md](../issues/escalation/02-prove-the-tui-gate.md)
- [retire-custom-providers.md](../issues/retire-custom-providers.md)

## Open

- [kanban/01-rejoin-the-ledger-to-cards.md](../issues/kanban/01-rejoin-the-ledger-to-cards.md)

## Done

- [telegram-sethome-channel.md](../issues/telegram-sethome-channel.md) — the
  Telegram home channel is set (the DM), through the repo's own config rather
  than `/sethome`, which would have detached `config.yaml`.
- [skill-harness/](../issues/skill-harness/) — all ten tickets done.
- The escalation instrument, the graft wiring and the ledger rows under
  [escalation/](../issues/escalation/) and [ledger/](../issues/ledger/).
