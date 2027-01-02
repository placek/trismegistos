---
name: recap
description: "Use when writing back where one reported task stands: a client, PM, or PO, plain text ready to paste."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Recap

A plain-text message back to the reporter: the client, PM or PO who reported the task. They
are not technical and have not read the code. `report` starts from the session and saves a
document; `recap` starts from the reported text.

Numbered steps; `method` holds the defaults.

- `tasks` (required): the tasks the author (the user) asked about when starting this skill, and nothing beside them.
- `save_path` (default: none): the file the author asked to save the message to.
- "Reported text": the reporter's original words: a pasted mail, a quote, a bug description.
- "Side fact": the state of a task outside `tasks`, a discovery along the way, a curiosity from the data, a fix made in passing.
- "Test": does this fact change what the reporter will see or decide?
- "Code name": the name of a table, column, function, migration or file.

### S1. Find the reported text
1. Find the reported text for `tasks` in the conversation.
2. If there is none, ask the author for it.
- MUST NOT write a message from the change history alone.
- Post: the reported text is in the conversation.

### S2. Read the reported text
1. Note what the reporter expected.
2. Note the words they used for the symptom.
3. Note their own numbers, dates and names.
4. If it has an identifier or names its source, note it.
5. Note its language.
- Post: you can quote the expectation and the symptom words, and name the language.

### S3. Select the facts
1. List the facts of `tasks`: the cause, the fix, the state now, what is missing from outside.
2. Put the Test to each fact.
3. If a fact fails the Test, drop it: it stays with the author.
4. If a side fact explains no cause, decision or shape of the fix, drop it.
- Post: each kept fact passed 3 and 4.

### S4. Write the message
1. If you have not read [`EXAMPLE.md`](EXAMPLE.md), read it: a sample of the register, not a template.
2. Write the message from the kept facts, in the language of S2.5.
- Goal: the reporter gets the outcome, not the road to it. The message provokes questions; the author answers them later.
- Content:
  - The first sentence names the matter, with the identifier or source if there is one, and says where it stands: „zadanie 2 z listy Tandemu", „błąd `P-4471`", „to, co Mietek zgłaszał w Prospektorze".
  - Then two paragraphs, Before and After, and a third if something is needed.
  - Before: what was wrong, what the reporter got out of it, and the cause: not "the date was wrong" but "we were counting it from any old visit to the workshop". For a wish, the expectation goes here.
  - After: what had to be done and how it looks now. Only here is detail a virtue: describe the mechanism to the end, edge cases included.
  - What is needed: what is missing from outside, what we wait for, what happens when we get it. A request to a named person or company, not a list of gaps.
  - Each kept fact is whole, but broad: that we counted from the wrong date, not which column it came from.
  - The numbers, dates and names of S2.3 are in it. A side fact is not announced as one.
- Register: as the author writes to a colleague, not as somebody files a report.
  - First person, indicative. Plural for the team's work („liczyliśmy", „potrzebujemy"), singular where the author speaks for himself („wiem, że są harmonogramy takich przeglądów").
  - Words the reporter would say when talking about this case: „system brał", „auto pokazuje", „to zależy od modelu i silnika".
- Format: plain text, a blank line between paragraphs.
  - A paragraph opens with a sentence, or with a lead-in of at most six words and a colon („Co było nie tak:"). The text runs on in the same line.
  - The dash is `-`, the quote mark is `"`. An aside goes after a `-` or in brackets.
  - The report's identifiers and codes take backticks. Nothing else is formatted.
- MUST NOT put a Code name in the message.
- Post: the message has a first sentence, a Before paragraph and an After paragraph.

### S5. Check the message
1. The first sentence is a completion claim: if it says "done" or "works" without evidence (`verify`), write the state you have evidence for.
2. Confirm that it says what the message is about and whether that is done.
3. Confirm that Before names the cause or says that it is not known yet, or for a wish the expectation.
4. Confirm that every fact passed the Test.
5. Confirm that the message holds no Code name.
6. If a confirmation fails, correct the message and repeat 1 to 5.
- Post: 2 to 5 are true, and the first sentence claims nothing without evidence.

### S6. Hand the message over
1. Put the message in your answer, ready to copy into a mail or a chat.
2. If the author asked for a file and named no path, ask for the path.
3. If `save_path` exists already, ask for a yes to replace it, or for another path.
4. If `save_path` is set, save the message to it.
- MUST NOT save to a file the author did not ask for.
- Post: the answer holds the message, and `test -f` finds `save_path` if it is set.
- Next: `save_path` existed and the author gave neither → STOP, file unchanged.

## STOP
Report what is missing, or which confirmation failed.

## DONE
Report: the message, and `save_path` if it is set.
