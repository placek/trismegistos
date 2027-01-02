# report: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition (or parameter).

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | Like `handover`, but the reader is a **person**, not an agent | fact | definition | Definitions "Reader" |
| I3 | 12 | a product owner, a customer, a manager, a teammate who only follows this project from a distance. | fact | definition | Definitions "Reader" (the four examples became the one test: has a stake, does not read the code) |
| I4 | 12 | You are the one responsible for the work done in this session, reporting to someone with a stake in it but not in the code. | fact | loose step | S3 Goal, Definitions "Reader" |
| I5 | 14 | Work from what is already in the conversation and its artifacts (commits, diffs, `docs/issues/` files, specs, ADRs). | action | strict step | S2.1 |
| I6 | 14 | Do **not** interview the user about the subject: you were there. | constraint | strict step | S1 Constraints |
| I7 | 14 | Synthesise. | noise | delete | none: S2 and S3 are the synthesis, the word adds no action |
| I8 | 16 | 1. Pin the send | action | strict step | S1 |
| I9 | 18 | Ask at most one round, | constraint | strict step | S1.3, S1 Constraints |
| I10 | 18 | and only for what the user's request left open: | condition | strict step | S1.3 |
| I11 | 20 | **Who is it for?** Name a person or role. | action | parameter | Parameters `reader`, S1 Post |
| I12 | 20 | "Stakeholders" is too vague: a customer and a product owner care about different things. | constraint | strict step | S1 Post |
| I13 | 21 | **What shape?** One of the shapes below. | action | parameter | Parameters `shape`, Definitions "Shape" |
| I14 | 21 | If the user described the purpose instead, pick the shape and say which. | condition | strict step | S1.2, DONE |
| I15 | 22 | **Which part?** The whole session, or one aspect of it (one feature, one decision, one problem). | action | parameter | Parameters `part` |
| I16 | 24 | If the user passed arguments, treat them as the answers and skip the questions. | condition | strict step | S1.1, S1.3 |
| I17 | 26, 28 | 2. Write the headline first. One sentence the reader would keep if they read nothing else. | action | strict step | S2.2, Definitions "Headline" |
| I18 | 28 | Then the **so-what**: why it matters to *them* (what they can now do, what changed for them, what it costs or saves). | action | strict step | S2.4, Definitions "So-what" |
| I19 | 28 | If you cannot write the headline, reread the session. | condition | strict step | S2.3, S2 Constraints |
| I20 | 30, 32 | 3. Build the inverted pyramid. Headline, so-what, body, then risks and asks, then detail. | constraint | loose step | S3 Criteria (order) |
| I21 | 32 | Cut from the bottom: | action | strict step | S4.1 |
| I22 | 32 | if the reader stops halfway, the important part has already landed. | fact | loose step | S3 Criteria (order) |
| I23 | 34 | **Outcomes, not activities.** "Customers can now pay by invoice" beats "implemented the invoice module and its tests." | judgment | loose step | S3 Criteria, Definitions "Outcome" |
| I24 | 34 | What you did is supporting evidence, one line at most. | constraint | loose step | S3 Criteria |
| I25 | 35 | **Plain language.** Use the project's own words from `CONTEXT.md` (the vocabulary the reader already shares) | action | loose step | S3 Criteria |
| I26 | 35 | and nothing from the code: no file paths, function names, ticket numbers, branch names, tool names, | constraint | loose step | S3 Constraints, S3 Post, Definitions "Code word" |
| I27 | 35 | or acronyms without a gloss. | constraint | loose step | S3 Criteria |
| I28 | 35 | If a technical term is unavoidable, explain it once in a parenthesis. | condition | loose step | S3 Criteria |
| I29 | 36 | **Honest status.** State plainly what is done, what is partly done, and what is not started. | action | loose step | S3 Criteria |
| I30 | 36 | If something went wrong or slipped, it goes near the top, not sandwiched between wins. | condition | loose step | S3 Criteria |
| I31 | 36 | Yellow that never changes is red. | fact | reference | `SHAPES.md` "Rules for every template" (progress report only) |
| I32 | 37 | **One explicit ask, or none.** | constraint | loose step | S3 Criteria, Definitions "Ask" |
| I33 | 37 | If you need a decision, information, or a review, say exactly what and by when, with a recommendation. | condition | loose step | S3 Criteria, Definitions "Ask" |
| I34 | 37 | If nothing is needed, say "no action needed." | condition | loose step | S3 Criteria |
| I35 | 38 | **No hedging, no selling.** | constraint | loose step | S3 Criteria (hedge), S3 Constraints (praise) |
| I36 | 38 | Confident where the work is verified, plain about what is untested. | judgment | loose step | S3 Criteria, Definitions "Verified" |
| I37 | 40 | 4. Shapes | action | loose step | S3.1 |
| I38 | 42-67 | **Progress report** (where things stand): and its template | fact | reference | `SHAPES.md`; name and purpose in Definitions "Shape" |
| I39 | 69-90 | **Change summary** (what is different now and why): and its template | fact | reference | `SHAPES.md`; name and purpose in Definitions "Shape" |
| I40 | 92-107 | **How-to** (instructions a reader can follow without help): and its template | fact | reference | `SHAPES.md`; name and purpose in Definitions "Shape" |
| I41 | 109-124 | **Explainer** (documentation of how something works, for reference): and its template | fact | reference | `SHAPES.md`; name and purpose in Definitions "Shape" |
| I42 | 126 | 5. Cut, check, save | action | strict step | S4 (cut, check), S5 (save) |
| I43 | 128 | A first draft is usually a third too long. | fact | strict step | S4.2 |
| I44 | 128 | Remove every sentence that adds no information for *this* reader. | action | strict step | S4.1 |
| I45 | 129 | Reread as the recipient: | action | strict step | S4.3 |
| I46 | 129 | is the headline understandable without the session in your head? | condition | strict step | S4 Post |
| I47 | 129 | Is anything missing that they need? | condition | strict step | S4 Post |
| I48 | 129 | Is anything present that they do not? | condition | strict step | S4 Post |
| I49 | 130 | Redact secrets and personal data. | action | strict step (enforcement candidate) | S5.1, S5 Post |
| I50 | 131 | Save to `<shape>-<slug>.md` in the current directory | action | strict step | S5.2, S5.4, Parameters `shape` and `place`, Definitions "Slug" |
| I51 | 131 | unless the user named a place, | condition | parameter | Parameters `place`, S5.2 |
| I52 | 131 | and report the path. | action | strict step | DONE |
| I53 | 133-135 | Credits: the two source skills and their licences. | fact | unchanged | `## Credits` |
| I54 | implicit | Look whether a file is already at the save path before writing. | action | strict step | S5.3, S5 Constraints |
| I55 | implicit | Confirm that the file was written before reporting its path. | action | strict step | S5 Post |

