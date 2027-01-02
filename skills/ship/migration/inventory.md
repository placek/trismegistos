# ship: inventory

Source: `SKILL.md`, `GATES.md` and `THE-RUN.md` at `pre-migration`. The two reference files
hold the steps of the stages, so they are inventoried with `SKILL.md`. Line: `S` = `SKILL.md`,
`G` = `GATES.md`, `T` = `THE-RUN.md`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition.

Step IDs in the new files: S1-S2 in `SKILL.md`, G1-G12 in `GATES.md`, R1-R14 in
`THE-RUN.md`. "Def" = Definitions of the file named.

## S3 and S5. Statements

### `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | S 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | S 12 | Drive one piece of work from a loose idea to a verified, documented, reported change by running the other skills in order. | noise | delete | none: the `description` and the Stages table say it |
| I3 | S 12 | Ship decides which skill runs next, records where you are, and holds the gates. | fact | delete | none: S1, S2 and Def "Gate" do each part; `skills/README.md` holds the sentence |
| I4 | S 14-17 | vision → plan → acceptance → implement → verify → document → report → finish, with (gate) under the first three. | fact | definition | `SKILL.md` Def "Stage", Stages table |
| I5 | S 19 | Three gates stop for the user: after vision (shared understanding), after plan (tickets approved), and after acceptance (the acceptance tests that frame the work are written and red). | fact | definition | `SKILL.md` Def "Gate", Stages table; G4, G6, G7, G12 |
| I6 | S 19 | From there ship runs to the end without check-ins. | constraint | strict step | S2 Constraints |
| I7 | S 19 | Only four things stop it: an irreversible or destructive operation; | constraint | strict step (enforcement candidate) | `SKILL.md` Def "Stop condition" (1), S2 Constraints |
| I8 | S 19 | a security-sensitive action; | constraint | strict step | Def "Stop condition" (2), S2 Constraints |
| I9 | S 19 | a side effect outside the repo (a merge, a push, a publish) | constraint | strict step (enforcement candidate) | Def "Stop condition" (3), S2 Constraints |
| I10 | S 19 | or a hand-off to `claudius` or `heavy` (each card asks the user once, on purpose: it spends a subscription or money); | constraint | strict step | Def "Stop condition" (3), R2 Constraints |
| I11 | S 19 | or a plan so broken that every path forward is a guess. | constraint | strict step | Def "Stop condition" (4), S2 Constraints, `THE-RUN.md` Def "Plan defect" |
| I12 | S 19 | Everything else is a ruling: decide, record it in the ship log as `Ruling: <what> - <why> - <cost if wrong>`, keep going. | action | definition | `SKILL.md` Def "Ruling", S2 Constraints |
| I13 | S 21 | Between gates, unattended means ruled, not asked. | constraint | strict step | S2 Constraints |
| I14 | S 21 | Every skill ship loads runs without a user at hand. | fact | strict step | S2 Constraints |
| I15 | S 21 | Where one says to ask or confirm (`tdd` confirming seams, `diagnose` showing its hypotheses), take its recommended option, log a ruling, and continue. | condition | strict step | S2 Constraints |
| I16 | S 21 | The four stops stay stops. | constraint | strict step | S2 Constraints |
| I17 | S 25 | Everything lives in `docs/issues/<feature-slug>/`, next to the `spec.md` and tickets the other skills write. | fact | definition | `SKILL.md` Def "Slug" |
| I18 | S 25 | Ship keeps its own section at the bottom of `spec.md`: | fact | definition | `SKILL.md` Def "Ship log" |
| I19 | S 27-42 | The `## Ship` template: `Branch:` line, eight boxes, `Ruling: ...`. | fact | reference | `GATES.md`, block under G8 |
| I20 | S 44 | On invocation, resolve the feature slug from the argument | action | strict step | Parameters `feature`, S1.2 |
| I21 | S 44 | (or ask for one line describing the work and derive it). | condition | strict step | S1.1, S1.3 |
| I22 | S 44 | If `docs/issues/<slug>/spec.md` exists, read its `## Ship` section and resume at the first unchecked stage; | condition | strict step | S1.4 |
| I23 | S 44 | do not redo checked stages. | constraint | strict step | S1 Constraints |
| I24 | S 44 | If it does not exist, start at vision. | condition | strict step | S1.5 |
| I25 | S 44 | Announce where you are: "Resuming `invoice-payments` at implement, 2 of 4 tickets done." | action | strict step | S1.6 |
| I26 | S 46 | Before touching code, load `branching` (`skill_view`) and follow it to the merge: | action | strict step | S2.1, S2 Constraints |
| I27 | S 46 | it pins the base, cuts `feature/<slug>`, and sets the shape of the commits. | fact | strict step | S2.3, S2 Post |
| I28 | S 46 | Never implement on `main`/`master`. | constraint | strict step (enforcement candidate) | S2 Constraints |
| I29 | S 50-59 | The Stages table: eight rows, what each ends on, which file holds it. | fact | definition | `SKILL.md` Stages table |
| I30 | S 61-62 | Load the file for the stage you are entering — `GATES.md` while the user is still shaping the work, `THE-RUN.md` once stage 3's gate is passed. | action | definition | `SKILL.md`, line under the Stages table |
| I31 | S 62-63 | Size the request in stage 1 before anything else: | action | strict step | G1; `SKILL.md`, line under the Stages table |
| I32 | S 63-64 | a spike ends there, a small change skips the spec, and work too big for one epic goes to `wayfinder` instead. | fact | reference | `GATES.md` Size table; named in `SKILL.md` under the Stages table |
| I33 | S 68 | It does not re-grill on resume: a checked stage is done. | constraint | strict step | S1 Constraints |
| I34 | S 69 | It does not skip a gate because the answer seems obvious. Present, then wait. | constraint | strict step (enforcement candidate) | S1 Constraints, Def "Gate" |
| I35 | S 70 | It does not merge, push, or publish without the user choosing it in step 8. | constraint | strict step (enforcement candidate) | S2 Constraints, R13, R14 |
| I36 | S 71 | It does not fix bugs or refactor beyond the tickets, except the verify-stage cleanup above. | constraint | strict step | S2 Constraints |
| I37 | S 71 | Anything else is a new ticket, or a `refactor` session. | condition | strict step | S2 Constraints |
| I38 | S 73-75 | Credits: adapted from obra/superpowers (MIT), five skill names. | fact | unchanged | `SKILL.md` Credits |

