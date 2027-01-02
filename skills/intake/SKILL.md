---
name: intake
description: "Use for recorded, pasted, or sent material: candidate journal items in the Skrzynka inbox."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Intake

Numbered steps; `method` holds the defaults.

- `material` (required): one corpus record (recording, conversation or document), text he pasted in the chat (what he dictates is `journal`'s), or one mail thread he names.
- "Candidate": one thing the material says **he** now owes, written as one item (`diurnus`).
- "Said date": a date, weekday, deadline or repetition that the material states in words. „Pilne" is not one.

### S1. Read the whole material
1. Load `diurnus` and `private-data`.
2. If it is text in the chat, read it there, without a tool call.
3. If it is a mail thread, find it with `mail_search`, for that thread only, and read it with `mail_show`.
4. Note each message with `truncated: true` for the report: its end cannot be read.
5. If it is a record and he gave no identifier, find it with `corpus_search`.
6. Read each part of a record once with `corpus_show`, until `part` equals `parts`.
- MUST NOT read mail he did not name: no tag, no sweep, no scheduled pass over the mailbox.
- In every step, MUST NOT send material, a candidate or an identifier to `heavy` or `claudius`.
- Post: you read all that the tools return. For a record, the last answer has `part` equal to `parts`.
- Next: `corpus_search` gave no record, or several that fit his request → STOP.

### S2. Pull the candidates
1. List each thing he now owes as one candidate.
2. Leave out what somebody else promised, what needs nobody, and what was only discussed.
3. Note each decision that needs nobody, for the report.
4. If the words do not say who owes a thing, write the candidate so that he can settle it:
   „Ustalić, kto robi przegląd NIU — padło na spotkaniu, nie wiadomo czyje".
- MUST NOT name an owner the material does not name: a transcript has no speaker labels (`private-data`).
- Post: each candidate is his to do, or states that its owner is open.
- Next: no candidate → DONE.
- Next: more than 24 candidates → STOP.

### S3. Date each candidate
1. Take the base date: a record's `started`, a mail's date, or the day he gave the chat text.
2. If a record's line stamps (`[10:14:52]`) pass midnight, add one day to the base for later lines.
3. Resolve each said date against the base, never against today.
4. Put the result in the candidate's `due`, and a repetition in its `repeat` (`diurnus`).
5. Note each candidate with no said date, for the report.
- MUST NOT write or propose a date nobody said: `schedule` proposes, after his yes.
- Post: each `due` and `repeat` comes from a said date. Every other candidate has neither.

### S4. Write the candidates
1. Split them into batches of at most 12.
2. Give a candidate from a record the `desc` line `src: corpus:<id>`.
3. If the material names a category by slug or display name (`kpitech`, `zakupy`), add the `desc` line `kategoria: <name>`. He files it there when he reviews it.
4. Call `diurnus_note` once for each batch, and read each answer before the next call:
   ```
   diurnus_note(items=[
     {"text": "Oddzwonić do przychodni w sprawie skierowania", "due": "2027-01-05",
      "desc": ["src: corpus:20261218-1001"]},
     {"text": "Ustalić, kto robi przegląd NIU",
      "desc": ["src: corpus:20261218-1001", "kategoria: kpitech"]},
   ], category="skrzynka")
   ```
- MUST write every candidate with `category="skrzynka"`. MUST NOT give a candidate its own `category`: it would skip his review.
- MUST NOT put anything else in `desc`.
- MUST NOT ask him to confirm: his review of the `Skrzynka` group in the app is the gate (`diurnus`).
- MUST NOT put a quote, a transcript fragment or a third party's wording in a candidate (`private-data`).
- MUST NOT repeat a call that was refused.
- Post: the answer of each call lists its candidates under `written` and has `committed: true`.

## STOP
With more than 24 candidates, report their number and write none of them. If he then names the ones to write, continue at S3 with those.

## DONE
Report, from the tool's own answers (`verify`):
- what each `diurnus_note` answer says was written, committed and pushed, or that nothing was written;
- what the items do not show: the decisions that needed nobody, the candidates with an open owner, those with no said date, the mails that were cut off.
