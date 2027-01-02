# domain: inventory

Source: `SKILL.md`, `ADR-FORMAT.md` and `CONTEXT-FORMAT.md` at `pre-migration`. The two
reference files are in the inventory because each holds steps of the process. A link
target inside a quoted statement is written from this folder (`../`), so that it resolves.
Types: action, condition, constraint, fact, judgment, noise. Mechanisms (S5): delete, script,
enforce, strict step, loose step, reference, definition.

## S3 and S5. Statements of `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | Actively build and sharpen the project's domain model as you design. | noise | delete: the description says it, and S2 to S6 do it | none |
| I3 | 12 | This is the *active* discipline: challenging terms, inventing edge-case scenarios, and writing the glossary and decisions down the moment they crystallise. | fact | delete: a summary of I13 to I30 | none; "the moment they crystallise" is S3 Constraints and the Pre of S4 |
| I4 | 12 | Merely reading `CONTEXT.md` for vocabulary is not this skill. | constraint | strict step | S1 Pre |
| I5 | 14-22 | Most repos have a single context: (tree: `CONTEXT.md` and `docs/decisions/0001-event-sourced-orders.md` at the root) | fact | reference | `CONTEXT-FORMAT.md` "Single vs multi-context repos"; Definitions "Context" |
| I6 | 24 | If a `CONTEXT-MAP.md` exists at the root, the repo has multiple contexts. | condition | definition | Definitions "Context"; S1.1; `CONTEXT-FORMAT.md` |
| I7 | 24 | The map points to where each one lives: | fact | reference | `CONTEXT-FORMAT.md` "Single vs multi-context repos" |
| I8 | 26-33 | (tree: root `docs/decisions/` ← system-wide decisions; `src/ordering/CONTEXT.md`; `src/ordering/docs/decisions/` ← context-specific decisions) | fact | reference | `CONTEXT-FORMAT.md` (tree); `ADR-FORMAT.md` "Decisions directory"; S6.1 |
| I9 | 35 | Create files lazily: only when you have something to write. | constraint | strict step | S1 Constraints |
| I10 | 35 | If no `CONTEXT.md` exists, create one when the first term is resolved. | condition | strict step | S3.1 |
| I11 | 35 | If no `docs/decisions/` exists, create it when the first ADR is needed. | condition | strict step | S6.2 |
| I12 | 37 | During the session | fact | strict step | the line under `## Steps`: S1 and S2 each run at most once for one message |
| I13 | 39-41 | When the user uses a term that conflicts with the existing language in `CONTEXT.md`, call it out immediately. | condition | strict step | S2.1, S2 Constraints |
| I14 | 41 | "Your glossary defines 'cancellation' as X, but you seem to mean Y. Which is it?" | fact | definition | wording list under S2 |
| I15 | 43-45 | When the user uses vague or overloaded terms, propose a precise canonical term. | condition | strict step | S2.2, Definitions "Fuzzy word" |
| I16 | 45 | "You're saying 'account': do you mean the Customer or the User? Those are different things." | fact | definition | wording list under S2 |
| I17 | 47-49 | When domain relationships are being discussed, stress-test them with specific scenarios. | condition | strict step | S2.3 |
| I18 | 49 | Invent scenarios that probe edge cases and force the user to be precise about the boundaries between concepts. | judgment | strict step | S2.3, S2.4 |
| I19 | 51-53 | When the user states how something works, check whether the code agrees. | condition | strict step | S2.5 |
| I20 | 53 | If you find a contradiction, surface it: | condition | strict step | S2.6 |
| I21 | 53 | "Your code cancels entire Orders, but you just said partial cancellation is possible. Which is right?" | fact | definition | wording list under S2 |
| I22 | 55-57 | When a term is resolved, update `CONTEXT.md` right there. | condition | strict step | S2 Next row 1, S3.2, S3.3, Definitions "Resolved" |
| I23 | 57 | Don't batch these up: capture them as they happen. | constraint | strict step | S3 Constraints |
| I24 | 57 | Use the format in [CONTEXT-FORMAT.md](../CONTEXT-FORMAT.md). | action | strict step | S3.2 |
| I25 | 59 | `CONTEXT.md` should be totally devoid of implementation details. | constraint | strict step | S3 Constraints, S3 Post, Definitions "Implementation detail" |
| I26 | 59 | Do not treat `CONTEXT.md` as a spec, a scratch pad, or a repository for implementation decisions. | constraint | strict step | S3 Constraints |
| I27 | 59 | It is a glossary and nothing else. | fact | definition | Definitions "Glossary" |
| I28 | 61-63 | Only offer to create an ADR when all three are true: | condition | strict step | S4, S4 Next, S5.1 |
| I29 | 65 | **Hard to reverse**: the cost of changing your mind later is meaningful | fact | definition | Definitions "ADR-worthy"; full text in `ADR-FORMAT.md` "When to offer an ADR" (was there already) |
| I30 | 66 | **Surprising without context**: a future reader will wonder "why did they do it this way?" | fact | definition | as I29 |
| I31 | 67 | **The result of a real trade-off**: there were genuine alternatives and you picked one for specific reasons | fact | definition | as I29 |
| I32 | 69 | If any of the three is missing, skip the ADR. | condition | strict step | S4 Next "Anything else" |
| I33 | 69 | Use the format in [ADR-FORMAT.md](../ADR-FORMAT.md). | action | strict step | S6.1, S6.3, S6.4 |
| I34 | implicit | Read the glossary before you compare the user's words with it. | action | strict step | S1.4 |
| I35 | implicit | Notice that the session settled a decision, and test it. | action | strict step | S2 Next row 2, S4 Pre, Definitions "Decision" |
| I36 | implicit | Wait for the user's answer to the offer before a file is written. | action | strict step | S5.2, S5 Next, S6 Pre |
| I37 | implicit | Confirm that the entry is in the file after the write. | action | strict step | S3 Post, S6 Post |

