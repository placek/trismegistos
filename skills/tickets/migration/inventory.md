# tickets: inventory

Source: `SKILL.md` and `TEMPLATE.md` at `pre-migration`. Types: action, condition,
constraint, fact, judgment, noise. Mechanisms (S5): delete, script, enforce, strict step,
loose step, reference, definition, parameter.

## S3 and S5. Statements of `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | Break a plan, spec, or conversation into a set of **tickets**: tracer-bullet vertical slices, each declaring the tickets that **block** it. | fact | definition | Definitions "Ticket", "Slice", "Blocker" |
| I2 | 14 | Tickets live as markdown files in `docs/issues/<feature-slug>/`, next to the feature's `spec.md` if there is one. | fact | parameter | Parameters `feature-slug`; Definitions "Ticket" |
| I3 | 14 | Layout, fields and `Status:` values are the `issues` skill's (`skill_view`). | fact | strict step | S5.1; Parameters `status` |
| I4 | 16 | **A ticket is a contract, not a note to self.** | fact | definition | Definitions "Ticket" |
| I5 | 16 | Whoever picks it up — `claudius`, `heavy`, Claude Code, or you in three weeks — has none of this conversation, and the codebase may move under it. | fact | definition | Definitions "Executor" |
| I6 | 16 | Write it to the standard in `triage/AGENT-BRIEF.md` (`skill_view`): durable over precise, behavioural over procedural, independently checkable acceptance criteria, stated scope boundaries. | constraint | strict step | S5.2, S5 Constraints |
| I7 | 18, 20 | ## Process / ### 1. Gather context | noise | strict step | `## Steps`, S1 title |
| I8 | 22 | Work from whatever is already in the conversation context. | action | strict step | S1.2 |
| I9 | 22 | If the user passes a reference (e.g. `docs/issues/<feature-slug>/spec.md`) as an argument, read the full file, including any `## Comments`. | condition | strict step | S1.1; Parameters `reference` |
| I10 | 24 | ### 2. Explore the codebase (optional) | condition | strict step | S2 title, S2.1 |
| I11 | 26 | If you have not already explored the codebase, do so to understand the current state of the code. | condition | strict step | S2.1, S2 Post; Definitions "Explored" |
| I12 | 26 | Ticket titles and descriptions should use the project's domain glossary vocabulary, and respect ADRs in the area you're touching. | constraint | loose step | S3 criterion 6 |
| I13 | 28 | Look for opportunities to prefactor the code to make the implementation easier. | judgment | strict step | S2.4; Definitions "Prefactor" |
| I14 | 28 | "Make the change easy, then make the easy change." | fact | definition | Definitions "Prefactor" |
| I15 | 30, 32 | ### 3. Draft vertical slices / Break the work into **tracer bullet** tickets. | action | loose step | S3 title, S3 Goal |
| I16 | 36 | Each slice cuts a narrow but COMPLETE path through every layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer | constraint | definition | Definitions "Slice"; S3 criterion 1 |
| I17 | 37 | A completed slice is demoable or verifiable on its own | constraint | loose step | S3 criterion 2 |
| I18 | 38 | Each slice is sized to fit in a single fresh context window | constraint | loose step | S3 criterion 3 |
| I19 | 39 | Any prefactoring should be done first | constraint | loose step | S3 criterion 4 |
| I20 | 43 | Give each ticket its **blocking edges**: the other tickets that must complete before it can start. | action | loose step | S3 Goal, S3 Post; Definitions "Blocker" |
| I21 | 43 | A ticket with no blockers can start immediately. | fact | definition | Definitions "Blocker" |
| I22 | 45 | **Wide refactors are the exception to vertical slicing.** | condition | loose step | S3 criteria 1 and 5; `WIDE-REFACTOR.md` intro |
| I23 | 45 | A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. | fact | definition | Definitions "Wide refactor"; `WIDE-REFACTOR.md` Definitions |
| I24 | 45 | Don't force it into a tracer bullet; sequence it as **expand–contract**. | constraint | reference | S3 criterion 5; `WIDE-REFACTOR.md` intro |
| I25 | 45 | Start with the expand: add the new form beside the old so nothing breaks. | fact | reference | `WIDE-REFACTOR.md` sequence row 1 |
| I26 | 45 | Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. | fact | reference | `WIDE-REFACTOR.md` sequence row 2, Definitions "Batch" |
| I27 | 45 | Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. | fact | reference | `WIDE-REFACTOR.md` sequence row 3 |
| I28 | 45 | When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket; green is promised only there. | condition | reference | `WIDE-REFACTOR.md` "When a Batch cannot stay Green alone" |
| I29 | 47, 49 | ### 4. Quiz the user / Present the proposed breakdown as a numbered list. | action | strict step | S4 title, S4.1; Definitions "Breakdown" |
| I30 | 49-53 | For each ticket, show: **Title**: short descriptive name; **Blocked by**: which other tickets (if any) must complete first; **What it delivers**: the end-to-end behaviour this ticket makes work | action | strict step | S4.2 |
| I31 | 55, 57 | Ask the user: Does the granularity feel right? (too coarse / too fine) | action | strict step | S4.3 |
| I32 | 58 | Are the blocking edges correct: does each ticket only depend on tickets that genuinely gate it? | action | strict step | S4.4 |
| I33 | 59 | Should any tickets be merged or split further? | action | strict step | S4.5 |
| I34 | 61 | Iterate until the user approves the breakdown. | condition | strict step | S4.6, S4 Post, S4 Next; S3 Pre, S3 criterion 7 |
| I35 | 63, 65 | ### 5. Write the ticket files / Write one file per approved ticket to `docs/issues/<feature-slug>/<NN>-<slug>.md`, numbered from `01` in dependency order (blockers first). | action | strict step | S5 title, S5.4, S5 Post; Definitions "Breakdown" |
| I36 | 65 | Each file's `Blocked by:` line lists the numbers of the tickets it depends on. | action | strict step | S5.6 |
| I37 | 65 | Use the ticket template below: one ticket per file, never a single combined file. | constraint | strict step | S5.5, S5 Constraints |
| I38 | 65 | Set `Status: ready-for-agent` unless instructed otherwise; | condition | strict step | S5.7; Parameters `status` |
| I39 | 65 | the tickets are agent-grabbable by construction. | noise | delete | None. It is the reason for the default in I38; the default stays in Parameters `status` |
| I40 | 67 | Work the **frontier**: any ticket whose blockers are all `Status: done`. | fact | definition | Definitions "Frontier"; DONE |
| I41 | 67 | For a purely linear chain that means top to bottom. | fact | definition | DONE |
| I42 | 69 | Do NOT modify the spec or any parent issue file. | constraint | strict step (enforcement candidate) | S5 Constraints, S5 Post |
| I43 | 71-73 | The file's shape — the template, the two conditional sections (*Where it stands now*, *Key interfaces*), and why a ticket names modules rather than paths: [`TEMPLATE.md`](../TEMPLATE.md). | fact | reference | S5.5 |
| I44 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I45 | 34, 41 | `<vertical-slice-rules>` and `</vertical-slice-rules>` | noise | delete | None. Markup around I16 to I19; the criteria list of S3 replaces it |
| I46 | implicit | Choose the folder `docs/issues/<feature-slug>/` when no spec names it. | action | parameter | Parameters `feature-slug` |
| I47 | implicit | Read the domain glossary and the ADRs before you use their terms. | action | strict step | S2.2, S2.3 |
| I48 | implicit | Write no ticket file before the user approves the breakdown. | constraint | strict step (enforcement candidate) | S4 Constraints |
| I49 | implicit | Look at what the folder already holds before you write numbered files into it. | action | strict step | S5.3, S5.4, S5 Next |
| I50 | implicit | Load `issues` and `triage/AGENT-BRIEF.md` before the files are written (the text names `skill_view` but not the moment). | action | strict step | S5.1, S5.2 |

