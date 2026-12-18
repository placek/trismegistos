---
name: intake
description: "Turn recorded, pasted or sent material into candidate journal items in the Skrzynka inbox. Use for a transcript, a conversation or a document Paweł points at."
metadata:
  hermes:
    tags: [procedure]
---

# Intake

Material in, candidate items out. A recording of a meeting, a conversation pasted into the
chat, a document, a mail thread he points at — all the same job: find what **he** now has to
do, and put it where he will see it.

The gate is not a confirmation here, it is his review in the app. Items land in the
**`Skrzynka`** group of the backlog unconfirmed, because an hour of transcript cannot be
read back to him line by line and a gate nobody can pass is a gate nobody uses. What makes
that safe is the inbox being visibly separate and a wrong item costing one gesture to delete.

The journal's model — what an item is, how a category resolves, what the app refuses — is
`diurnus`'s. What may leave the corpus is `private-data`'s. Load them; this skill is only the
procedure between them.

## 1. Read the whole record

`corpus_search` finds it; `corpus_show` returns it **in parts**. A 28-minute meeting is 377
stamped lines and several parts — the answer carries `part` and `parts`, and the step is done
when you have read the last one. Stopping at part 1 means extracting a quarter of a
conversation and reporting it as the conversation.

Pasted or dictated material needs no corpus call: it is already in front of you.

## 2. Pull only what is his to do

A transcript is full of things that are not items: what somebody else promised, what was
decided but needs nobody, what was merely discussed. Take the things **he** now owes.

**Whisper hears words, not speakers.** A Polish transcript has no speaker labels, so "zrobię
to do piątku" does not say who said it. When the words settle it, use them. When they do
not, write the item so he can: „Ustalić, kto robi przegląd NIU — padło na spotkaniu, nie
wiadomo czyje". An invented owner is worse than an open question.

## 3. A date only when it was said

„W czwartek", „do piątego", „co miesiąc" are dates and belong in the item. **They resolve
against the recording, not against today** — the record's header carries `started`, and a
Tuesday meeting processed on Friday speaks of a different Thursday. The stamp on the line
(`[10:14:52]`) narrows it further when a conversation spans days.

Nothing said about a date means no date. Do not propose one, do not round one to tomorrow,
and do not read „pilne" as a deadline: `schedule` proposes dates, after his yes.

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
- **His words.** The item is what was said, in the words it was said in.
- **`category="skrzynka"`** puts the batch in the inbox. An item whose category the material
  genuinely named (`kpitech`, `zakupy`) carries its own instead — the inbox is for what you
  are unsure of, not a holding pen for everything.

## 5. Twelve per call, and say what you left

The writer takes at most 12 items per call; a longer list is several calls. A record that
yields far more than that is usually a record you summarised instead of read: say so, give
the count, and let him decide — an inbox flooded in one sitting is an inbox he stops opening.

## 6. Report

What was written (the tool's own answer, per `verify`), and what you deliberately left out:
the decisions that needed nobody, the items you could not attribute, the dates nobody set.
That list is how he finds out the transcript held more than the inbox shows.

## What this does not do

Mail is not scanned. `intake` opens a thread when he points at one, with `mail_show`, and
there is no tag, no sweep and no scheduled pass over the mailbox.

Nothing here reaches `heavy` or `claudius` — not a record, not an identifier. This material
is worked on in a local profile or it is not worked on.