## Statements of `ADR-FORMAT.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| A1 | 1-3 | ADRs live in `docs/decisions/` as `NNNN-slug.md` (sequential numbers: `0001-slug.md`, `0002-slug.md`). | fact | reference | `ADR-FORMAT.md` line 3, unchanged |
| A2 | 3 | The `docs` skill owns the file's front matter, template, status values and index entry; follow it for every ADR. | action | strict step | S6.4; the sentence stays in `ADR-FORMAT.md` for the skills that cite the file |
| A3 | 3 | Create the directory lazily, when the first ADR is needed. | action | strict step | S6.2; as a fact in `ADR-FORMAT.md` "Decisions directory" |
| A4 | 5 | A short ADR is fine: when the context is obvious, Context, Decision and Consequences can be a sentence each. | fact | reference | `ADR-FORMAT.md`, unchanged |
| A5 | 5 | The value is in recording *that* a decision was made and *why*. | fact | reference | `ADR-FORMAT.md`, unchanged |
| A6 | 7-9 | Scan `docs/decisions/` for the highest existing number and increment by one. | action | strict step | S6.3; as a fact in `ADR-FORMAT.md` "Numbering" |
| A7 | 11-17 | All three of these must be true: (the three tests) | fact | reference | `ADR-FORMAT.md` "When to offer an ADR", unchanged; Definitions "ADR-worthy" |
| A8 | 19 | If a decision is easy to reverse, skip it: you'll just reverse it. If it's not surprising, nobody will wonder why. If there was no real alternative, there's nothing to record beyond "we did the obvious thing." | fact | reference | `ADR-FORMAT.md`, unchanged |
| A9 | 21-29 | What qualifies (seven kinds of decision) | fact | reference | `ADR-FORMAT.md`, unchanged; S4 reads it through Definitions "ADR-worthy" |

