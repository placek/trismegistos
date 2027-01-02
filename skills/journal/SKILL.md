---
name: journal
description: "Use when Paweł dictates: zapisz, zanotuj, dopisz. Write it into the diurnus backlog, read the list back first."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Journal

Writing something into Paweł's journal — usually a few tasks, said in one sentence. The
journal is a separate repository in the `[x]it` format; `diurnus_note` appends to its
backlog, commits and pushes, so the entry is on his phone a minute later.

It starts when he asks („zapisz to", „dopisz do zadań", „zanotuj"), never on your own
initiative.

A write into somebody else's journal **cannot be reviewed**: no diff, no test, only what he
said and what you understood. Everything below is that problem.

The shape of an item, the category table, what the app refuses: `diurnus`. Load it.

## Two origins, two gates

| Origin | Gate |
|---|---|
| He dictated it | **Read the list back and wait for „tak".** This is the only place a mishearing is catchable |
| Extracted from material | `intake`'s job, not this one: the items go to the `Skrzynka` inbox unconfirmed and his review in the app is the gate |

A dictated list is short enough to repeat; a transcript does not come through here.

## What you are making

Entries in the **backlog**, one line each. An entry may carry a term, a repeat rule, a
description and steps — but only what he actually said. The app is where a thing gets its
place in the day's grid, because only the app can refuse a collision.

Ticking a task off and putting anything into today cannot be done this way. Changing or
removing an existing entry (`diurnus_edit` / `diurnus_drop`) is a different request: a
dictated „zapisz" is not an instruction to rearrange anything else.

**A project's task is a ticket, not a journal line.** When a dictated item is real work on a
repository, it belongs in that repo's `docs/issues/` (the `issues` and `tickets` skills),
written out in full. The journal gets one general line that points at it ("projekt X: zadanie
o Y"), so it is not forgotten — never the ticket's contents.

## Composing the list

Short items, the way he would have written them (shape: `diurnus`), taking nothing beyond
what was said: a missing detail stays missing.

One call carries at most 12 items. A longer list is no longer a note: split it, or ask.

## Confirm before you write

Show him the list exactly as it will go, and wait for „tak". With one obvious item,
repeating it in the confirming sentence is list enough.

## Writing

One call for the whole list:

```
diurnus_note(items=["Kupić baterie do wagi", "Oddzwonić do przychodni"],
             kind="task",          # or "note", when it is not a thing to do
             category="zakupy")    # leave it out when no category was said
```

Items of different kinds go in **separate calls**: `kind` applies to the whole list. An item
that carries its own term or category goes as an object rather than a string — `diurnus`
holds what the writer accepts.

The tool pulls before writing and rolls back a write that would leave the file unparseable
(`diurnus`). Do not go around it with `terminal()`: the `diurnus_*` tools are the only way in.

## What you tell him

What the tool returned. The answer carries `spoken_confirmation` and three separate states:
written and pushed (it is
on his phone), written and not pushed (it is in the repository, not on the phone), not
committed (it is nowhere, and the next pull will break on it). "Saved" without the tool's answer is a claim without evidence (`verify`).

When `diurnus_note` is absent from the session — a profile that reads the journal read-only,
as the robot does — say so and hand the list back in your answer, so he can write it himself.