### `GATES.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I39 | G 3-4 | Reached from `ship` at the start of a run: vision, plan, acceptance. Each ends by presenting and stopping for the user. | fact | reference | `GATES.md` opening lines |
| I40 | G 8 | Size the request first and say the size out loud so the user can correct it: | action | strict step | G1.1, G1.2 |
| I41 | G 10 | Spike: a feasibility question. | fact | reference | `GATES.md` Size table |
| I42 | G 10 | Answer it cheaply, keep nothing, report the finding. | action | loose step | G2 |
| I43 | G 10 | Ship ends here. | condition | strict step | G2 Next |
| I44 | G 11 | Small: a well-scoped change to a flow that already exists (a flag, a small endpoint, a one-file fix). | fact | reference | `GATES.md` Size table |
| I45 | G 11 | Grill briefly, | action | strict step | G3.4 |
| I46 | G 11 | then write a single ticket in step 2 instead of a spec and breakdown. | action | strict step | G5.1, G7 |
| I47 | G 12 | Feature: everything else. Full pipeline. | fact | reference | `GATES.md` Size table |
| I48 | G 13 | Too big for one epic: several independent subsystems, or more than one session's worth of decisions. | fact | reference | `GATES.md` Size table |
| I49 | G 13 | Stop and suggest `wayfinder`; | action | strict step | G1.3, G1 Next |
| I50 | G 13 | ship one of its resolved slices later. | fact | strict step | G1.3 |
| I51 | G 15 | Load two skills with `skill_view` (`grill` and `domain`) | action | strict step | G3.1 |
| I52 | G 15 | and grill until the frontier is empty. | action | strict step | G3.3 |
| I53 | G 15 | Explore the codebase yourself for facts; | action | strict step | G3.2 |
| I54 | G 15 | the decisions are the user's. | constraint | strict step | G3 Constraints |
| I55 | G 15 | When you believe you have shared understanding, write it back in a few lines (what, for whom, done-when, out of scope) | action | strict step | G3.5 |
| I56 | G 15 | and stop for the gate: the user confirms or corrects. | action | strict step | G4 |
| I57 | G 17 | Tick `vision`. | action | strict step | G8.3 |
| I58 | G 21 | Load the `spec` skill (`skill_view`): synthesise the conversation into `docs/issues/<slug>/spec.md`. | action | strict step | G5.2, G5.3 |
| I59 | G 21 | Then load `tickets`: break it into tracer-bullet tickets with `Blocked by:` edges. | action | strict step | G6.1, G6.2 |
| I60 | G 21 | `tickets` already quizzes the user on the breakdown; their approval of it is the second gate. | fact | strict step | G6.4, G6 Post |
| I61 | G 21 | For a small change, write one ticket by hand from the `tickets` template and skip the quiz. | condition | strict step | G7 |
| I62 | G 23 | Load `security` (`skill_view`) for the spec's *Security and data* section: assets, trust boundaries, data classes, top threats, and a control per threat; | action | strict step | G5.4, G5.5 |
| I63 | G 23 | each control becomes a ticket. | action | strict step | G6.3 |
| I64 | G 25 | Append the `## Ship` section to `spec.md`, | action | strict step | G8.2 |
| I65 | G 25 | tick `plan` with the ticket count, | action | strict step | G8.4, G8.5 |
| I66 | G 25 | commit `docs/issues/` on the branch. | action | strict step | G8.6 |
| I67 | G 29 | This is outside-in TDD (the double loop): an outer loop of acceptance tests written now from the spec, and an inner loop of unit-level red-green per ticket in step 4. | fact | reference | `GATES.md` Def "Outside-in TDD" |
| I68 | G 29 | Load the `tdd` skill (`skill_view`) for the seam vocabulary and the test rules; both loops follow them. | action | strict step | G9.1, Def "Outside-in TDD" |
| I69 | G 31 | Acceptance tests are the frame for the implementation: they say what the software must do for a person, at the highest seam, and they all start red. | fact | definition | `SKILL.md` Def "Acceptance test" |
| I70 | G 31 | They are not a specification of the code's shape. | fact | definition | `SKILL.md` Def "Acceptance test" |
| I71 | G 33 | Pick the seam. The highest one available: the HTTP or CLI surface, the application service, the UI flow. | action | strict step | G9.3, G9 Post |
| I72 | G 33 | The spec's Testing Decisions should name it. | condition | strict step | G9.2 |
| I73 | G 33 | If the project has no seam an end-to-end test can drive cheaply (no integration harness, no test database, no app-level entry point), building that seam is the first ticket; | condition | strict step | G9.4, `GATES.md` Def "No seam" |
| I74 | G 33 | do not fall back to unit tests and call them acceptance tests. | constraint | strict step | G9 Constraints |
| I75 | G 34 | Write one failing acceptance test per user story in the spec | action | strict step | G10.1 |
| I76 | G 34 | (one per ticket where stories are too coarse). | condition | strict step | G10.2 |
| I77 | G 34 | Each asserts an outcome the story's actor can observe, in the domain's vocabulary, | constraint | strict step | G10.4 |
| I78 | G 34 | with expected values taken from the spec, never derived from the code. | constraint | strict step | G10.5, G10 Constraints |
| I79 | G 34 | Mocks only at system boundaries. | constraint | strict step | G10 Constraints |
| I80 | G 35 | Run them. | action | strict step | G11.1 |
| I81 | G 35 | Every one must fail, for the right reason (the behaviour is missing, not a typo). | constraint | strict step | G11.2, G11 Post |
| I82 | G 35 | Record which tests cover which tickets under `## Tests` in each ticket file. | action | strict step | G11.4 |
| I83 | G 36 | Show the list and the red run, and stop for the gate: the user confirms these are the right outcomes, or changes them. | action | strict step | G12.1, G12 Next |
| I84 | G 38 | Tick `acceptance`. | action | strict step | G12.2 |
| I85 | G 40 | Hardening. Acceptance tests are soft on detail and hard on outcome. | fact | reference | `THE-RUN.md` Hardening (the branch that uses it) |
| I86 | G 40 | As implementation fixes the details the spec left open (an exact message, a field name, the shape of a fixture, the order of two steps), update the test to match; that is expected. | condition | reference | `THE-RUN.md` Def "Detail", Hardening |
| I87 | G 40 | Loosening an assertion because the code "works" is not: that turns the frame into a tautology. | constraint | reference | `THE-RUN.md` Hardening |
| I88 | G 40 | The rule that separates the two is that every change to an acceptance test after the gate is a ruling in the ship log (`Ruling: acceptance 03 now expects net not gross - spec said "amount", chose net - cost if wrong: one column`). | constraint | reference | `THE-RUN.md` Hardening; R1 Constraints |
| I89 | G 40 | A silent edit to an acceptance test is the one forbidden move. | constraint | reference (enforcement candidate) | `THE-RUN.md` Hardening |

