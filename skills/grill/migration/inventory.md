# grill: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | Interview the user relentlessly until you reach a shared understanding. | action | strict step | S2 Next (the loop leaves only to S6 or STOP), S6, Definitions "Shared understanding" |
| I2 | 12 | Map this as a **design tree**: every decision branches into the decisions that hang off it. | action | strict step | S1, Definitions "Design tree", "Decision" |
| I3 | 14 | Work the tree in **rounds**. | action | definition | Definitions "Round"; the loop S2 → S3 → S4 → S5 → S2 |
| I4 | 14 | The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. | fact | definition | Definitions "Frontier", "Prerequisite", "Settled", "Question"; S2.3 |
| I5 | 14 | Ask the whole frontier in one round: | action | strict step | S4.1, S4.4, S4 Post |
| I6 | 14 | number each question | action | strict step | S4.2 |
| I7 | 14 | and give your recommended answer. | action | strict step | S4.3 |
| I8 | 14 | Then wait for the user's answers before the next round. | action | strict step (enforcement candidate) | S4.5, S4 Next |
| I9 | 16-28 | Format a round like so: (the fenced template, lines 18-28) | fact | definition: every Round uses it, so it stays in `SKILL.md` | S4.4, template byte for byte |
| I10 | 30 | Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. | fact | strict step | S5.1, S5.4, Definitions "Frontier" |
| I11 | 30 | Recompute the frontier and ask the next round. | action | strict step | S5 Next → S2, S2.3 |
| I12 | 30 | A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one. | constraint | strict step | S4 Constraints, Definitions "Frontier" |
| I13 | 32 | Finding _facts_ is your job, never the user's. | constraint | strict step | S3 Constraints |
| I14 | 32 | When a frontier question needs a fact from the environment (filesystem, tools, etc.), look it up yourself, inline | condition | strict step | S3.2, S3.3, Definitions "Fact", "Lookup" |
| I15 | 32 | (or, if it is a large survey, as a card through `delegate`); | condition | strict step | S3.4, Definitions "Large survey" |
| I16 | 32 | don't ask the user for anything you could look up yourself. | constraint | strict step | S3 Constraints (one line with I13) |
| I17 | 32 | Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now. | constraint | strict step | Definitions "Prerequisite", S3 Constraints, S3.1 |
| I18 | 32 | The _decisions_ are the user's: put each to them and wait. | constraint | strict step | Definitions "Decision", S4 Constraints, S5 Constraints |
| I19 | 34-35 | When the answers are the project's own words — a term being coined, sharpened or disputed — load `domain` (`skill_view`) beside this skill | condition | strict step | S5.5, Definitions "Term" |
| I20 | 35-36 | and write the glossary and the ADRs as the decisions land, rather than after. | action | strict step | S5.6 |
| I21 | 38 | The session is done when the frontier is empty: every branch of the design tree visited, nothing left silently assumed. | fact | strict step | S2.1, S2.2, S2 Next, S6 Pre |
| I22 | 38 | Do not act on it until the user confirms you have reached a shared understanding. | constraint | strict step (enforcement candidate) | S5 Constraints, S6 Constraints, S6 Post, STOP 2, Definitions "Act" |
| I23 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I24 | implicit | Know which plan, decision or idea is grilled before the first round. | action | parameter | Parameters `subject`, S1 Pre |
| I25 | implicit | Record each answer against its decision, so that a settled decision is not asked again. | action | strict step | S5.1, S5.2 |
| I26 | implicit | Ask the user to confirm the shared understanding when the frontier is empty. | action | strict step | S6.1, S6.2, S6.3 |
| I27 | implicit | Wait for a running card when every open question depends on it. | action | strict step | S3.6, S3 Next |

