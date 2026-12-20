# The assistant role: reminders and a morning brief

Status: needs-triage

## Problem Statement

trismegistos has a second, supporting job: helping Paweł keep hold of his own tasks
(decided 2026-12-20; see the README). What exists is capture and dating: dictation into the
journal's backlog (`journal`), material into the inbox (`intake`), proposing days against the
calendar (`schedule`), and reading today and the backlog. What does not exist is anything
that speaks first about tasks.

`announce` speaks only about work finished, a decision waiting and a stopped Claude run. The
`cronjob` toolset is on and Telegram has a home channel set for cron output, but no scheduled
personal job is defined anywhere.

## Decided

- The role is **supporting**, never outranking the coding work.
- **Ticking a task off and putting one into today stay in the journal's app**, by design:
  Paweł approves tasks himself. Nothing here adds a tool for either.
- **Project tasks are tickets** in the repo's `docs/issues/`, written out in full; the journal
  carries at most a one-line pointer so a task is not forgotten.
- Reminders and a morning brief **are wanted**.

## Open questions (for the ticket's author, before it is ready)

1. Which surface: a Telegram message at a set time, the robot out loud, or both?
2. What goes in the brief: today's items, overdue backlog, the calendar, and which projects'
   open tickets? Mail stays "only when pointed at" (`intake`).
3. What counts as an overdue or due item given the journal has no future days and a term is
   optional?
4. Which profile runs it: a scheduled session of the default profile (it alone reads mail,
   calendar and journal), and what does it do when the local model slot is busy?

## Acceptance criteria

- [ ] A scheduled job exists, is named in a runbook, and survives a gateway restart.
- [ ] The brief arrives on the chosen surface at the chosen time, built only from tools the
      default profile already has.
- [ ] A day with nothing due produces one short line, not silence and not padding.