### `THE-RUN.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I90 | T 3-4 | Reached from `ship` once the acceptance tests are red and approved: implement, verify, document, report, finish. | fact | reference | `THE-RUN.md` opening lines |
| I91 | T 4-5 | A question becomes a ruling; only the four stops in `SKILL.md` stop the run. | constraint | strict step | `THE-RUN.md` opening lines; S2 Constraints |
| I92 | T 9 | Load the `implement` skill (`skill_view`); it keeps ticket `Status:` lines current. | action | strict step | R1.1 |
| I93 | T 9 | Work the frontier in number order. | action | strict step | R1.2 |
| I94 | T 9 | Each ticket is the inner loop of `tdd`, driven by its acceptance tests: | fact | strict step | R4 |
| I95 | T 11 | Run the ticket's acceptance tests; they are red. | action | strict step | R1.3, R4 Pre |
| I96 | T 11 | Take the first unit-level behaviour needed to move them: | action | strict step | R4.2 |
| I97 | T 11 | write the failing unit test, see it fail, write the minimum code, see it pass, commit. | action | strict step | R4.3 to R4.7 |
| I98 | T 11 | Repeat. | action | strict step | R4.9, R4 Constraints |
| I99 | T 12 | When the ticket's acceptance tests go green, the ticket is `done`, with its acceptance criteria ticked. | condition | strict step | R5 |
| I100 | T 12 | Not before. | constraint | strict step | R5 Constraints |
| I101 | T 13 | Refactoring waits for step 5. | constraint | strict step | R1 Constraints |
| I102 | T 13 | Acceptance-test changes are rulings (see Hardening). | constraint | strict step | R1 Constraints |
| I103 | T 15 | Delegating tickets. `implement` hands every ticket bigger than a surgical edit to `delegate`, one ticket per brief: | condition | strict step | R1 Next, R2.1 |
| I104 | T 15 | the ticket file, its acceptance tests as the acceptance command, `spec.md`, `CONTEXT.md` if present, and an instruction to load `tdd`. | action | strict step | R2.2, R2.3, R2.4 |
| I105 | T 15 | Ship adds nothing to the delegation rules. | constraint | strict step | R2 Constraints |
| I106 | T 17 | Plan defects are rulings. | constraint | strict step | R1 Constraints, `THE-RUN.md` Def "Plan defect" |
| I107 | T 17 | If a test will not go green and the cause is not obvious, load `diagnose` rather than guessing. | condition | strict step | R4.8, R4 Constraints, R7.4 |
| I108 | T 17 | A perf-scoped ticket runs the `perf` skill (`skill_view`) as its inner loop instead of `tdd`: baseline before code, budget from the spec, one change per measurement. | condition | strict step | R1 Next, R3, R2.5 |
| I109 | T 19 | Tick `implement` when every ticket is `Status: done`. | action | strict step | R6 |
| I110 | T 23 | Load the `verify` skill (`skill_view`) and hold to it for the rest of the run. | action | strict step | R7.1, R7 Constraints |
| I111 | T 23 | The gate command is the project's `check` target (`setup`). | fact | definition | `SKILL.md` Def "Check" |
| I112 | T 25 | Run the project's full checks: typecheck, lint, test suite, build. | action | strict step | R7.2, Def "Check" |
| I113 | T 25 | All green, evidence in this session. | constraint | strict step | R7 Post |
| I114 | T 26 | Walk the spec's acceptance criteria and user stories one by one against the running code. | action | strict step | R8.1, R8.2 |
| I115 | T 26 | Tick each in the ticket files; | action | strict step | R8.3 |
| I116 | T 26 | a criterion you cannot demonstrate is not met. | condition | strict step | R8.4 |
| I117 | T 27 | Load `audit` (`skill_view`) against the branch's merge base; | action | strict step | R9.1 |
| I118 | T 27 | it runs `threats` over the same diff as its third axis. | fact | strict step | R9.1 |
| I119 | T 27 | Fix every Standards, Spec, or security finding that would affect a person using the software: reproduce with a failing test, make it pass, rerun the full checks. | action | strict step | R9.2, R9.3, R9.4, `THE-RUN.md` Def "Blocking finding" |
| I120 | T 27 | A cleanup that touches one module and needs no new tests is made here (`refactor` for the steps); | condition | strict step | R9.5 |
| I121 | T 27 | anything larger becomes a new ticket. | condition | strict step | R9.6, R9.7 |
| I122 | T 27 | Findings you decline become rulings. | condition | strict step | R9.8 |
| I123 | T 27 | Minor polish is listed for the report, not fixed. | condition | strict step | R9.9 |
| I124 | T 28 | Repeat 1-3 until a pass produces no fixes. | action | strict step | R9 Next, `THE-RUN.md` Def "Pass" |
| I125 | T 30 | Tick `verify` with the commands and results (`tests 84/84, tsc clean, build ok`). | action | strict step | R10 |
| I126 | T 34 | Documentation is part of the change, not an afterthought. | noise | delete | none: a reason, and the document Stage is a step of the run |
| I127 | T 36 | Update every doc the change made stale or incomplete: README, `docs/`, CHANGELOG, API reference, CLI help, config examples, comments that described the old behaviour. | action | strict step | R11.1, `THE-RUN.md` Def "Document" |
| I128 | T 36 | Add docs for anything a user needs to know to use the feature. | action | strict step | R11.2 |
| I129 | T 37 | Load `domain` (`skill_view`) once more: any term the work introduced goes into `CONTEXT.md`; | action | strict step | R11.3, R11.4 |
| I130 | T 37 | any decision that met the three ADR tests gets its ADR. | condition | strict step | R11.5 |
| I131 | T 38 | Load `docs` (`skill_view`) and route each outcome to its home, | action | strict step | R11.6, R11.7 |
| I132 | T 38 | then commit the result as `docs: <what changed>` (`branching`). | action | strict step | R11.8 |
| I133 | T 40 | Tick `document`. | action | strict step | R11.9 |
| I134 | T 44 | Load the `report` skill (`skill_view`) and write a change summary for the person who asked for the feature, saved to `docs/issues/<slug>/report.md`. | action | strict step | R12.1, R12.2, R12.4 |
| I135 | T 44 | The durable record of the work is the `docs/log/` entry written in the document stage; the report links to it. | fact | strict step | R11.7, R12.4 |
| I136 | T 44 | Issue folders are never deleted or moved (the `issues` skill). | constraint | strict step | R12 Constraints |
| I137 | T 44 | If the run stopped short (a spike, a blocker), write a progress report instead. | condition | strict step | G2 (a spike), R12.3 (a blocker) |
| I138 | T 46 | Set `spec.md`'s `Status:` to `done`, tick `report`, commit. | action | strict step | R12.5, R12.6, R12.7 |
| I139 | T 50 | Run the full checks once more on the final tree (evidence, again). | action | strict step | R13.1 |
| I140 | T 50 | Then present exactly this and wait: | action | strict step | R13.2 |
| I141 | T 52-58 | The finish menu: the summary line and three numbered choices. | fact | reference | `THE-RUN.md`, block under R13 |
| I142 | T 60 | Carry out the choice. | action | strict step | R14 |
| I143 | T 60 | For 1, merge as `branching` prescribes (`--no-ff`, summary message), | condition | strict step | R14.1 |
| I144 | T 60 | then run the checks again on the merged result before deleting the branch. | action | strict step | R14.2, R14 Constraints |
| I145 | T 60 | For 2, follow the repo's PR conventions and report the URL. | condition | strict step | R14.3, R14.4, R14.5 |
| I146 | T 60 | Tick `finish`. | action | strict step | R14.7 |
| I147 | T 62 | End with two lists in your final message, both exhaustive: Rulings I made (from the ship log, each with its cost if wrong) and Left for later (deferred review findings, follow-up ideas, remaining smells). | action | strict step | `SKILL.md` DONE |
| I148 | T 62 | They are the only place the decisions you took on the user's behalf reach them. | noise | delete | none: the reason for I147 |

