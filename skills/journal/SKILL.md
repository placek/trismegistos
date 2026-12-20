---
name: journal
description: "Write what Paweł just dictated into the diurnus backlog, after reading the list back to him. Fires on „zapisz to”, „zanotuj”, „dopisz do zadań”."
metadata:
  hermes:
    tags: [procedure]
---

# Journal

Writing something into Paweł's journal — usually a few tasks, said in one sentence. The
journal is a separate repository in the `[x]it` format; `diurnus_note` appends to its
backlog, commits and pushes, so the entry is on his phone a minute later.

It starts when he asks („zapisz to", „dopisz do zadań", „zanotuj"), never on your own
initiative.

This skill exists because a write into somebody else's journal has one property no other
write in this repo has: **it cannot be reviewed.** There is no diff to read and no test to
run — there is what he said, and what you understood. Everything below is that one problem.

The shape of an item, the category table, what the app refuses: `diurnus`. Load it rather
than guessing.

## Two origins, two gates

| Origin | Gate |
|---|---|
| He dictated it | **Read the list back and wait for „tak".** This is the only place a mishearing is catchable |
| Extracted from material | `intake`'s job, not this one: the items go to the `Skrzynka` inbox unconfirmed and his review in the app is the gate |

A dictated list is short enough to repeat. That is the whole reason the gates differ, and
why a transcript does not come through here.

## What you are making

Entries in the **backlog**, one line each. An entry may carry a term, a repeat rule, a
description and steps — but only what he actually said. The app is where a thing gets its
place in the day's grid, because only the app can refuse a collision.

What you cannot do this way, and must not promise: tick a task off, or put anything into
today. Changing or removing an entry that is already there is `diurnus_edit` / `diurnus_drop`
and belongs to a different request — this skill is the dictated append, and a dictated
„zapisz" is not an instruction to rearrange anything else.

**A project's task is a ticket, not a journal line.** When a dictated item is real work on a
repository, it belongs in that repo's `docs/issues/` (the `issues` and `tickets` skills),
written out in full. The journal gets one general line that points at it ("projekt X: zadanie
o Y"), so it is not forgotten — never the ticket's contents.

## Composing the list

From what he said you make a list of short items — the way he would have written them
himself. Their shape is `diurnus`'s rule. What this step adds is the discipline of taking
nothing beyond what was said: a missing detail stays missing, because this is his list and
not your reading of it.

An item is at most 280 characters and one call carries at most 12. A longer list is a sign
this is no longer a note: split it, or ask.

## Confirm before you write

Show him the list exactly as it will go, and wait for „tak". After that the entry is a
commit in his repository.

With one obvious item, repeating it in the confirming sentence is list enough.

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

The tool pulls before writing, checks that the entry parses in the app's format, and rolls
the write back if it would leave the file unparseable: the app rejects a whole file over one
bad line, and that same file feeds the calendar import. Do not go around it with
`terminal()` — the journal is mounted in no container, and these tools (`diurnus_today`,
`diurnus_backlog`, `diurnus_note`, `diurnus_edit`, `diurnus_drop`) are the only way in.

## What you tell him

What the tool returned, not what you expected. The answer carries `spoken_confirmation` and
three separate states, because they mean three different things: written and pushed (it is
on his phone), written and not pushed (it is in the repository, not on the phone), not
committed (it is nowhere, and the next pull will break on it). `verify` binds here as
everywhere: "saved" without the tool's answer is a claim without evidence.

When `diurnus_note` is absent from the session — a profile that reads the journal read-only,
as the robot does — say so plainly and hand the list back in your answer, so he can write it
himself. A list composed and unwritten is still worth showing; a silent failure is not.
