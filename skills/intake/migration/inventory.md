# intake: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. `intake` has no reference file, so the inventory covers `SKILL.md` alone.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | Material in, candidate items out. | fact | definition | Definitions "Material", "Candidate" |
| I3 | 12-13 | A recording of a meeting, a conversation pasted into the chat, a document, a mail thread he points at — all the same job | fact | definition | Parameters `material`, Definitions "Record" |
| I4 | 13-14 | find what **he** now has to do, and put it where he will see it. | action | strict step | S2.1, S4.4 |
| I5 | 16 | The gate is his review in the app, not a confirmation | constraint | strict step | S4 Constraints (cites `diurnus`) |
| I6 | 16-17 | items land in the **`Skrzynka`** group of the backlog unconfirmed | action | strict step | S4.4, S4 Constraints |
| I7 | 17 | because an hour of transcript cannot be read back line by line. | fact | delete | reason for I5; it stays in decision 0007 and in `diurnus` |
| I8 | 18 | The inbox is visibly separate and a wrong item costs one gesture to delete. | fact | delete | reason for I5; it stays in decision 0007 §2 |
| I9 | 20 | The journal's model is `diurnus`'s | fact | definition | S1.1, Definitions "Candidate", "Said date" |
| I10 | 20 | what may leave the corpus is `private-data`'s. | fact | strict step | S1.2, S2 Constraints, S4 Constraints |
| I11 | 20-21 | Load them | action | strict step | S1.1, S1.2 |
| I12 | 21 | this skill is only the procedure between them. | noise | delete | the format shows it |
| I13 | 23 | Read the whole record | action | strict step | S1 title, S1 Post |
| I14 | 25 | `corpus_search` finds it | action | strict step | S1.5 |
| I15 | 25 | `corpus_show` returns it **in parts**: the answer carries `part` and `parts` | fact | strict step | S1.6, S1.7 |
| I16 | 26 | the step is done when you have read the last one. | condition | strict step | S1.7, S1 Post |
| I17 | 28 | Pasted or dictated material needs no corpus call: it is already in front of you. | condition | strict step | S1.3, Parameters `material` |
| I18 | 30 | Pull only what is his to do | action | strict step | S2 title, S2 Post |
| I19 | 32-33 | Not items: what somebody else promised, what was decided but needs nobody, what was merely discussed. | constraint | definition | Definitions "Left out", S2 Post |
| I20 | 33 | Take what **he** now owes. | judgment | strict step | S2.1, Definitions "Candidate" |
| I21 | 35 | **Whisper hears words, not speakers** | fact | strict step | S2 Constraints (cites `private-data`, whose `CORPUS.md` holds the sentence) |
| I22 | 35 | "zrobię to do piątku" does not say who said it. | fact | delete | example of I21; case C2 in `baseline.md` keeps it |
| I23 | 35-36 | When the words do not settle it, write the item so he can | condition | strict step | S2.3 |
| I24 | 36-37 | „Ustalić, kto robi przegląd NIU — padło na spotkaniu, nie wiadomo czyje". | fact | strict step | S2.3 example, S4.4 example |
| I25 | 37 | An invented owner is worse than an open question. | constraint | strict step | S2 Constraints |
| I26 | 39 | A date only when it was said | constraint | strict step | S3 Constraints, S3 Post |
| I27 | 41 | „W czwartek", „do piątego", „co miesiąc" are dates and belong in the item. | fact | definition | Definitions "Said date" (the three examples stay in `diurnus`), S3.3, S3.4 |
| I28 | 41-42 | **They resolve against the recording, not against today** | constraint | strict step | S3.1, S3 Constraints |
| I29 | 42 | the record's header carries `started` | fact | definition | Definitions "Reference date" |
| I30 | 42-43 | a Tuesday meeting processed on Friday speaks of a different Thursday. | fact | strict step | S3 Constraints |
| I31 | 43-44 | The stamp on the line (`[10:14:52]`) narrows it further when a conversation spans days. | condition | strict step | S3.2 |
| I32 | 46 | Nothing said about a date means no date | constraint | strict step | S3 Constraints, S3 Post |
| I33 | 46 | „pilne" is not a deadline. | constraint | definition | Definitions "Said date" |
| I34 | 46-47 | `schedule` proposes dates, after his yes. | constraint | strict step | S3 Constraints |
| I35 | 49, 51 | Compose. One `diurnus_note` call carries the batch | action | strict step | S4.4 |
| I36 | 53-61 | The example call: two items, one with `due`, both with `desc`, `category="skrzynka"`. | fact | strict step | S4.4 (same values, four lines shorter) |
| I37 | 63 | **Every item carries `src: corpus:<id>`** as its description line. | constraint | strict step | S4.2, Definitions "Source line" |
| I38 | 63-64 | That identifier is the whole provenance, and it is all that travels | constraint | strict step | S4.2 ("its only `desc` line") |
| I39 | 64-65 | no quote, no fragment of the transcript, no third party's wording. | constraint | strict step (enforcement candidate) | S4 Constraints (cites `private-data`) |
| I40 | 66 | **`category="skrzynka"`** puts the batch in the inbox. | action | strict step | S4.4 |
| I41 | 66-67 | An item whose category the material genuinely named (`kpitech`, `zakupy`) carries its own instead | condition | strict step | S4.3 |
| I42 | 67-68 | the inbox is for what you are unsure of, not a holding pen for everything. | fact | delete | reason for I41 |
| I43 | 70, 72 | Twelve per call. At most 12 items per call; a longer list is several calls. | constraint | strict step | S4.1, S4.4, S4 Constraints |
| I44 | 70, 72-73 | say what you left. A record that yields far more is usually one you summarised instead of read: say so, give the count, and let him decide. | condition | strict step | Definitions "Overflow", S2 Next, STOP 2, STOP 4 |
| I45 | 75, 77 | Report. What was written (the tool's own answer, per `verify`) | action | strict step | S4.5, S4 Post, DONE |
| I46 | 77-78 | and what you deliberately left out: the decisions that needed nobody, the items you could not attribute, the dates nobody set. | action | strict step | S2.2, S3.5, DONE |
| I47 | 79 | That list is how he finds out the transcript held more than the inbox shows. | fact | delete | reason for I46 |
| I48 | 81, 83 | What this does not do. Mail is not scanned. | constraint | strict step (enforcement candidate) | S1 Constraints |
| I49 | 83 | `intake` opens a thread when he points at one, with `mail_show` | condition | strict step | S1.4, Parameters `material` |
| I50 | 83-84 | there is no tag, no sweep and no scheduled pass over the mailbox. | constraint | strict step | S1 Constraints |
| I51 | 86 | Nothing here reaches `heavy` or `claudius`, not even an identifier. | constraint | strict step (enforcement candidate) | S1 Constraints ("In every step") |
| I52 | implicit | Stop when the search gives no record, or several. | action | strict step | S1 Next |
| I53 | implicit | Count the candidates before anything is written. | action | strict step | S2 Next |
| I54 | implicit | Report when the material holds nothing he owes. | action | strict step | S2 Next, DONE |
| I55 | implicit | Read the answer of one `diurnus_note` call before the next call. | action | strict step | S4.5, S4 Post, S4 Next |

No script (S6): no group of deterministic commands runs together. The tools are single
calls, and a said date needs the model to read Polish before it can be resolved.

No destructive action: `diurnus_note` appends, and `diurnus` names a removal as the only
destructive call. The write has no confirmation step on purpose (I5, decision 0007 §2).

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I39 (a quote in an item), I48 (mail he did not name), I51 (`heavy`, `claudius`). I43 is
enforced already: the writer refuses more than `NOTE_MAX_ITEMS` (12) items in one call.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I37, I17, I49 | conflict: every item carries `src: corpus:<id>`, but text in the chat and a mail thread have no corpus record | What does an item carry when its material has no record? | (a) no `src` line; (b) STOP: only records are processed; (c) a new line for the kind (`src: chat`, `src: mail:<thread>`) | (a), in Definitions "Source line" |
| M2 | I14 | no "otherwise" branch | What if `corpus_search` gives no record, or several that fit? | (a) STOP and wait for him; (b) take the most recent; (c) process each one | (a) |
| M3 | I15, I16 | R9: the reading loop has no maximum | What bounds the loop? | (a) `parts` calls; (b) a fixed number | (a) **repo**: `plugins/private/corpus/store.py` clamps `part` to `parts` |
| M4 | I17 | conflict: "dictated material" here, and a dictated entry belongs to `journal` | Which dictated text does `intake` take? | (a) text he dictates as material to extract from; a dictated list of entries stays with `journal`, and the two descriptions decide which skill loads; (b) none | (a) **repo**: `skills/README.md` ownership table, `skills/diurnus/SKILL.md` "Dictated or extracted". No step added |
| M5 | I3, I13, I28 | R4: "record", "recording", "transcript", "material", "conversation" | Which term names the input? | (a) "Material" for any input, "Record" for a corpus record; (b) "record" for all | (a) |
| M6 | I2, I6, I37 | R4: "item", "candidate item"; "inbox", "`Skrzynka` group" | Which terms? | (a) "Candidate" for the thing `intake` writes, "`Skrzynka` group" for the place; (b) "item" and "inbox" | (a) |
| M7 | I20 | R5: "what he now owes" has no test | What shows that a thing is his to do? | (a) the words of the material say that he does it; a thing with no owner in the words follows I23; (b) a list of trigger phrases | (a) |
| M8 | I23, I46 | conflict: line 36 writes the item nobody can be named for, line 78 lists "the items you could not attribute" as left out | Is such an item written? | (a) written with its owner open, and named in the report; (b) not written, named in the report only | (a) |
| M9 | I27 | R5: „co miesiąc" "belongs in the item", with no field named | Where does a repetition go? | (a) `repeat`; (b) `due` of the next occurrence | (a) **repo**: `skills/diurnus/SKILL.md` "What the writer may put in the backlog" |
| M10 | I28, I29 | no "otherwise" branch: text in the chat and mail have no `started` | Against which date does a said date resolve there? | (a) mail: the date of the message; text in the chat: the day he gave it; (b) no date is written, and the report says so; (c) STOP | (a). For text in the chat **repo**: decision 0007 §1 ("takes the ingest time"). For mail: proposal |
| M11 | I31 | R6: "narrows it further", "spans days" | How does the line stamp change the date? | (a) when the stamps pass midnight, later lines are one day after `started`; (b) the stamp is not used | (a) |
| M12 | I41 | R6: "genuinely named"; no "otherwise" branch | When does an item carry its own category, and what if the app refuses it? | (a) when the material names the category by slug or display name; a refused call is STOP; (b) as (a), but a refused call is sent again with `skrzynka`; (c) also when you can infer the category | (a) **repo** for the naming: `skills/diurnus/SKILL.md` ("a tag resolves by its slug or its display name", "A wrong category is worse than none") |
| M13 | I44 | R5, R6: "far more" has no threshold | From how many candidates is the yield reported and not written? | (a) more than 24 (two calls); (b) more than 36 (three calls); (c) more than 12 | (a), as Definitions "Overflow" |
| M14 | I44 | no "otherwise" branch: "let him decide" | What is written before he decides, and what follows his answer? | (a) nothing is written; when he names the candidates to write, continue at S3; (b) the first 12 are written and the rest reported | (a) **repo** for "nothing is written": `docs/issues/intake/05-intake-and-the-inbox.md` ("an unreasonable yield is reported rather than written"). The return to S3: proposal |
| M15 | I43 | R9: "several calls" has no maximum | What bounds the calls? | (a) one call for each batch of 12, so 2 at most below Overflow; (b) a fixed number | (a) |
| M16 | I45 | no "otherwise" branch | What if a `diurnus_note` call is refused, or its answer has no `written`? | (a) STOP with the answer, no second call; (b) one more call | (a) |
| M17 | I45 | R5: "what was written" | What does the report say when a write was not committed or not pushed? | (a) what the answer says for `written`, `committed` and `pushed`; (b) `written` only | (a) **repo**: `plugins/private/diurnus/schemas.py` (`diurnus_note`: "three different things to tell somebody") |
| M18 | I4 | no "otherwise" branch | What if the material holds nothing he owes? | (a) write nothing, and DONE reports that nothing was written; (b) STOP | (a) |
| M19 | I49 | R5: "points at" | When has he pointed at a thread? | (a) his request names the thread; (b) any thread the conversation mentions | (a) |

## S8. Checks done here

- R1 to R10 and the acceptance checklist: all true (see the report of this migration).
- Paths: S1 → S2 or STOP. S2 → S3, DONE or STOP. S3 → S4 or STOP. S4 → DONE or STOP.
  STOP 4 returns to S3 only on his instruction, and from there the path ends at DONE or STOP.
- Sub-step 3 of S8 (the fresh reader) and S9 are not done.

## Compact pass

- Sub-step numbers above are those of the long version; the step IDs are unchanged.
- Deleted terms: "Material", "Record" (now the parameter `material`), "Left out" (S2.2), "Reference date" (S3.1), "Source line" (S4.2), "Overflow" (written out as "more than 24 candidates" in S2 Next and STOP).
- M3, one `corpus_show` call for each part: S1.5 ("once"). M15, one `diurnus_note` call for each batch: S4.4.
- M16, no second call after a refusal: written in S4, because the default would allow 3 repeats.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- dictation has the read-back gate of `journal`
- an uncommitted write counted as a success
- the end of a long mail is cut off without a word
- a category the material names made the item skip the inbox (I41, M12). Owner's decision, 2027-01-02: every candidate goes to `Skrzynka`, and the named category is a `desc` line
- owner's decision, 2027-01-02: what he dictates goes through `journal`, not `intake`