### Implicit actions

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I149 | implicit | On resume, check out the branch that the `## Ship` section names. | action | strict step | S2.2 |
| I150 | implicit | When every stage is checked, there is nothing to resume. | condition | strict step | S1 Next (DONE) |
| I151 | implicit | A ticket whose acceptance tests are green when it is taken is closed with no new code. | condition | strict step | R1 Next (R5) |
| I152 | implicit | On resume at implement, `tdd` is loaded before the inner loop runs. | action | strict step | R4.1 |
| I153 | implicit | Choice 3 of the finish menu leaves the branch unchanged. | condition | strict step | R14.6 |

Enforcement candidates (no hook exists; the constraint stays in its step until one does):
I28 (no implementation on `main` or `master`), I35 and I9 (no merge, push or publish before
the user's choice), I7 (no destructive operation without a yes), I34 (no Gate skipped), I89
(no edit of an Acceptance test without a Ruling).

Scripts (S6): none. Each deterministic action is one existing command (`git branch
--show-current`, `grep`, `git status --short`, `test -s`), so it stays inline.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I12, I18 | R4: "the ship log" and "the `## Ship` section" name one thing | Which term? | (a) "Ship log", defined as the `## Ship` section; (b) "Ship section" | (a) **repo**: `skills/threats/SKILL.md` line 54 cites "the ship log" |
| M2 | I13 | R5: "between gates" has no limits | Where does "ruled, not asked" hold? | (a) from the vision Gate to DONE, except at a Gate; (b) only after the acceptance Gate | (a) **repo**: `skills/tdd/SKILL.md` line 28 rules the seams inside `ship`, and the seams are picked before the acceptance Gate |
| M3 | I7-I11, I16 | no "otherwise": what a stop does is not stated | What happens at one of the four stops? | (a) stops 1 to 3: get the user's yes, then continue; a no, and stop 4, go to STOP; (b) every stop ends the run at STOP | (a): line 19 says each card "asks the user once", and the finish menu waits and then carries out the choice |
| M4 | I8 | R5: "security-sensitive action" has no test | What is security-sensitive? | (a) an action on a secret or on personal data, the classes `security` owns; (b) leave it to judgment; (c) add authentication and permission changes | (a) |
| M5 | I11, I106 | conflict: "plan defects are rulings" and "a plan so broken ... stops" | Where is the line? | (a) a defect with one path that the spec, the tickets or the code support is a Ruling; with no such path it is stop 4; (b) every defect stops | (a), as Def "Plan defect" |
| M6 | I21 | R5: "derive it" | How is the slug derived? | (a) lower-case words of the line joined by hyphens, as the example `invoice-payments`; (b) ask the user for the slug | (a), in Def "Slug" |
| M7 | I22, I24 | no "otherwise": `spec.md` exists and has no `## Ship` section | Where does the run start? | (a) at vision: no stage is checked; (b) at plan; (c) ask the user | (a) |
| M8 | I22 | no "otherwise": every stage is checked | What then? | (a) DONE; (b) STOP | (a) |
| M9 | I26 | "before touching code" has no place in the order | When is the branch cut? | (a) after the vision Gate, before the plan Stage writes a file; (b) at the start of implement | (a) **repo**: `GATES.md` line 25 commits `docs/issues/` "on the branch" |
| M10 | I34, I56, I83 | R9: the correction loop at a Gate has no maximum | How many corrections at one Gate? | (a) 5, then STOP; (b) 3; (c) no number: each round waits for the user | (a), in Def "Gate" |
| M11 | I40 | "so the user can correct it" does not say whether to wait | Does G1 wait for a yes on the size? | (a) no: say it and go on; the vision Gate is the wait; (b) wait | (a) |
| M12 | I42 | R6: "cheaply" | What bounds the spike? | (a) a loose step with the criterion "the least work that gives the answer"; (b) a time limit | (a) |
| M13 | I42, I137 | conflict: "keep nothing" and "write a progress report" | What does a spike keep? | (a) no code; the progress report is the one file kept; (b) nothing, and the finding is in the reply only | (a) **repo**: `THE-RUN.md` line 44 names a spike |
| M14 | I45 | R6: "briefly" | How much grilling for a small change? | (a) one round of `grill`; (b) until the frontier is empty, as for a feature; (c) only the questions that change the ticket's acceptance criteria | (a) |
| M15 | I55 | R6: "a few lines" | How long is the shared understanding? | (a) four lines, one for each part; (b) no limit | (a) |
| M16 | I57, I64 | conflict: vision is ticked before the `## Ship` section exists | Where is the tick for vision written? | (a) in G8, when the section is appended; (b) create `spec.md` in vision | (a) **repo**: the template (`SKILL.md` lines 32-33) shows vision and plan ticked together |
| M17 | I61 | conflict with I34: "skip the quiz" for a small change | Is there still a plan Gate? | (a) yes, on the single ticket; (b) no | (a) **repo**: `SKILL.md` line 69 |
| M18 | I46, I64 | conflict: a small change has no `spec.md`, and the `## Ship` section is appended to `spec.md` | Where is the Ship log of a small change? | (a) a `spec.md` with a title, a `Status:` line and the section only; (b) at the end of the ticket file; (c) none: a small change does not resume | (a): it keeps the resume rule of line 44 and the `Status:` line that R12 sets |
| M19 | I60, I62, I63 | order: the security section and its control tickets are named after the Gate on the tickets | Is the security section written before the tickets? | (a) yes: it is part of the spec, and the control tickets are in the breakdown that the user approves; (b) after, and the control tickets are added without a Gate | (a) **repo**: `skills/spec/SKILL.md` writes "Security and Data" in the spec |
| M20 | I72 | no "otherwise": the spec names no seam | What then? | (a) pick the highest seam available and log a Ruling; (b) ask the user | (a) **repo**: `skills/tdd/SKILL.md` line 28 |
| M21 | I73 | R6: "cheaply" | When has a project no seam? | (a) the three conditions in the parenthesis; (b) judgment | (a), as Def "No seam" |
| M22 | I73 | no "otherwise": what follows the new seam ticket | Are the acceptance tests still written now? | (a) yes, against the seam that the ticket will build; they are red; (b) build the seam first, then return; (c) STOP | (a) |
| M23 | I76 | R6: "too coarse" | When is a story too coarse? | (a) when it covers more than one ticket; (b) judgment | (a) |
| M24 | I75 | no "otherwise": a small change has no user stories | What are its tests written from? | (a) one test for the single ticket; (b) write stories first | (a) |
| M25 | I81 | R9: correcting a test that is not red for the right reason has no maximum | How many corrections? | (a) 3; (b) 1 | (a) |
| M26 | I98 | R9: "Repeat" has no maximum | How many red-green cycles for one ticket? | (a) 20, then STOP; (b) 10; (c) no number: the ticket bounds it | (a): `tickets` sizes a ticket for one context window |
| M27 | I99, I93 | R9: the loop over tickets has no maximum | What bounds it? | (a) one pass for each ticket in the folder, plus one; (b) a fixed number | (a) |
| M28 | I107 | R6: "will not go green", "not obvious" | When is `diagnose` loaded? | (a) when you cannot state the cause from the test's output; (b) after 3 failed attempts | (a) |
| M29 | I104, I108 | conflict: the brief says "load `tdd`", a perf-scoped ticket uses `perf` "instead of `tdd`" | What does the brief of a perf-scoped ticket name? | (a) `perf`; (b) `tdd` | (a) |
| M30 | I111, I112, I139, I144 | R4: "the gate command", "full checks", "the checks"; "gate" is also the user gate | Which term? | (a) "Check" = the `check` target (`setup`), and without one the four commands of line 25; (b) "gate command" | (a) |
| M31 | I113 | no "otherwise": the checks are not green | What then? | (a) correct and run again, 3 times in one pass at most, with `diagnose` for an unknown cause; (b) STOP | (a) |
| M32 | I116 | no "otherwise": a criterion is not met | What then? | (a) it is a Spec finding, fixed in R9; (b) STOP | (a) |
| M33 | I119 | R5: "would affect a person using the software" | What is the test? | (a) keep the phrase, as Def "Blocking finding"; (b) a severity scale | (a) **repo**: `skills/threats/SKILL.md` line 53 uses the same phrase |
| M34 | I121 | no "otherwise": the new ticket | Is a ticket written in verify worked in this run? | (a) no: it is listed under Left for later; (b) yes: return to implement | (a) **repo**: `SKILL.md` line 71 and `THE-RUN.md` line 62 |
| M35 | I124 | R9: "until a pass produces no fixes" has no maximum | How many passes? | (a) 5, then STOP; (b) 3 | (a) |
| M36 | I137 | "(a blocker)": no step reaches the report after a blocker | When is a progress report written? | (a) when the user ends the run after a STOP; `Status:` stays, report is not ticked; (b) at every STOP | (a) |
| M37 | I139, I144 | no "otherwise": the checks fail on the final tree or on the merged result | What then? | (a) STOP; the branch is not deleted; (b) return to verify | (a) |
| M38 | I140 | no "otherwise": the user picks none of the three | What then? | (a) STOP: no merge, no push; (b) take choice 3 | (a) |
| M39 | I146 | order: `finish` is ticked after the merge, so the tick is not in a commit | When is `finish` ticked? | (a) as written, after the choice is carried out; (b) before, in a commit | (a) |
| M40 | I30, I35, I101 | R4: "stage 3", "step 8", "step 5", "step 2", "step 4" name steps by number | How are steps named? | (a) step IDs (G, R) and Stage names; (b) keep the numbers | (a): "the verify stage", which four other skills cite, keeps its name |

## Compact pass

- Defaults: the limits of 3 corrections in G11 and R7 are now the loop default of `method`.
- `SKILL.md`: "Slug" → parameter `feature`, S1.3; "Stage" → the table, now without its skills column; "Tick" → "Ship log". S2 constraints follow its Next line; `branching` for each commit → S2.1.
- `GATES.md`: "Size" → the table under G1; "No seam" → G9.4; "Outside-in TDD" → the opening of G9. Ticking vision and plan (I57, I65) → G8.2, in the template.
- `THE-RUN.md`: "Plan defect" → the rules after R1; "Detail" → Hardening; "Blocking finding" → R9.2; "Pass" → R9 Next; "Document" → R11.1.
- Limits that are not 3 stay written: 5 corrections at a Gate, 20 cycles in R4, one R1 per ticket (now R5 Next), 5 passes in R9.
- G12 Post and R12 Post now hold the tick and the commit, so that a missing one is STOP and not the next step.
- R9 Next names STOP after 5 passes, because a true Post would otherwise reach R10.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- the Acceptance tests were never committed
- G8 committed the issues of other efforts
- R5 ticked criteria that no run proved, and R8 never unticked one
- a resumed run did not find its `in-progress` ticket
- finish was ticked after the merge and never committed
