---
name: issues
description: "How tasks, features and epics are stored in docs/issues/. Use before creating, claiming, moving or closing one, and when finding the next piece of work."
metadata:
  hermes:
    tags: [rule]
---

# Issues

Work items are markdown files under `docs/issues/`, committed with the code. This skill is
the one home for their layout, fields and states; `triage`, `spec`, `tickets`, `wayfinder`,
`implement` and `ship` write and move them by these rules.

**`docs/issues/` is this skill's in full.** `docs` governs the rest of `docs/` and its
front matter; a work item carries plain `Status:`, `Type:` and `Blocked by:` lines instead,
because work is found by `grep` and a second state in YAML would be a second truth.
Individual tickets are not listed in `docs/INDEX.md` either — there are dozens; the index
links the tree, and `docs/state/status.md` indexes what is open.

## Layout

Three shapes, one tree:

```
docs/issues/
  <slug>.md                  a task: one step to take
  <feature-slug>/            a feature (ship, spec, tickets)
    spec.md
    NN-<slug>.md             tickets, numbered in dependency order
    report.md                the change summary (see `docs` for the durable record)
  <effort-slug>/             an epic: a roadmap of decisions (wayfinder)
    epic.md
    NN-<slug>.md             decision tickets
  out-of-scope/              rejected requests, one file per concept (see `triage`)
```

A file keeps its path for life: finishing an issue changes its `Status:` line
and never deletes or moves the file.

## Fields

Each file starts with a title, then plain lines:

```markdown
# <NN>: <Title>

Status: ready-for-agent
Type: enhancement
Blocked by: none
```

- **`Status:`** exactly one line, one value from the table below.
- **`Type:`** what the issue is: `bug` or `enhancement`. Standalone issues and
  feature tickets carry it.
- **`Kind:`** how an epic's decision ticket is resolved: `research`, `prototype`,
  `grill` or `task`. Epic tickets carry `Kind:` and no `Type:`.
- **`Blocked by:`** ticket numbers within the same folder (`01, 03`) or `none`.
  A ticket is on the **frontier** when it is `ready-for-agent` and every ticket
  it lists is `done`.

## Status

| Status | Meaning | Set by |
|---|---|---|
| `needs-triage` | a maintainer must evaluate it | `triage` (or anyone filing an issue) |
| `needs-info` | waiting on the reporter | `triage` |
| `ready-for-agent` | fully specified, an agent can take it | `triage`, `tickets`, `wayfinder` |
| `ready-for-human` | needs a person to implement | `triage` |
| `in-progress` | claimed, work has started | whoever starts it |
| `implemented` | built and proven offline; one live check (a device, the phone, a running gateway) is still owed. Say which in the line | whoever built it |
| `done` | acceptance criteria met | whoever finishes it, after `verify` |
| `wontfix` | will not be actioned | `triage`, `wayfinder` |

- **Claiming** is setting `in-progress` and saving the file before any work, so
  parallel sessions skip it.
- A `done` ticket has every acceptance criterion ticked.
- Notes and discussion go at the bottom under `## Comments`, newest last. An epic
  ticket's resolution goes under `## Answer`.

## Finding work

```sh
grep -rl '^Status: ready-for-agent' docs/issues     # what an agent can take
grep -rL '^Status:' docs/issues                     # never triaged
```

Take the lowest-numbered frontier ticket first.

## Tickets are contracts

A ticket is read later by someone with none of the conversation that produced
it. Write it to the standard in `triage/AGENT-BRIEF.md`: behaviour not
procedure, acceptance criteria that are each checkable, explicit scope
boundaries, and module or type names where a file path would go stale.

## Where tasks are listed

`docs/state/status.md` indexes the tickets in progress, next and blocked, one
line each linking its file. The ticket is the record and the index repeats
nothing from it (see `docs`).
