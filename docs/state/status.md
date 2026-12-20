---
type: state
status: current
updated: 2026-12-20
---

# Status

Where the work stands, indexed from [../issues/](../issues/). Full ticket
text lives in `docs/issues/`; this is the frontier.

## In progress

The four intake tickets carry `in-progress` while their live checks are owed (below); nothing else is being built.

## Implemented, verification pending

- [intake/03-the-write-surface.md](../issues/intake/03-the-write-surface.md) — a backlog
  entry can carry a term, a repeat rule, a description and steps. Proven by the suite; the
  three app-side criteria need the phone.
- [intake/07-the-edit-path.md](../issues/intake/07-the-edit-path.md) — `diurnus_edit` and
  `diurnus_drop`: an entry already in the backlog can be changed or removed, addressed by the
  reader's identifier plus the text it was read as. Reaches a session at the next restart.
- [intake/06-plan-against-the-calendar.md](../issues/intake/06-plan-against-the-calendar.md)
  — the `schedule` procedure (named around Hermes' built-in `/plan`): days proposed against the calendar, the inbox skipped, the accepted
  list handed back until ticket 07 can write it onto an existing item.
- [intake/05-intake-and-the-inbox.md](../issues/intake/05-intake-and-the-inbox.md) — the
  `intake` procedure and `journal`'s two gates. Everything is in a session after the restart;
  what is left is one real run in a local profile, on `corpus:20261218-1001`.

- [escalation/spec.md](../issues/escalation/spec.md) — the failure-driven `escalate` door
  was removed on 2026-12-20; the run machinery, gate and ledger it built are in use through
  `claude_card` / `claude_task` / `heavy_card`.
- [repo/spec.md](../issues/repo/spec.md) — `repo_select` and the `/repo` skill: built and
  tested offline; needs one run in a live Desktop.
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
  the `intake` / `schedule` skills. Seven tickets; the shape is decision
  [0007](../decisions/0007-the-corpus-the-inbox-and-the-write-surface.md).
  All seven tickets are built. What is left is live verification: one `intake` run, one
  `schedule` run, and the app-side half of the write surface on the phone.

- [retire-custom-providers.md](../issues/retire-custom-providers.md)

## Open

- [kanban/01-rejoin-the-ledger-to-cards.md](../issues/kanban/01-rejoin-the-ledger-to-cards.md)
- [assistant/spec.md](../issues/assistant/spec.md) — reminders and a morning brief: wanted,
  not yet specified (four open questions).

## Done

- [intake/01-the-corpus-and-its-pipeline.md](../issues/intake/01-the-corpus-and-its-pipeline.md)
  — the recorder's card becomes stamped transcripts in `~/.corpus`, picked up by a two-minute
  timer, announced out loud and starting no session. Two real meetings through it on
  2026-12-18.
- [intake/02-the-corpus-plugin-and-its-rules.md](../issues/intake/02-the-corpus-plugin-and-its-rules.md)
  — `corpus_search` / `corpus_show`, read-only by construction, bounded in parts, and the
  corpus rules in `private-data`. Loaded and in the coding toolset.
- [intake/04-the-diurnus-rule-skill.md](../issues/intake/04-the-diurnus-rule-skill.md) — the
  `diurnus` rule skill, and the language rule in `authoring`.

- [adopt-docs-layout.md](../issues/adopt-docs-layout.md) — the full docs
  layout, recorded in
  [../log/2026-12-15-adopt-docs-layout.md](../log/2026-12-15-adopt-docs-layout.md).
- [telegram-sethome-channel.md](../issues/telegram-sethome-channel.md) — the
  Telegram home channel is set (the DM), through the repo's own config rather
  than `/sethome`, which would have detached `config.yaml`.
- [skill-harness/](../issues/skill-harness/) — all eight tickets done.
- [escalation/01](../issues/escalation/01-non-blocking-escalation.md) and
  [02](../issues/escalation/02-prove-the-tui-gate.md) — `wontfix`, with the `escalate` tool.
- The graft wiring and the ledger rows under
  [escalation/](../issues/escalation/) and [ledger/](../issues/ledger/).
