---
name: intake
description: "Use for recorded, pasted, or sent material: candidate journal items in the Skrzynka inbox."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Intake

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `material` (required): what Paweł gave you. One Record, text he pasted or dictated in the chat, or one mail thread he names.

## Definitions
- "Material": the content `material` names.
- "Record": one corpus record (a recording, a conversation or a document), named by its identifier (`20261218-1001`).
- "Candidate": one thing the Material says **he** now owes, written as one item in the shape `diurnus` gives.
- "Left out": what somebody else promised, what was decided but needs nobody, what was only discussed.
- "Said date": a date, weekday, deadline or repetition that the Material states in words (`diurnus`). „Pilne" is not one.
- "Reference date": the Record's `started`. For mail: the date of the message. For text in the chat: the day he gave it.
- "Source line": `src: corpus:<id>` with the Record's identifier. Material with no Record has none.
- "Overflow": more than 24 Candidates from one Material.

## Steps

### S1. Read the whole Material
- Pre: His request names `material`.
- Do:
  1. Load `diurnus`.
  2. Load `private-data`.
  3. If the Material is text in the chat, read it there without a tool call.
  4. If the Material is a mail thread, read it with `mail_show`.
  5. If the Material is a Record and he gave no identifier, find it with `corpus_search`.
  6. If the Material is a Record, read part 1 with `corpus_show`.
  7. Read each next part with `corpus_show`, until `part` equals `parts`.
- Constraints:
  - You MUST NOT read mail he did not name. `intake` has no tag, no sweep and no scheduled pass over the mailbox.
  - You MUST NOT call `corpus_show` more than `parts` times.
  - In every step, you MUST NOT send Material, a Candidate or an identifier to `heavy` or `claudius`.
- Post: You read all of one Material. For a Record, the last answer has `part` equal to `parts`.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S2 |
  | `corpus_search` gave no Record, or several that fit his request | STOP |
  | Anything else | STOP |

### S2. Pull the Candidates
- Pre: S1 Post is true.
- Do:
  1. List each thing the Material says he now owes as one Candidate.
  2. Note each decision that needs nobody, for the report.
  3. If the words do not say who owes a thing, write the Candidate so that he can settle it.
     Example: „Ustalić, kto robi przegląd NIU — padło na spotkaniu, nie wiadomo czyje".
- Constraints: You MUST NOT name an owner the Material does not name. A transcript has no speaker labels (`private-data`).
- Post: Each Candidate is his to do, or states that its owner is open. No Candidate is a thing Left out.
- Next:
  | Result | Go to |
  |---|---|
  | 1 to 24 Candidates | S3 |
  | No Candidate | DONE |
  | Overflow | STOP |
  | Anything else | STOP |

### S3. Date each Candidate
- Pre: S2 sent you here.
- Do:
  1. If the Material states a Said date for a Candidate, resolve it against the Reference date.
  2. If a Record's line stamps (`[10:14:52]`) pass midnight, add one day to the Reference date for later lines.
  3. Put each resolved date in the Candidate's `due`.
  4. Put each resolved repetition in the Candidate's `repeat` (`diurnus`).
  5. Note each Candidate with no Said date, for the report.
- Constraints:
  - You MUST NOT resolve a Record's Said date against today: a Tuesday Record read on Friday speaks of a different Thursday.
  - You MUST NOT write a date nobody said.
  - You MUST NOT propose a date: `schedule` does, after his yes.
- Post: Each `due` and `repeat` comes from a Said date. Every other Candidate has neither.
- Next: Post is true → S4. Anything else → STOP.

### S4. Write the Candidates
- Pre: S3 Post is true.
- Do:
  1. Split the Candidates into batches of at most 12.
  2. Give each Candidate its Source line as its only `desc` line.
  3. If the Material names a Candidate's category by slug or display name (`kpitech`, `zakupy`), set that Candidate's `category`.
  4. Call `diurnus_note` once for each batch:
     ```
     diurnus_note(items=[
       {"text": "Oddzwonić do przychodni w sprawie skierowania", "due": "2027-01-05",
        "desc": ["src: corpus:20261218-1001"]},
       {"text": "Ustalić, kto robi przegląd NIU", "desc": ["src: corpus:20261218-1001"]},
     ], category="skrzynka")
     ```
  5. Read the answer of each call before the next call.
- Constraints:
  - You MUST NOT ask him to confirm the Candidates. They go to the **`Skrzynka`** group unconfirmed: his review in the app is the gate (`diurnus`).
  - You MUST NOT put a quote, a fragment of the transcript or a third party's wording in a Candidate (`private-data`).
  - You MUST NOT call `diurnus_note` more times than there are batches.
- Post: The answer of each call lists its Candidates under `written`.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last tool call and its answer.
2. If the result was Overflow, report the number of Candidates and write none of them.
3. Do not try another approach.
4. Wait for him. If he then names the Candidates to write, continue at S3 with those.

## DONE
Report, from the tool's own answers (`verify`):
- what each `diurnus_note` answer says was written, committed and pushed, or that nothing was written;
- what the items do not show: the decisions that needed nobody, the Candidates with an open owner, the Candidates with no Said date.