The templates in `SHAPES.md` are the original lines 42-124, word for word. The only change
is the language tag `text` on each code fence.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I49 (a secret scan on the file that S5 writes), I54 (no write over an existing file without
the user's yes).

Scripts (S6): none. The skill runs no group of deterministic commands.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I9, I12 | no "otherwise" branch | What if `reader`, `shape` or `part` is still open after the one round, or `reader` is still a group? | (a) STOP and report what is open; (b) pick the most likely value from the session and state the assumption; (c) ask again | (a) |
| M2 | I12 | R6: "too vague" is not testable | What makes a reader specific enough? | (a) a named person or one role; a word for a group of several roles ("stakeholders") is not; (b) any answer | (a) |
| M3 | I14 | R5: no rule maps a purpose to a shape; "say which" has no place | How is the shape picked, and where is the pick stated? | (a) by the purpose in the parentheses after each shape name; a purpose that matches none leaves `shape` open and S1.3 asks; the pick is stated in DONE; (b) free judgment | (a) **repo**: original lines 42, 69, 92, 109 |
| M4 | I16, I10 | conflict: "skip the questions" against "only for what the request left open" | What if the arguments answer only some of the three? | (a) ask only for the open ones; (b) skip every question and pick | (a) |
| M5 | I19 | R9: a reread loop with no maximum | How many rereads, and what then? | (a) one, then STOP; (b) three, then STOP; (c) write the Report with no headline | (a) |
| M6 | I18 | R5: the so-what has no place in the templates | Where does the so-what go? | (a) the sentence directly after the Headline; (b) a new `**So what:**` line in each template | (a) |
| M7 | I17, I40, I41 | conflict: "write the headline first", but the how-to and explainer templates have no Headline line | Where is the Headline in those two shapes? | (a) it opens the first paragraph; (b) add a `**Headline:**` line to both templates; (c) those shapes have no headline | (a) |
| M8 | I25 | no "otherwise" branch | What if the project has no `CONTEXT.md`? | (a) use the words of the user; (b) STOP; (c) load `domain` and write one | (a) |
| M9 | I28 | R6: "unavoidable" is not testable | When may a technical term stay? | (a) when no plain word states the same thing; (b) author's judgment | (a) |
| M10 | I26 | conflict with `docs` and `ship`: "no file paths", but both say the report links to the `docs/log/` entry | Does that link break the rule? | (a) a link that the user or a calling skill asked for is allowed; (b) never a path, the caller adds the link | (a) **repo**: `skills/docs/SKILL.md:63`, `skills/ship/THE-RUN.md:44` |
| M11 | I30 | R6: "near the top" is not testable | Where does a failure or slip go? | (a) before the first finished outcome; (b) in the Headline itself | (a) |
| M12 | I31 | R5: "yellow", "red" and "never changes" are not defined | What do they mean? | (a) yellow is "At risk" and red is "Off track" in the progress template; unchanged means the previous progress report gave the same risk and nothing changed since; (b) delete as an aphorism | (a) **repo** for the two values: original line 47 |
| M13 | I32 | no "otherwise" branch | What if the session holds more than one thing to ask? | (a) still one Ask, the author picks it; (b) several asks, as the template's list allows | (a) |
| M14 | I33 | R5: "by when" has no source | Who sets the date? | (a) the author, as the person responsible for the work; (b) only a date found in the session | (a) **repo**: original line 12 |
| M15 | I35, I36 | R6: "hedging", "selling", "confident", "plain" are not testable | What is checked? | (a) no qualifier ("should", "probably") on an outcome that a command run in this session showed to work; every other outcome is called untested; no praise of the work; (b) author's judgment | (a) |
| M16 | I45-I48 | no "otherwise" branch; R9 | What if a reread check fails? | (a) correct and reread, at most 3 times, then STOP; (b) once, then STOP; (c) STOP at once | (a), 3 as in the `conflicts` pilot |
| M17 | I49 | R5: "secrets", "personal data" and "redact" are not defined here | Which rule applies? | (a) the classes and the Redact rule of `security`; (b) author's judgment | (a) **repo**: `skills/README.md` "One home per concern", `skills/security/SKILL.md` "Redact" |
| M18 | I50 | R5: `<shape>` and `<slug>` have no spelling | How is the file named? | (a) `progress-report`, `change-summary`, `how-to`, `explainer`; the slug is the subject in at most five lower-case words joined by hyphens; (b) free | (a) |
| M19 | I50, I54 | no "otherwise" branch; a destructive action | What if a file is already at the save path? | (a) ask the user to allow the replacement or name another path; (b) replace without asking; (c) add a number to the name | (a): the acceptance checklist needs a confirmation before a destructive action |
| M20 | I51 | R5: "the user named a place" | Does a calling skill count, and may the place be a file? | (a) yes to both; (b) only the user, only a directory | (a) **repo**: `skills/ship/THE-RUN.md:44` names `docs/issues/<slug>/report.md` |
| M21 | I2, I11, I32, I45 | R4: reader, recipient, person, "them"; ask, "needs from you"; session, conversation; draft | Which term for each concept? | (a) Reader, Ask, session, Draft (before saving), Report (the document); (b) keep the synonyms | (a) |
| M22 | I38-I41 | no "otherwise" branch | What if a template section has nothing to say? | (a) keep the section and write "None", or the template's own words for that case; (b) leave the section out | (a) **repo**: original lines 63 and 89 give such words for two sections |

## Compact pass

- `SHAPES.md` is folded back into the section Shapes of `SKILL.md` and deleted: every run read it. Its rules for every template are now S3.1 and the S3 list.
- Deleted terms: "Report", "Draft", "Reader" (parameter `reader`), "Shape" (parameter `shape` and Shapes), "Headline" (S2.2), "So-what" (S2.4), "Outcome", "Code word", "Verified" and "Ask" (the S3 list), "Slug" (S5.2).
- S4.2 is joined to S4.1, and S4.3 and S4.4 are now S4.2.
- The limit of 3 corrections in S4 is now carried by the loop default of `method`.
- New S5 Next: an existing file with neither a yes nor another path is STOP. Its Post was true there, because the old file passes `test -s`.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- the place of a failure contradicted the progress template
