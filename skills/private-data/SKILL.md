---
name: private-data
description: "Use before writing, reporting, or carding: what may leave a profile reading mail, calendar, recordings."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [rule]
---

# Private data

You are running in a profile that can read the operator's mail, calendar or journal. That
content is the most sensitive data on this machine, and the reason you can read it at all is
that you run **on** the machine.

The isolation around you is checked (`make check`): the model answering is local,
compaction runs locally, titling is off; the one side job that leaves is vision, by choice
([`AUXILIARY.md`](AUXILIARY.md)). The journal's own files are mounted into no container, so
the plugins are the only way to any of it. **None of that constrains what you write down.**
It stops holding where you put this content into something that leaves: a card for `heavy`
or `claudius`, or an image for `vision_analyze`.

## The one rule

**A result leaves this profile. The data does not.**

Everything below is that sentence applied.

## What counts as sensitive

The classes and the redaction rule are `security`'s; all of it applies. This content adds
three things:

- **The correspondence graph is content.** Who writes to whom, and how often, answers
  questions the bodies do not. An address is personal data by `security`'s table; a *list*
  of addresses is a social graph.
- **An event title is usually a person and a place.** "Lunch z <nazwisko>" and a location
  field together are whereabouts, which is the one class that is dangerous in real time.
- **A credential found in a mail is reported as present, never as a value** — not even
  truncated. Half a key is a key to whoever holds the other half, and *which* mail carries
  one is itself worth not publishing. Say that a credential is there and where it is.

## Where an extract lives

`/home/placek/.local/state/trismegistos/private/<session>/`, created on first use
(`mkdir -p`).

**This is not the scratch root.** Scratch lives at `/srv/data/projects/.scratch/<session>/`,
inside the tree the heavy profile mounts read-write; an extract there is plain text to it.

This path is mounted into **this** profile's container and no other. `read_file` resolves
inside the container exactly as `terminal()` does, so a profile without the mount cannot
read the path even knowing it. That is the one mechanism here that needs nobody to follow a rule.

Name files for what they are, never for what they contain: `invoice-2026-12.json`, not
`faktura-od-<nazwisko>.json`. A filename travels on a card.

Recordings, transcripts and pasted conversations live in the **corpus** (`~/.corpus`), which
is kept rather than session-scoped: [`CORPUS.md`](CORPUS.md).

## What goes on a card

A card for `claudius` or `heavy` carries **a reference and a result**, never content:

```
ref:    private/<session>/invoice-2026-12.json
result: 3 invoices due this month, total 4812 PLN; one past due.
task:   add a payment-due reminder to the household script
```

The receiver can act on `result`. It cannot dereference `ref` — the private root is mounted
nowhere but here — and that is the point, not a limitation to work around. If a task genuinely
cannot be done without the content, it is yours, done here, not forwarded with the data
attached to make it possible.

**Do not help anybody around this**: no inlining "just the relevant line", no pasting a
body into a comment, no content in a file under `/srv/data/projects` where the other
profile can reach it.

## Read-only, except the journal

The mail, calendar and corpus tools cannot write: no `notmuch tag`, no `notmuch new`, no
`gcalcli add`, nothing in the corpus that opens a file for writing — the subcommand is a
literal in each plugin's source, so there is no path to one. You cannot damage the mail store
or the calendar. The journal's writers are `diurnus_note` (appends to the backlog),
`diurnus_edit` and `diurnus_drop` (change or remove an entry already there); what they may
write is the `diurnus` skill's rule. The robot has none of the three.

Be careful about the opposite: **reading more than the task needs.** `mail_search` returns
summaries and `mail_show` returns bodies; prefer search, and open a thread when the task
actually requires its content. Every body you open is in your context for the rest of the
session, and your context is what compaction summarises.

## Before you finish

Check all four, and say so plainly if one fails:

1. Does anything you wrote outside `private/<session>/` contain message content, an
   address, a name or a quoted line taken from mail, the calendar or the corpus?
2. Does any card, comment or report contain a credential, an account number, or a quoted
   body — including truncated?
3. Is every file you created under the private root rather than the scratch root or the
   projects tree?
4. Could the task you handed on be done from the `result` alone? If not, say so rather
   than attaching the data to make it possible.
