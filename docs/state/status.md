---
type: state
status: current
updated: 2026-12-18
---

# Status

Where the work stands, indexed from [../issues/](../issues/). Full ticket
text lives in `docs/issues/`; this is the frontier.

## In progress

Nothing in flight.

## Implemented, verification pending

- [intake/03-the-write-surface.md](../issues/intake/03-the-write-surface.md) — a backlog
  entry can carry a term, a repeat rule, a description and steps. Proven by the suite; the
  three app-side criteria need the phone.
- [intake/02-the-corpus-plugin-and-its-rules.md](../issues/intake/02-the-corpus-plugin-and-its-rules.md)
  — `corpus_search` / `corpus_show`, read-only by construction, and the corpus rules in
  `private-data`. Needs a Hermes restart to reach a session.
- [intake/04-the-diurnus-rule-skill.md](../issues/intake/04-the-diurnus-rule-skill.md) — the
  `diurnus` rule skill and the language rule in `authoring`. Needs the same restart to appear
  in `skills list`.
- [intake/05-intake-and-the-inbox.md](../issues/intake/05-intake-and-the-inbox.md) — the
  `intake` procedure and `journal`'s two gates. The inbox category exists and the writer
  accepts it; what is left is a Hermes restart and one real run in a local profile.

- [escalation/spec.md](../issues/escalation/spec.md) — the escalation
  instrument is built and live; the four verification steps still run on
  alpha.
- [handoff/spec.md](../issues/handoff/spec.md) — `claude_task` /
  `claude_status` / `claude_stop`: the user-asked hand-off, backgrounded.
  Built and tested; the live walk-through on alpha is pending.
- [graft/spec.md](../issues/graft/spec.md) — the graft plugin is implemented.
- [profiles/spec.md](../issues/profiles/spec.md) — two entrypoints, the three
  reading profiles retired into plugins they carry directly, `read_only` for the
  one tool that writes, and the kanban narrowed to `heavy` and the new `claudius`.
  **Supersedes the diurnus work below from the same day**: that profile is gone,
  its plugin is not.
- [diurnus/spec.md](../issues/diurnus/spec.md) — the journal has its own profile,
  read straight out of its repository; the snapshot path, its two systemd units
  and its note queue are gone, here and in `placek/buddy` (branch
  `retire/diurnus`, merged). The reader and the writer survive the supersession;
  the profile does not.
- [announce/spec.md](../issues/announce/spec.md) — the robot says three things
  without being asked: long work finished, a decision waiting, a Claude Code
  hand-off that stopped. Built and tested offline (including the socket contract);
  the five live steps on alpha need a gateway restart first.

## Ready for an agent

- [intake/](../issues/intake/) — material in, journal items out: a corpus for
  transcripts, an inbox group in the backlog, a write surface that can carry a date, and
  the `intake` / `plan` skills. Seven tickets; the shape is decision
  [0007](../decisions/0007-the-corpus-the-inbox-and-the-write-surface.md).
  **[05-intake-and-the-inbox.md](../issues/intake/05-intake-and-the-inbox.md),
  [06-plan-against-the-calendar.md](../issues/intake/06-plan-against-the-calendar.md) and
  [07-the-edit-path.md](../issues/intake/07-the-edit-path.md) are the frontier**: 01–04 are
  built, and what they still wait on is the operator's own verification rather than code.

- [escalation/01-non-blocking-escalation.md](../issues/escalation/01-non-blocking-escalation.md)
- [escalation/02-prove-the-tui-gate.md](../issues/escalation/02-prove-the-tui-gate.md)
- [retire-custom-providers.md](../issues/retire-custom-providers.md)

## Open

- [kanban/01-rejoin-the-ledger-to-cards.md](../issues/kanban/01-rejoin-the-ledger-to-cards.md)

## Done

- [intake/01-the-corpus-and-its-pipeline.md](../issues/intake/01-the-corpus-and-its-pipeline.md)
  — the recorder's card becomes stamped transcripts in `~/.corpus`, picked up by a two-minute
  timer, announced out loud and starting no session. Two real meetings through it on
  2026-12-18.

- [adopt-docs-layout.md](../issues/adopt-docs-layout.md) — the full docs
  layout, recorded in
  [../log/2026-12-15-adopt-docs-layout.md](../log/2026-12-15-adopt-docs-layout.md).
- [telegram-sethome-channel.md](../issues/telegram-sethome-channel.md) — the
  Telegram home channel is set (the DM), through the repo's own config rather
  than `/sethome`, which would have detached `config.yaml`.
- [skill-harness/](../issues/skill-harness/) — all ten tickets done.
- The escalation instrument, the graft wiring and the ledger rows under
  [escalation/](../issues/escalation/) and [ledger/](../issues/ledger/).
