---
name: recap
description: "Use when writing back where one reported task stands: a client, PM, or PO, plain text ready to paste."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Recap

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `tasks` (required): the tasks the Author asked about when starting this skill.
- `save_path` (optional, default: none): the file the Author asked to save the Message to.

## Definitions
- "Author": the user who asked for the recap.
- "Reporter": the person who reported the task: a client, a PM, a PO. Not technical. Has not read the code.
- "Reported text": the Reporter's original words: a pasted mail, a quote, a bug description.
- "Thread": `tasks`, and nothing beside them.
- "Message": the recap. Plain text back to the Reporter, ready to paste into a mail or a chat. Beside `report`, not instead of it: `report` starts from the session and saves a document; `recap` starts from the Reported text.
- "Side fact": the state of a task outside the Thread, a thing discovered along the way, a curiosity from the data, a fix made in passing.
- "Test": the question "does this fact change what the Reporter will see or decide?"
- "Code name": the name of a table, column, function, migration or file.
- "Evidence": evidence from this session, as `verify` defines it.

## Steps

### S1. Find the Reported text
- Pre: The Author asked for a recap of `tasks`.
- Do:
  1. Find the Reported text for `tasks` in the conversation.
  2. If there is none, ask the Author for it.
- Constraints: You MUST NOT write a Message from the change history alone.
- Post: The Reported text is in the conversation.
- Next: Post is true → S2. Anything else → STOP.

### S2. Read the Reported text
- Pre: S1 Post is true.
- Do:
  1. Note what the Reporter expected.
  2. Note the words the Reporter used for the symptom.
  3. Note the Reporter's own numbers, dates and names.
  4. If the Reported text has an identifier or names its source, note it.
  5. Note the language of the Reported text.
- Post: You can quote the expectation and the symptom words, and name the language.
- Next: Post is true → S3. Anything else → STOP.

### S3. Select the facts
- Pre: S2 Post is true.
- Do:
  1. List the facts of the Thread: the cause, the fix, the state now, what is missing from outside.
  2. Put the Test to each fact.
  3. If a fact fails the Test, drop it: it stays with the Author.
  4. If a Side fact explains no cause, decision or shape of the fix, drop it.
- Post: Each kept fact passed the Test, and each kept Side fact explains a cause, a decision or the shape of the fix.
- Next: Post is true → S4. Anything else → STOP.

### S4. Write the Message
- Pre: S3 Post is true.
- Do:
  1. If you have not read [`EXAMPLE.md`](EXAMPLE.md) in this session, read it: a sample of the register, not a template.
  2. Read [`WRITING.md`](WRITING.md): the register, the format, an example for each criterion.
  3. Write the Message from the kept facts.
- Goal: the Reporter gets the outcome, not the road to it. The Message provokes questions; the Author answers them with details later.
- Criteria:
  - The first sentence names what the Message is about, with the identifier or source from S2.4 if there is one, and says where the Thread stands.
  - Then come two or three paragraphs: Before, After, and What is needed if something is.
  - Before: what was wrong and what the Reporter got out of it. It names the cause, not the symptom alone. If the Reported text is a wish, not a fault, the expectation goes here.
  - After: what had to be done and how it looks now. The mechanism of the fix runs to the end, edge cases included. Only here is detail a virtue: it shows the Reporter that the problem is gone.
  - What is needed: what is missing from outside, what we wait for, what happens when we get it. A request to a named person or company, not a list of gaps.
  - Each kept fact is whole (no part of it is cut) and broad (what was wrong, without the Code name behind it).
  - The numbers, dates and names of S2.3 are in the Message.
  - A kept Side fact is not announced as one.
- Output format: plain text in the language of S2.5, in the format of `WRITING.md`.
- Constraints: You MUST NOT put a Code name in the Message.
- Post: The Message has a first sentence, a Before paragraph and an After paragraph.
- Next: Post is true → S5. Anything else → STOP.

### S5. Check the Message
- Pre: S4 Post is true.
- Do:
  1. If the first sentence says "done" or "works" without Evidence, write the state you have Evidence for.
  2. Confirm that the first sentence says what the Message is about and whether the Thread is done.
  3. Confirm that Before names the cause, or the expectation if the Reported text is a wish.
  4. Confirm that every fact passed the Test.
  5. Confirm that the Message holds no Code name.
  6. If a confirmation fails, correct the Message and do sub-steps 1 to 5 again.
- Constraints:
  - `verify` binds the first sentence: it is a completion claim.
  - You MUST NOT do sub-step 6 more than 3 times.
- Post: Confirmations 2 to 5 are true, and the first sentence claims nothing without Evidence.
- Next: Post is true → S6. Anything else → STOP.

### S6. Hand the Message over
- Pre: S5 Post is true.
- Do:
  1. Put the Message in your answer, ready to copy.
  2. If `save_path` is set, save the Message to it.
  3. If the Author asked for a file and named no path, ask for the path.
- Constraints: You MUST NOT save the Message to a file the Author did not ask for.
- Post: The answer holds the Message, and `test -f` finds `save_path` if it is set.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID and what is missing or which confirmation failed.
2. Do not try another approach.
3. Wait for the Author.

## DONE
Report: the Message, and `save_path` if it is set.
