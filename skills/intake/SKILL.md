---
name: intake
description: "Use for recorded, pasted, or sent material: candidate journal items in the Skrzynka inbox."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Intake

Material in, candidate items out. A recording of a meeting, a conversation pasted into the
chat, a document, a mail thread he points at — all the same job: find what **he** now has to
do, and put it where he will see it.

The gate is his review in the app, not a confirmation: items land in the **`Skrzynka`** group
of the backlog unconfirmed, because an hour of transcript cannot be read back line by line.
The inbox is visibly separate and a wrong item costs one gesture to delete.

The journal's model is `diurnus`'s; what may leave the corpus is `private-data`'s. Load
them; this skill is only the procedure between them.

## 1. Read the whole record

`corpus_search` finds it; `corpus_show` returns it **in parts**: the answer carries `part`
and `parts`, and the step is done when you have read the last one.

Pasted or dictated material needs no corpus call: it is already in front of you.

## 2. Pull only what is his to do

Not items: what somebody else promised, what was decided but needs nobody, what was merely
discussed. Take what **he** now owes.

**Whisper hears words, not speakers**: "zrobię to do piątku" does not say who said it. When
the words do not settle it, write the item so he can: „Ustalić, kto robi przegląd NIU — padło na spotkaniu, nie
wiadomo czyje". An invented owner is worse than an open question.

## 3. A date only when it was said

„W czwartek", „do piątego", „co miesiąc" are dates and belong in the item. **They resolve
against the recording, not against today** — the record's header carries `started`, and a
Tuesday meeting processed on Friday speaks of a different Thursday. The stamp on the line
(`[10:14:52]`) narrows it further when a conversation spans days.

Nothing said about a date means no date; „pilne" is not a deadline. `schedule` proposes
dates, after his yes.

## 4. Compose

One `diurnus_note` call carries the batch:

```
diurnus_note(items=[
  {"text": "Oddzwonić do przychodni w sprawie skierowania",
   "due": "2027-01-05",
   "desc": ["src: corpus:20261218-1001"]},
  {"text": "Ustalić, kto robi przegląd NIU",
   "desc": ["src: corpus:20261218-1001"]},
], category="skrzynka")
```

- **Every item carries `src: corpus:<id>`** as its description line. That identifier is the
  whole provenance, and it is all that travels: no quote, no fragment of the transcript, no
  third party's wording.
- **`category="skrzynka"`** puts the batch in the inbox. An item whose category the material
  genuinely named (`kpitech`, `zakupy`) carries its own instead — the inbox is for what you
  are unsure of, not a holding pen for everything.

## 5. Twelve per call, and say what you left

At most 12 items per call; a longer list is several calls. A record that yields far more is
usually one you summarised instead of read: say so, give the count, and let him decide.

## 6. Report

What was written (the tool's own answer, per `verify`), and what you deliberately left out:
the decisions that needed nobody, the items you could not attribute, the dates nobody set.
That list is how he finds out the transcript held more than the inbox shows.

## What this does not do

Mail is not scanned. `intake` opens a thread when he points at one, with `mail_show`, and
there is no tag, no sweep and no scheduled pass over the mailbox.

Nothing here reaches `heavy` or `claudius`, not even an identifier.
