# recap: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. `EXAMPLE.md` holds a sample and no steps: it is not inventoried and is unchanged.
S4 of the new skill is the one loose step: goal, criteria and output format.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | A message back to the person who reported the task: a client, a PM, a PO. | fact | definition | Definitions "Reporter", "Message" |
| I3 | 12-13 | Ready to paste into a mail or a chat, | constraint | definition | Definitions "Message"; S6.1 |
| I4 | 13-14 | written the way the author would write to a colleague rather than the way somebody files a report. | judgment | reference | `WRITING.md` Register, first line |
| I5 | 16 | The reader is not technical and has not read the code. | fact | definition | Definitions "Reporter" |
| I6 | 16-17 | They get the **outcome**, not the road to it. | constraint | loose step | S4 Goal |
| I7 | 17-18 | The author fills in details when somebody asks for them — the message is meant to provoke questions, not pre-empt them. | fact | loose step | S4 Goal |
| I8 | 20 | Beside `report`, not instead of it: | fact | definition | Definitions "Message" |
| I9 | 20-21 | `report` starts from the session and saves a document; `recap` starts from the **text of the report that came in** and hands back plain text. | fact | definition | Definitions "Message" |
| I10 | 25-26 | Work from the original text: the pasted mail, the quote („Szymon pisał: …"), the bug description. | action | strict step | S1.1; Definitions "Reported text" |
| I11 | 26-27 | Two things come out of it — what the reporter expected, and the words they described the symptom in. | action | strict step | S2.1, S2.2 |
| I12 | 27-28 | Their own numbers, dates and names go back into the message; | constraint | strict step, loose step | S2.3; S4 Criteria |
| I13 | 28 | that is how they recognise it is about their case. | fact | delete | the reason for I12; the rule stands without it |
| I14 | 30 | With no reported text, ask for it and stop. | condition | strict step (enforcement candidate) | S1.2, S1 Next, STOP |
| I15 | 30-31 | A recap written from the change history alone describes the author's work rather than the reporter's problem. | fact | strict step | S1 Constraints |
| I16 | 35 | The message covers **only** the tasks the author asked about when starting this skill. | constraint | definition | Parameters `tasks`; Definitions "Thread" |
| I17 | 35-37 | Out of it stay: the state of neighbouring reports, things discovered along the way, curiosities that fell out of the data, and fixes made in passing. | constraint | definition, strict step | Definitions "Side fact"; S3.4 |
| I18 | 39-40 | A side fact goes in only when it explains a cause, a decision or the shape of the solution, | condition | strict step | S3.4, S3 Post |
| I19 | 40 | without announcing that it is a side one. | constraint | loose step | S4 Criteria |
| I20 | 42 | Every fact takes one test: **does it change what the reporter will see or decide?** | action | definition, strict step | Definitions "Test"; S3.2 |
| I21 | 42-43 | If not, it stays with the author. | condition | strict step | S3.3 |
| I22 | 45 | A fact that passed is kept **whole** and written **broadly**: | constraint | loose step | S4 Criteria |
| I23 | 45-46 | the reporter is to know that we were counting from the wrong date, without the name of the column we took it from. | fact | reference | `WRITING.md` examples; Definitions "Code name" (column) |
| I24 | 50 | The first sentence names what the recap is about and says where the matter stands. | constraint | loose step | S4 Criteria; S5.2 |
| I25 | 51 | Descriptively, and with the report's identifier or source when it has one | condition | strict step, loose step | S2.4; S4 Criteria |
| I26 | 51-52 | („zadanie 2 z listy Tandemu", „błąd `P-4471`", „to, co Mietek zgłaszał w Prospektorze"). | fact | reference | `WRITING.md` examples |
| I27 | 54 | Then two or three paragraphs. | constraint | loose step | S4 Criteria |
| I28 | 56 | **Before** — what was wrong and what the reporter got out of it. | constraint | loose step | S4 Criteria |
| I29 | 56-57 | The **cause** belongs here, not the symptom alone: | constraint | loose step | S4 Criteria; S5.3 |
| I30 | 57-58 | not "the date was wrong" but "we were counting it from any old visit to the workshop". | fact | reference | `WRITING.md` examples |
| I31 | 58-59 | When the report was a wish rather than a fault, this is where the expectations go. | condition | loose step | S4 Criteria |
| I32 | 61 | **After** — what had to be done and how it looks now. | constraint | loose step | S4 Criteria |
| I33 | 61-62 | The mechanism of the fix described to the end, edge cases included. | constraint | loose step | S4 Criteria |
| I34 | 62-63 | This is the one place where detail is a virtue: it is how the reporter works out whether their problem is really gone. | fact | loose step | S4 Criteria |
| I35 | 65-66 | **What is needed**, when something is — what is missing from outside, what we are waiting for, and what happens when we get it. | condition | loose step | S4 Criteria |
| I36 | 66-67 | As a request to a named person or company, not as a list of gaps. | constraint | loose step | S4 Criteria |
| I37 | 71 | First person. | constraint | reference | `WRITING.md` Register |
| I38 | 71-72 | Plural where it is the team's work („liczyliśmy", „zmieniliśmy", „potrzebujemy"), | condition | reference | `WRITING.md` Register |
| I39 | 72-73 | singular where the author speaks for himself („wiem, że są harmonogramy takich przeglądów"). | condition | reference | `WRITING.md` Register |
| I40 | 73 | Indicative mood — you are writing about what is. | constraint | reference | `WRITING.md` Register |
| I41 | 75-76 | The vocabulary of a conversation over coffee: „system brał", „auto pokazuje", „to zależy od modelu i silnika". | judgment | reference | `WRITING.md` Register |
| I42 | 76 | Table, function, migration and file names stay with the author. | constraint | definition, strict step (enforcement candidate) | Definitions "Code name"; S4 Constraints; S5.5 |
| I43 | 78 | **The reporter's language** — Polish if they wrote in Polish. | condition | strict step, loose step | S2.5; S4 Output format |
| I44 | 82 | Plain text, paragraphs separated by a blank line. | constraint | loose step, reference | S4 Output format; `WRITING.md` Format |
| I45 | 82-84 | A paragraph opens with a sentence, or with a short lead-in ending in a colon („Co było nie tak:", „Czego potrzebujemy od Tandemu:") after which the text runs on in the same line. | constraint | reference | `WRITING.md` Format |
| I46 | 86 | The dash is `-`. | constraint | reference | `WRITING.md` Format |
| I47 | 86 | The quote mark is `"`. | constraint | reference | `WRITING.md` Format |
| I48 | 86 | An aside goes after a `-` or in brackets. | constraint | reference | `WRITING.md` Format |
| I49 | 87 | Identifiers and codes take backticks, and that is the end of the formatting. | constraint | reference | `WRITING.md` Format |
| I50 | 91 | Read `EXAMPLE.md` before the first recap of a thread: (a markdown link in the source) | condition | strict step | S4.1 |
| I51 | 91-92 | a sample of the register, not a template. | fact | strict step | S4.1 |
| I52 | 96 | A recap's first sentence is a **completion claim**, and `verify` binds it: | fact | strict step | S5 Constraints |
| I53 | 96-97 | "done" and "works" reach a client only with evidence from this session. | constraint | strict step (enforcement candidate) | S5.1, S5 Post; Definitions "Evidence" |
| I54 | 97-98 | Without it, write the state you actually have. | condition | strict step | S5.1 |
| I55 | 100-101 | Then confirm that the first sentence says what the message is about and whether it is done, | action | strict step | S5.2 |
| I56 | 101 | the before names the cause, | action | strict step | S5.3 (M23) |
| I57 | 101 | every fact passed the "see or decide" test, | action | strict step | S5.4 |
| I58 | 101-102 | and no file, function or migration name got in. | action | strict step | S5.5 |
| I59 | 104 | Hand the text back in your answer, ready to copy. | action | strict step | S6.1, DONE |
| I60 | 104-105 | Save it to a file only when the author asks for that. | condition | definition, strict step | Parameters `save_path`; S6.2, S6 Constraints |
| I61 | 23, 33, 48, 69, 80, 89, 94 | The seven section headings (Start from what was reported; Scope: one thread; Shape: before, after, what is needed; Register; Writing the message; How it sounds; Before you hand the text over). | noise | delete | step titles replace them; "one thread" is Definitions "Thread"; "before, after, what is needed" is S4 Criteria |
| I62 | implicit | List the facts the session holds about the tasks, before the test is put to each. | action | strict step | S3.1 |
| I63 | implicit | Correct the message when a confirmation fails. | action | strict step | S5.6 |

No statement is a script: the skill runs no command. No script was written (S6).

Enforcement candidates (no hook exists; the constraint stays in its step until one does):
I14 (no Message without the Reported text), I42 (no Code name in the Message), I53 ("done"
and "works" only with Evidence; `verify` owns the rule).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I2, I24, I55, I59 | R4: "message", "recap" and "the text" name one thing | Which term? | (a) "Message"; (b) "recap" | (a); "recap" stays the name of the skill |
| M2 | I2, I5, I11 | R4: "the person who reported", "the reader", "the reporter", "a client" name one person; "the author" has no definition | Which terms? | (a) "Reporter" and "Author", both defined; (b) keep all | (a) |
| M3 | I16, I24, I50 | R4: "thread", "the matter" and "the tasks" name one thing | Which term? | (a) "Thread": the tasks the Author asked about; (b) "task" | (a) |
| M4 | I50 | R5: "the first recap of a thread" has no test | When is `EXAMPLE.md` read? | (a) when it was not yet read in this session; (b) before the first Message for these tasks; (c) on every run | (a) |
| M5 | I4 | R6: "the way the author would write to a colleague" is not testable | What shows that register? | (a) the Register rules I37 to I41 and `EXAMPLE.md`; (b) a separate check | (a) **repo**: source lines 71-76 and `skills/recap/EXAMPLE.md` |
| M6 | I41 | R6: "a conversation over coffee" is not testable | Which word passes? | (a) a word the Reporter would say when talking about this case; (b) only a word that is in the Reported text; (c) no check, the examples alone | (a) |
| M7 | I11 | the source does not say what the symptom words are for | Must they appear in the Message? | (a) no: they are noted and guide the word check of M6; only numbers, dates and names must appear (I12); (b) yes, quoted | (a) |
| M8 | I17, I18, I20 | conflict: side facts "stay out", and "every fact takes one test" | Does a Side fact that passes the Test go in? | (a) only if it also explains a cause, a decision or the shape of the fix; (b) the Test alone decides | (a): source line 39 says "only when" |
| M9 | I18, I33 | R4: "solution" and "fix" name one thing | Which term? | (a) "fix"; (b) "solution" | (a) |
| M10 | I22 | R5: "whole" and "broadly" have special meanings | What does each test? | (a) whole: no part of the fact is cut; broad: what was wrong, without the Code name behind it; (b) the example alone | (a); the example is in `WRITING.md` |
| M11 | I25 | no "otherwise": the report has no identifier and no source | What does the first sentence use? | (a) words alone ("Descriptively"); (b) ask the Author for an identifier | (a) |
| M12 | I27, I35 | R5: "two or three" has no rule | When is it three? | (a) three when something is needed from outside, two when not; (b) free choice | (a) **repo**: source line 65, "when something is" |
| M13 | I6, I7, I33, I34 | conflict: "the outcome, not the road" and "provoke questions", against "the mechanism described to the end" | Where is detail allowed? | (a) in After only; (b) nowhere; (c) everywhere | (a) **repo**: source line 62, "the one place" |
| M14 | I33, I42 | conflict: the mechanism "to the end", against no names from the code | How is the mechanism written? | (a) as what the system does now, in everyday words, with no Code name; (b) with the names | (a) **repo**: `skills/recap/EXAMPLE.md`, third paragraph |
| M15 | I23, I42, I58 | R4: three lists of names (line 76: table, function, migration, file; line 102: file, function, migration; line 46: column) | Which list? | (a) the union, as "Code name"; (b) the list of line 102 | (a) |
| M16 | I49, I42 | R4: "identifiers" take backticks, and names from the code stay out | What is an identifier here? | (a) the report's identifier or code, like `P-4471`; never a Code name; (b) any identifier | (a) **repo**: source line 52 |
| M17 | I45 | R5: "short" lead-in has no threshold | How long? | (a) at most six words (the longest example in the skill has five); (b) at most three; (c) no limit | (a) |
| M18 | I43 | no "otherwise": the Reporter did not write in Polish | Which language? | (a) the language of the Reported text; (b) English | (a) **repo**: source line 78, "The reporter's language" |
| M19 | I53 | R5: "evidence from this session" has no definition here | Who defines it? | (a) `verify`, cited and not copied; (b) a definition in this skill | (a) **repo**: `skills/README.md`, "A completion claim" is owned by `verify` |
| M20 | I55 to I58 | no "otherwise", and R9: a confirmation fails | What then? | (a) correct the Message and confirm again, at most 3 times, then STOP; (b) STOP at the first failure; (c) hand the Message over with a warning | (a); 3 is the pilot's number (`conflicts` M8) |
| M21 | I60 | no "otherwise": the Author asks for a file and names no path | Where is it saved? | (a) nowhere yet: hand the Message over in the answer and ask for the path; (b) a name the agent picks in the working directory; (c) the session's temporary root | (a) |
| M22 | I14 | "stop" has no state | What does the run do after it asks? | (a) STOP and wait; start again at S1 when the Author gives the text; (b) write from the history meanwhile | (a) **repo**: source lines 30-31 |
| M23 | I31, I56 | no "otherwise": a wish has no cause, and the check asks for one | What does the check confirm for a wish? | (a) that Before states the expectation; (b) the cause of the missing feature; (c) nothing | (a) **repo**: source lines 58-59 put the expectation in Before |

## S7. What moved out of `SKILL.md`

The cap (6144 bytes) does not hold the whole skill in the strict format. Register (I4, I37
to I41), format (I45 to I49) and the three examples (I23, I26, I30) moved to `WRITING.md`.
S4.2 reads that file on every run. `SKILL.md` keeps every step, definition and parameter,
and the two rules a check needs: no Code name (S4 Constraints, S5.5) and the language
(S2.5, S4 Output format).

## Compact pass

- `WRITING.md` is folded back into S4 (Register, Format, and the examples in Content) and deleted: every run read it.
- Deleted terms: "Author" and "Reporter" (the introduction and `tasks`), "Message" (the introduction), "Thread" (`tasks`), "Evidence" (S5.1, by `verify`). "Lead-in" is written out in S4 Format.
- S4.2 (read `WRITING.md`) is gone, and S4.3 is now S4.2. S4 Goal, Criteria and Output format are the lists Goal, Content, Register and Format.
- The limit of 3 corrections in S5.6 is now carried by the loop default of `method`.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- an unknown cause could never pass S5
- S6 overwrote an existing file