## Statements of `CONTEXT-FORMAT.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| F1 | 1-23 | Structure (the template of `CONTEXT.md`) | fact | reference | `CONTEXT-FORMAT.md`, unchanged; S3.2, S3 Post |
| F2 | 25-27 | **Be opinionated.** When multiple words exist for the same concept, pick the best one and list the others under `_Avoid_`. | judgment | reference | `CONTEXT-FORMAT.md` "Rules", unchanged; S3.2 |
| F3 | 28 | **Keep definitions tight.** One or two sentences max. Define what it IS, not what it does. | constraint | reference | `CONTEXT-FORMAT.md` "Rules", unchanged; S3.2 |
| F4 | 29 | **Only include terms specific to this project's context.** General programming concepts (timeouts, error types, utility patterns) don't belong even if the project uses them extensively. Before adding a term, ask: is this a concept unique to this context, or a general programming concept? Only the former belongs. | condition | definition | Definitions "Term"; the rule stays in `CONTEXT-FORMAT.md` "Rules" |
| F5 | 30 | **Group terms under subheadings** when natural clusters emerge. If all terms belong to a single cohesive area, a flat list is fine. | judgment | reference | `CONTEXT-FORMAT.md` "Rules", unchanged; S3.2 |
| F6 | 32-34 | **Single context (most repos):** One `CONTEXT.md` at the repo root. | fact | reference | `CONTEXT-FORMAT.md`, unchanged |
| F7 | 36-52 | **Multiple contexts:** A `CONTEXT-MAP.md` at the repo root lists the contexts, where they live, and how they relate to each other: (template of the map) | fact | reference | `CONTEXT-FORMAT.md`, joined with I6 |
| F8 | 54-56 | The skill infers which structure applies: If `CONTEXT-MAP.md` exists, read it to find contexts | action | strict step | S1.1; as a fact in `CONTEXT-FORMAT.md` |
| F9 | 57 | If only a root `CONTEXT.md` exists, single context | fact | definition | Definitions "Context"; `CONTEXT-FORMAT.md` |
| F10 | 58 | If neither exists, create a root `CONTEXT.md` lazily when the first term is resolved | condition | strict step | S3.1; as a fact in `CONTEXT-FORMAT.md` |
| F11 | 60 | When multiple contexts exist, infer which one the current topic relates to. | action | strict step | S1.2; as a fact in `CONTEXT-FORMAT.md` |
| F12 | 60 | If unclear, ask. | condition | strict step | S1.3 |

