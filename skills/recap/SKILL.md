---
name: recap
description: "Use when writing back where one reported task stands: a client, PM, or PO, plain text ready to paste."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Recap

A message back to the person who reported the task: a client, a PM, a PO. Ready to paste
into a mail or a chat, written the way the author would write to a colleague rather than the
way somebody files a report.

The reader is not technical and has not read the code. They get the **outcome**, not the road
to it. The author fills in details when somebody asks for them — the message is meant to
provoke questions, not pre-empt them.

Beside `report`, not instead of it. `report` starts from the session, asks who it is for and
what shape it takes, and saves a document. `recap` starts from the **text of the report that
came in**, has one shape, and hands back plain text to paste.

## Start from what was reported

Work from the original text: the pasted mail, the quote („Szymon pisał: …"), the bug
description. Two things come out of it — what the reporter expected, and the words they
described the symptom in. Their own numbers, dates and names go back into the message; that
is how they recognise it is about their case.

With no reported text, ask for it and stop. A recap written from the change history alone
describes the author's work rather than the reporter's problem.

## Scope: one thread

The message covers **only** the tasks the author asked about when starting this skill. Out
of it stay: the state of neighbouring reports, things discovered along the way, curiosities
that fell out of the data, and fixes made in passing.

A side fact goes in only when it explains a cause, a decision or the shape of the solution —
and then on the same footing as a main fact, without announcing that it is a side one.

Every fact takes one test: **does it change what the reporter will see or decide?** If not,
it stays with the author.

A fact that passed is kept **whole** and written **broadly**: the reporter is to know that
we were counting from the wrong date, without the name of the column we took it from. Every
fact, broadly put — that is the whole difficulty of this message.

## Shape: before, after, what is needed

The first sentence names what the recap is about and says where the matter stands.
Descriptively, and with the report's identifier or source when it has one („zadanie 2 z listy
Tandemu", „błąd `P-4471`", „to, co Mietek zgłaszał w Prospektorze").

Then two or three paragraphs.

**Before** — what was wrong and what the reporter got out of it. The **cause** belongs here,
not the symptom alone: not "the date was wrong" but "we were counting it from any old visit
to the workshop". When the report was a wish rather than a fault, this is where the
expectations go.

**After** — what had to be done and how it looks now. The mechanism of the fix described to
the end, edge cases included. This is the one place where detail is a virtue: it is how the
reporter works out whether their problem is really gone.

**What is needed**, when something is — what is missing from outside, what we are waiting
for, and what happens when we get it. As a request to a named person or company, not as a
list of gaps.

## Register

First person. Plural where it is the team's work („liczyliśmy", „zmieniliśmy",
„potrzebujemy"), singular where the author speaks for himself („wiem, że są harmonogramy
takich przeglądów"). Indicative mood — you are writing about what is.

The vocabulary of a conversation over coffee: „system brał", „auto pokazuje", „to zależy od
modelu i silnika". Table, function, migration and file names stay with the author.

**The reporter's language** — Polish if they wrote in Polish.

## Writing the message

Plain text, paragraphs separated by a blank line. A paragraph opens with a sentence, or with
a short lead-in ending in a colon („Co było nie tak:", „Czego potrzebujemy od Tandemu:")
after which the text runs on in the same line.

The dash is `-`. The quote mark is `"`. An aside goes after a `-` or in brackets.
Identifiers and codes take backticks, and that is the end of the formatting.

## How it sounds

A fragment of a finished message, for calibrating the register:
[`EXAMPLE.md`](EXAMPLE.md). Read it before writing the first recap of a
thread — it is a sample of the register, not a template.

## Before you hand the text over

A recap's first sentence is a **completion claim**, and `verify` binds it: "done" and "works"
reach a client only with evidence from this session. Without it, write the state you actually
have.

Then read the text and confirm that:

- the first sentence says what the message is about, and whether the thing is done;
- the before names the cause, not the symptom alone;
- every fact passed the "see or decide" test;
- file names, function names and migration numbers stayed with the author;
- the whole formatting is paragraphs and backticks around identifiers.

Hand the text back in your answer, ready to copy. Save it to a file only when the author asks
for that.