## S3 and S5. Statements of `TEMPLATE.md`

`TEMPLATE.md` holds a template and facts for one branch (S5), and no steps of the process.
It stays a reference file. One line changed: its pointer now names `S5`.

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| T1 | 3-4 | Reached from `tickets` step 5, when writing the files. The template, the two conditional sections, and the rule on paths and snippets. | fact | reference | `TEMPLATE.md` line 3, now "Reached from `tickets` S5" |
| T2 | 6-22 | The template: title, `Status:`, `Blocked by:`, `## What to build`, `## Acceptance criteria`, `## Out of scope`. | fact | reference | `TEMPLATE.md`, unchanged; S5.5 |
| T3 | 25 | Two sections are conditional. Add **Where it stands now** above *What to build* when the ticket changes behaviour that already exists, because "what happens today" is the half a fresh executor cannot infer. | condition | reference | `TEMPLATE.md`, unchanged; S5.5 |
| T4 | 25 | Add **Key interfaces** when specific types, function signatures or config shapes have to change — name them, so the executor can find them however the tree looks by then. | condition | reference | `TEMPLATE.md`, unchanged; S5.5 |
| T5 | 27 | `Out of scope` is not optional. An executor with a fresh context and no conversation will otherwise tidy the thing next to the thing, and a diff wider than the ticket fails it even when the acceptance criteria pass. | constraint | reference | `TEMPLATE.md`, unchanged; S5.5 |
| T6 | 29 | Avoid specific file paths or code snippets: they go stale fast, and a ticket may be picked up weeks later. | constraint | reference | `TEMPLATE.md`, unchanged; S5.5 |
| T7 | 29 | Name the module, the type or the seam instead, and let the executor orient with `graft` (`graft ask`, `callers`, `skeleton`) rather than a path that has moved. | constraint | reference | `TEMPLATE.md`, unchanged |
| T8 | 29 | Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits. | condition | reference | `TEMPLATE.md`, unchanged |
| T9 | 31 | (A brief handed straight to an executor *now* — `delegate`'s Goal/Where/Acceptance/Constraints shape — may name paths, because it is used before they can go stale. A ticket may not. Same information, different shelf life.) | fact | reference | `TEMPLATE.md`, unchanged |

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I42 (no change to the spec or a parent issue file), I48 (no Ticket file before the user
approves), M13 (at most 5 runs of S4).

Scripts (S6): none. No statement is a group of deterministic commands.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I2, I46 | no "otherwise" branch: "if there is one" | Where do the tickets go when there is no spec? | (a) `docs/issues/<feature-slug>/`, the slug made from the feature name; (b) ask the user for the slug; (c) STOP | (a), as parameter `feature-slug`. **repo**: `skills/issues/SKILL.md` (layout), `skills/spec/SKILL.md` (same default) |
| M2 | I8, I9 | no "otherwise" branch | What if neither the conversation nor a reference describes the work? | (a) STOP and wait for the user; (b) ask a question and continue | (a): S1 Post fails, S1 Next goes to STOP |
| M3 | I10, I11 | R5, R6: "(optional)" and "already explored" have no test | When is the exploration skipped? | (a) when you read, in this session, the code of each existing module that the work changes; (b) when any project file was read; (c) never | (a), as the term "Explored" |
| M4 | I12 | R10: a "should" with no exception. R5: the glossary has no location | When may a ticket not use the glossary or the ADRs, and where are they? | (a) SHOULD; exception: the project has none; the glossary is `CONTEXT.md`; (b) MUST | (a). **repo**: `skills/domain/SKILL.md` (`CONTEXT.md`, `docs/decisions/`) |
| M5 | I13 | a judgment with no output | What does "look for opportunities to prefactor" produce? | (a) a list of Prefactors, each a Ticket in the Breakdown; the list may be empty; (b) a remark in the report only | (a) |
| M6 | I19 | R5: "should be done first" has no reference point | First before what? | (a) a Prefactor is a Blocker of each Slice that it eases, so it has a lower number; (b) every Prefactor is a Blocker of every Slice | (a) |
| M7 | I16 | R5: "every layer (schema, API, UI, tests)" | What if the project has no such layer, or the behaviour does not touch it? | (a) each layer that the behaviour touches; (b) all four, always | (a) |
| M8 | I18 | R5: "a single fresh context window" is a threshold with no number | How is the size checked? | (a) a yes/no question for each Ticket: can an Executor with no earlier context finish it in one session? The user's answer on granularity in S4 is the second check; (b) a numeric limit on modules or lines | (a) |
| M9 | I1, I16, I20, I32 | R4: "ticket", "slice", "tracer bullet", "vertical slice"; "blocking edges", "blockers", "depends on", "gate" | Which terms does the skill keep? | (a) "Ticket" for the unit, "Slice" for the tracer-bullet kind of Ticket, "Blocker" for the relation; `Blocked by:` is the field name only; (b) "Ticket" and "Blocker" only | (a). "tracer-bullet" stays in the definition of "Slice" because the description and `ship/GATES.md` use it |
| M10 | I15, I16, I19, I22 | conflict: "break the work into tracer bullet tickets" against prefactoring and wide refactors, which are not vertical slices | What kinds of Ticket are there? | (a) three: Slice, Prefactor, part of a Wide refactor sequence; (b) a Prefactor is folded into its first Slice | (a), as S3 criterion 1 |
| M11 | I23, I26 | R5: "blast radius", "batch", "green" have a special meaning and no definition | Where are they defined? | (a) in `WIDE-REFACTOR.md`, the one branch that uses them; (b) in `SKILL.md` | (a); "Wide refactor" itself is also in `SKILL.md`, because S3 must recognise one |
| M12 | I28 | ambiguity: "that all block a final integrate-and-verify ticket" | Is the Contract ticket a Blocker of the Integrate-and-verify ticket, or the other way round? | (a) the text names only the Migrate tickets as its Blockers: keep that and say no more; (b) Contract is a Blocker too; (c) Integrate-and-verify is a Blocker of Contract | (a) |
| M13 | I34 | R9: "iterate until the user approves" has no maximum | How many times may the Breakdown be presented? | (a) 5; (b) 3; (c) no maximum, because each round waits for the user | (a) |
| M14 | I34 | no "otherwise" branch | What if the user's answer is neither an approval nor a change (a refusal, silence on the point)? | (a) STOP, no file written; (b) ask again | (a) |
| M15 | I35, I49 | no "otherwise" branch: "numbered from `01`" assumes an empty folder | What if the folder already holds numbered ticket files? | (a) STOP and wait for the user; (b) continue at the next free number, as `wayfinder/MODES.md` does for an epic; (c) overwrite | (a) |
| M16 | I29, I35 | two numberings: the list is "numbered" in step 4, the files are "numbered from `01` in dependency order" in step 5 | Are they the same numbers? | (a) yes: the Breakdown is in dependency order from the draft on, and its number is the file's `NN`; (b) renumber when the files are written | (a) |
| M17 | I38 | R6: "unless instructed otherwise" | Who instructs, and with which values? | (a) the user names a `Status:` value of the `issues` skill; (b) an instruction in the spec counts too | (a), as parameter `status` |
| M18 | I40, I41 | R5: "work the frontier" in a skill that writes tickets and builds none | Who works the frontier, and when? | (a) whoever takes the Tickets next: DONE reports the Frontier and says that work starts there; (b) it is the order in which the files are written; (c) delete it, `issues` owns the frontier | (a). The meaning is cited from `skills/issues/SKILL.md`, which adds `ready-for-agent` to it |
| M19 | I42 | R5: "any parent issue file" | Which files may not change? | (a) the spec, a parent issue file, and every file that was in the folder before S5; (b) `spec.md` only | (a) |
| M20 | I6 | R7: "the standard in `triage/AGENT-BRIEF.md`" has no check | What shows that a Ticket meets it? | (a) the four properties that the original names, one yes/no question each; the file is read in S5.2; (b) the brief template of that file is used for the Ticket | (a). **repo**: `skills/tickets/TEMPLATE.md` is the shape of a Ticket |
| M21 | I3, I6, I50 | no moment for the two `skill_view` loads | When are `issues` and `triage/AGENT-BRIEF.md` read? | (a) in S5, before the files are written; (b) in S1 | (a) |
| M22 | I36 | no "otherwise" branch | What does `Blocked by:` hold when a Ticket has no Blocker? | (a) `none`; (b) an empty line | (a). **repo**: `skills/tickets/TEMPLATE.md` line 9, `skills/issues/SKILL.md` |

## Notes for the review

- `skills/issues/SKILL.md` says that a feature ticket carries a `Type:` line. The template in
  `TEMPLATE.md` has none, before and after this migration. Not changed here: it would add
  behaviour.
- T8 ("note briefly", "just the important bits") is a judgment inside a reference file. It
  is unchanged.

## Compact pass

- Dropped terms: Ticket and Executor (opening lines), Wide refactor (S3 criterion 5), Explored (S2.1), Frontier (DONE).
- S2.2 and S2.3 are one sub-step. S4.1 and S4.2 are one sub-step.
- S5.3 holds the STOP for a folder that already has numbered tickets; S5.4 and S5.5 are one sub-step; the AGENT-BRIEF standard is in S5.2.
- `WIDE-REFACTOR.md`: Blast radius and Batch are in its opening lines; the second copy of the Wide refactor definition is gone.
- The maximum of 5 rounds in S4 stays written.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- the slug of `docs/issues/foo.md` was `issues`
- the Contract could run before integrate-and-verify
- the template had no `Type:` line