No statement is a script: no step runs several deterministic commands with logic between
them. The two commands in the Posts (`grep -c`, `ls`) stay inline.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I9 (no file before a term or an ADR needs it), I25 and I26 (no implementation detail in
`CONTEXT.md`), I36 (no ADR file before the user's yes).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I12 | R9: the session is a loop with no maximum | What bounds the loop? | (a) S1 and S2 each run at most once for one user message; (b) a fixed number of rounds | (a) |
| M2 | I12 | no end condition | When is the run finished? | (a) when the discussion ends, or when the skill that loaded `domain` finishes; (b) after the first write; (c) never: it reports nothing | (a) |
| M3 | I3, I13, I22 | R4: "glossary", "existing language", "domain model", "domain language" and "`CONTEXT.md`" name one thing; "term", "language" and "vocabulary" name another | Which words stay? | (a) "Glossary" for the file, "Term" for an entry; (b) keep the file name only | (a) |
| M4 | I13 | R5: "conflicts with the existing language" has no test | What is a conflict? | (a) the user gives a Term a meaning other than its Glossary entry; (b) as (a), and also the use of a word that an entry lists under `_Avoid_` | (a): it is the case of the original example. (b) would add a challenge |
| M5 | I13 | R6: "immediately" | When is the challenge made? | (a) in the reply to the message that caused it; (b) at the end of the topic | (a) |
| M6 | I15 | R5: "vague or overloaded" has no test | What is such a word? | (a) a word that can name two or more concepts, or whose meaning the message does not fix; (b) the agent decides | (a), as "Fuzzy word" |
| M7 | I17, I18 | R9: "scenarios" has no count | How many scenarios for one message? | (a) one; (b) as many as the agent finds; (c) three | (a) |
| M8 | I19, I20 | no "otherwise" branch | What if the code agrees, or no code exists for the statement? | (a) say nothing about it and continue; (b) report that the code agrees | (a) |
| M9 | I22 | R5: "resolved" has no test | When is a term resolved? | (a) the user stated or confirmed one meaning; (b) the agent judges that the talk converged | (a) |
| M10 | I22, I23 | R6: "right there", "as they happen" | When is the entry written? | (a) in the turn in which the Term is Resolved; (b) before the session ends | (a) |
| M11 | I22 | "update" does not say what happens to an older entry | What if the Term has an entry already? | (a) the entry is rewritten in place; (b) both stay; (c) ask the user | (a): `CONTEXT-FORMAT.md` has one entry for each term |
| M12 | I25, I26 | R5: "implementation details" has no test | What is one? | (a) a statement of how the code does something: a file, function, type, library or algorithm; (b) the agent decides | (a) |
| M13 | I28 | R5: nothing says what starts the three tests | What is tested? | (a) each choice between alternatives that the session settled; (b) only a choice the user calls a decision | (a), as "Decision": line 12 says decisions are written "the moment they crystallise" |
| M14 | I29-I31 | R6: "meaningful", "real", "genuine" | How is each test answered? | (a) yes or no with one reason, against "What qualifies" in `ADR-FORMAT.md`; (b) a threshold, for example "a quarter to swap out" | (a) **repo**: `ADR-FORMAT.md` lines 19-29 |
| M15 | I28 | no "otherwise" branch: "offer" has no answer path | What if the user says no, or does not answer? | (a) no ADR, no second question, continue; (b) ask again | (a) |
| M16 | I33, A2 | conflict: two files own the ADR's content | Who owns the template and the index entry? | (a) `docs`; (b) `ADR-FORMAT.md` | (a) **repo**: `ADR-FORMAT.md` line 3, `skills/README.md` |
| M17 | I8, A1, A6 | no rule for the directory in a repo with several contexts | Which `docs/decisions/` gets the file, and which one is scanned for the number? | (a) the context's own for a decision about one context, the root one for a system-wide decision; the number comes from the directory that gets the file; (b) always the root | (a) **repo**: the tree at `SKILL.md` lines 26-33 |
| M18 | A6 | no "otherwise" branch | What is the number when the directory is empty? | (a) `0001`; (b) `0000` | (a) **repo**: `ADR-FORMAT.md` line 3 |
| M19 | F12 | R6: "unclear" | When does the agent ask which context? | (a) when two or more contexts fit the topic, or none fits; the answer comes in the next message, and S1 runs again on it; (b) the agent decides | (a) |
| M20 | F11 | the topic can move during the session | When is the context chosen? | (a) again at each user message, in S1; the map and each glossary are read once in a session; (b) once, at the start | (a) |
| M21 | I10, F10 | conflict with I9 if the file is made at the start | What if neither `CONTEXT.md` nor `CONTEXT-MAP.md` exists? | (a) one context at the root, and the file is created in S3 only; (b) create an empty file in S1 | (a) **repo**: `CONTEXT-FORMAT.md` line 58 |
| M22 | F2, F5 | R6: "the best one", "natural clusters" | Are these two format rules made testable? | (a) no: they stay as judgment in `CONTEXT-FORMAT.md`, and the user corrects the entry; (b) add a test for each | (a) |
| M23 | I22, I28 | one message can resolve a term and settle a decision | Which comes first? | (a) the term (S3), then the decision (S4); (b) the decision first | (a): the order of the original sections |
| M24 | I12 | the whole skill has no stated report | What does DONE report? | (a) each Term written with its path, each ADR path, each offer declined; (b) nothing | (a) |

## Compact pass

The Definitions heading is gone; the terms sit under the title.
- "Glossary" is now the `CONTEXT.md` of the Context. "Fuzzy word" is in S2.2, "Implementation detail" in the S3 constraint, "ADR-worthy" in S4.1.
- The three wordings (I14, I16, I21) sit under S2.1, S2.2 and S2.6.
- The numbering rule and the choice of directory (S6.1, S6.3) are both in S6.1.
- One pass for each user message has no maximum, and the text says so, because the loop default is 3.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- one "no" dropped the other Decisions of the same message