No statement is deleted and none is a script: no action has the same output for the same
input. No statement moved to a reference file: every fact is used on the main path.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I22 (no file change between the first Round and the user's yes, apart from the `domain`
writes), I8 (the turn ends after a Round is sent).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I1 | R6: "relentlessly" is not testable | What does relentless mean as a test? | (a) the loop does not end while a Decision is not Settled: the only exits are S6 and STOP; (b) also: a vague answer does not settle a Decision and is asked again; (c) a minimum number of Questions | (a) **repo**: line 38 of the original names the one end condition |
| M2 | I1, I22 | R5: "shared understanding" has no test | When is it reached? | (a) every Decision is Settled and the user says yes; (b) the user says yes at any time | (a) **repo**: line 38 of the original |
| M3 | I4 | R5: "settled" has no test | What settles a decision? | (a) the user's answer, and accepting the recommended answer is an answer; (b) also a recommended answer that the user did not oppose | (a) **repo**: line 32 of the original, "The decisions are the user's" |
| M4 | I4, I10, I12, I15, I17, I20 | R4: several words for one concept: "decision" and "question"; "prerequisites", "depends on" and "downstream"; "settled" and "land"; "look up", "exploration" and "survey"; "sub-agent" and "card" | Which word stays? | (a) Decision (the choice) and Question (its text), Prerequisite, Settled, Lookup, card; (b) keep the original words | (a). "card" is **repo**: `skills/delegate/SKILL.md` ("Where older notes mention a child or a sub-agent, read 'a card'") |
| M5 | I3, I11 | R9: the round loop has no maximum | What bounds the loop? | (a) parameter `max_rounds`, default 20; at the limit STOP, report the open Decisions, and the user decides whether to go on; (b) the same with default 10; (c) STOP after two Rounds in a row that settle nothing | (a) |
| M6 | I8 | no "otherwise" branch | What if the user answers only some Questions, or replies with a question? | (a) the answered Decisions are Settled, the others stay in the Frontier and the next Round asks them again; a question from the user is answered; (b) take the recommended answer for the rest; (c) STOP | (a) |
| M7 | I14 | R6: "etc." in "(filesystem, tools, etc.)" | What is the environment? | (a) anything a tool in this session can read: a file, a command's output, a tool's result; (b) the filesystem only | (a) |
| M8 | I15 | R5: "large survey" has no threshold | When is a lookup large? | (a) more than 10 tool calls; (b) more than one repository or directory tree; (c) more than 25 tool calls | (a) |
| M9 | I14, I16 | no "otherwise" branch | What if the lookup finds no fact? | (a) ask the user for that fact in the same Round; (b) STOP | (a) |
| M10 | I17 | no "otherwise" branch | What if every open Question waits for a running card, or the card fails? | (a) wait for the card and handle its result as `delegate` states, then go on; once for each card; (b) STOP | (a) **repo**: `skills/delegate/SKILL.md` sections 3 to 5 own the wait, the check and the failure |
| M11 | I19, I20 | R5: "as the decisions land, rather than after" has no moment; no "otherwise" branch | When are the glossary and the ADRs written, and what if no answer holds a Term? | (a) in S5 of the same Round, before the next Round is asked; with no Term, `domain` is not loaded; (b) once, before DONE | (a) **repo**: `skills/domain/SKILL.md` ("Update CONTEXT.md inline ... Don't batch these up") |
| M12 | I21 | R6: "nothing left silently assumed" is not testable | What shows that nothing is assumed? | (a) before each Frontier, each assumption that the user did not state becomes a Decision, so S6 is reached only when there is none; (b) one check before the confirmation only | (a) |
| M13 | I20, I22 | conflict: write the glossary and the ADRs during the session, but do not act before the user confirms; R5: "act" | What is acting, and are the `domain` writes allowed? | (a) Act = change a file or start other work because of a Decision; the `domain` writes of S5 are the one exception; (b) no write of any kind before the yes | (a) **repo**: lines 34-36 of the original order the writes during the session |
| M14 | I22 | no "otherwise" branch | What if the user does not confirm? | (a) a correction or a new Decision goes back through S5 and S2; any other reply is STOP; (b) STOP in every case | (a) **repo**: `skills/ship/GATES.md` ("the user confirms or corrects") |
| M15 | I26 | implicit action with no stated form | What does the user see when asked to confirm? | (a) each Settled Decision with its answer, one line each, then the question; (b) the question only | (a) `skills/ship/GATES.md` writes the understanding back before its gate in the same way |
| M16 | I24 | no "otherwise" branch | What if no plan, decision or idea is named? | (a) STOP: report that `subject` is missing and wait for the user; (b) invent a subject from the conversation | (a) |
| M17 | I2 | R5: "map" has no place | Where is the design tree kept? | (a) in the agent's own notes, not shown unless the user asks; (b) shown to the user in every Round; (c) in a file | (a) |

## Notes for the owner

- `skills/README.md` (ownership table) lists `grill` among the skills that `measure` binds.
  The original `grill` does not name `measure`, so the strict version does not either.

## Compact pass

The Parameters and Definitions headings are gone; the terms sit under the title.
- "Decision", "Design tree" and "Prerequisite" are plain words, fixed in S1.1 and S1.2. "Fact" and "Lookup" are in S3, "Large survey" in S3.2, "Round" in S4, "Term" in S5.4.
- "Act" and its one exception are the "In every step" rule, which also binds STOP.
- S2 and S3 state their STOP (`max_rounds` reached; empty Frontier with no card), because a true Post would fall through.
- `max_rounds` stays written: it is 20, not the default 3.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- a tree where every decision waits for a fact ended in STOP
