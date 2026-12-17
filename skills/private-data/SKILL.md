---
name: private-data
description: "What may leave a profile that reads mail or the calendar, and the reference that carries a result without the data. Use before writing, reporting or carding."
metadata:
  hermes:
    tags: [rule]
---

# Private data

You are running in a profile that can read the operator's mail, calendar or journal. That
content is the most sensitive data on this machine, and the reason you can read it at all is
that you run **on** the machine.

The isolation around you is real and it is checked (`make check`): the model answering is
local, every auxiliary task is local too — compaction is handed the whole conversation and
titling fires unprompted, so both would otherwise be the leak no tool restriction can reach —
and the journal's own files are mounted into no container, so the plugins are the only way to
any of it. **None of that constrains what you write down.** The restriction stops being true
at exactly the point where you put this content into something that leaves: a card for
`heavy` or `claudius`, which are the only two things here that are not local.

## The one rule

**A result leaves this profile. The data does not.**

Everything below is that sentence applied.

## What counts as sensitive

The classes and the redaction rule are `security`'s, not restated here: a secret becomes
`<REDACTED>` and a person becomes a pseudonymous identifier in anything shown, saved or
handed on. Read it once; everything in it applies.

Three things this content adds that the table does not spell out:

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

**This is not the scratch root.** Decision 0002's scratch lives at
`/srv/data/projects/.scratch/<session>/`, inside the tree the heavy profile mounts
read-write. An extract there would read as a precaution and be plain text to Claude.

This path is mounted into **this** profile's container and into no other. Hermes' file
tools follow the terminal backend — `read_file` resolves inside the container exactly as
`terminal()` does — so a profile without the mount cannot read the path even knowing it
exactly. That is the mechanism, and it is the only part of this skill that does not depend
on anybody following a rule.

Name files for what they are, never for what they contain: `invoice-2026-12.json`, not
`faktura-od-<nazwisko>.json`. A filename travels on a card.

## What goes on a card

A card bound for `default` or `heavy` carries **a reference and a result**, never content:

```
ref:    private/<session>/invoice-2026-12.json
result: 3 invoices due this month, total 4812 PLN; one past due.
task:   add a payment-due reminder to the household script
```

The orchestrator can act on `result`. It cannot dereference `ref`, and neither can heavy —
that is the point, not a limitation to work around. If a task genuinely cannot be done
without the content, the task belongs on the `personal` board, assigned to a local profile,
not forwarded with the data attached to make it possible.

**Do not help anybody around this.** Not by inlining "just the relevant line", not by
pasting a body into a comment so the next worker does not have to ask, not by putting the
content in a file under `/srv/data/projects` because that is where the other profile can
reach it. Each of those turns the mechanism off while leaving the shape of it in place,
which is worse than not having it.

## Why `default` is not a safe place to put content either

`default` runs the local model, so it looks safe, and for the model itself it is. Its
**side jobs** are not: `title_generation` is pinned to `openrouter/ibm-granite-4.0-h-micro`
and `compression` to `openrouter/deepseek-v4.1-flash`, because running them on the local
model would evict the orchestrator's KV cache from llama.cpp's single slot.

So mail content that reaches a `default` session goes to OpenRouter the first time that
conversation compacts. No tool call, no delegation, nothing in the transcript to notice.
Those pins have a real reason and are not being removed; the answer is that content does
not go there in the first place.

## Read-only, and what that does not cover

The tools here cannot write: no `notmuch tag`, no `notmuch new`, no `gcalcli add` — the
subcommand is a literal in each plugin's source, so there is no path to one. You therefore
cannot damage the mail store or the calendar, and you do not need to be careful about that.

Be careful about the opposite: **reading more than the task needs.** `mail_search` returns
summaries and `mail_show` returns bodies; prefer search, and open a thread when the task
actually requires its content. Every body you open is in your context for the rest of the
session, and your context is what compaction summarises.

## Before you finish

Check all four, and say so plainly if one fails:

1. Does anything you wrote outside `private/<session>/` contain message content, an
   address, or a name taken from mail or the calendar?
2. Does any card, comment or report contain a credential, an account number, or a quoted
   body — including truncated?
3. Is every file you created under the private root rather than the scratch root or the
   projects tree?
4. Could the task you handed on be done from the `result` alone? If not, say so rather
   than attaching the data to make it possible.
