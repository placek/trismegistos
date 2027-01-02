# implement: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. Words in square brackets are carried over from the start of the same source
sentence; nothing else is reworded.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | Implement the work described by the user in the spec or tickets. | action | strict step | Parameters `work`, S1.1, S4.2 |
| I2 | 12 | These usually live in `docs/issues/<feature-slug>/`: a `spec.md` plus numbered ticket files. | fact | parameter | Parameters `work`, Definitions "Ticket" |
| I3 | 14 | Work the tickets in order | constraint | strict step | Definitions "Frontier ticket", S2, S5 Next |
| I4 | 14 | taking only ones whose `Blocked by:` tickets are all `Status: done`. | condition | definition (enforcement candidate) | Definitions "Frontier ticket", S2.1, S2.2 |
| I5 | 14 | Set a ticket's `Status:` line to `in-progress` when you start it | action | strict step | S2.3 |
| I6 | 14 | tick its acceptance criteria as they pass | action | strict step | S5.1 |
| I7 | 14 | set it to `done` when it is finished. | action | strict step | S5.2 |
| I8 | 16 | A ticket bigger than a surgical edit goes to `delegate` (`skill_view`) | condition | strict step | S2 Next, S3.1, S3.2, Definitions "Surgical edit" |
| I9 | 16 | one ticket per card | constraint | strict step (enforcement candidate) | S3.2, S3 Constraints |
| I10 | 16 | you verify and commit what comes back as it says. | action | strict step | S3.3, S3.4 |
| I11 | 16 | Surgical edits, and anything `delegate` hands back to you, you make yourself. | condition | strict step | S2 Next, S3 Next, S4, Definitions "Handed back" |
| I12 | 18 | Load the `tdd` skill (`skill_view`) | action | strict step | S1.4 |
| I13 | 18 | use it where possible, at pre-agreed seams. | judgment | strict step | S4.1 |
| I14 | 20 | Run typechecking regularly | action | strict step | S4.3 |
| I15 | 20 | [Run] single test files regularly | action | strict step | S4.4 |
| I16 | 20 | [Run] the full gate once at the end: the project's `check` target (`setup`). | action | strict step | S6.1, S4 Constraints, Definitions "Check" |
| I17 | 22 | "Done" is the definition in `method`, not a ticket ticked. | fact | definition | Definitions "Done", DONE |
| I18 | 22 | Once done, load the `audit` skill (`skill_view`) to review the work | action | strict step | S7 |
| I19 | 22 | unless you are running under `ship`, whose verify stage does the review. | condition | strict step | S6 Next, Definitions "Under `ship`", DONE |
| I20 | 24 | Load `branching` (`skill_view`) | action | strict step | S1.2 |
| I21 | 24 | commit atomically, one logical change per commit | constraint | strict step | S4.2, S4.7 |
| I22 | 24 | including the updated `docs/issues/` files | constraint | strict step | S5.3 |
| I23 | 24 | on the current feature branch. | constraint | strict step (enforcement candidate) | S1.3, S1 Post, S4.7, S5.3 |
| I24 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I25 | implicit | Read the spec and the ticket files before a ticket is taken. | action | strict step | S1.1 |
| I26 | implicit | Decide what to do when no ticket can be taken: all are done, or the rest are not on the frontier. | condition | strict step | S2 Next |
| I27 | implicit | Correct a failure of the typecheck, of a test file or of the full gate before going on. | action | strict step | S4.5, S4.6, S6.2, S6.3, S6.4 |
| I28 | implicit | Report the result: the ticket states, the commits, the gate's result, the review. | action | strict step | DONE |

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I4 (a ticket with an open blocker is not claimed), I9 (one ticket per card), I23 (no commit
on the base branch).

Scripts (S6): none. See M28. Reference files: none, because no fact is used by one branch
only.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository, which is named.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I2 | no "otherwise" branch: "usually live in" | Where is the work when the user names no path? | (a) `work` is a required parameter, and without it S1 ends at STOP; (b) search `docs/issues/` for a folder with open tickets | (a) |
| M2 | I1 | no "otherwise" branch: "the spec or tickets" | What is worked when there is a spec and no ticket file? | (a) the spec, or the one file named, is the one Ticket; (b) STOP and ask for tickets | (a) |
| M3 | I3 | R5: "in order" | Which order? | (a) ascending ticket number; (b) the order the user lists | (a) **repo**: `skills/issues/SKILL.md` ("Take the lowest-numbered frontier ticket first") |
| M4 | I4 | R5: the ticket's own state is not named | Which `Status:` may a ticket have to be taken? | (a) `ready-for-agent`, the frontier of `issues`; (b) any value except `done` | (a) **repo**: `skills/issues/SKILL.md` (Fields, `Blocked by:`), `skills/README.md` (row `implement`: "take the frontier ticket") |
| M5 | I4, I5 | no "otherwise" branch | What if a ticket is already `in-progress` when the run starts? | (a) it is not taken, and the run ends at STOP when nothing else is left; (b) the run resumes it | (a) **repo**: `skills/issues/SKILL.md` ("Claiming ... so parallel sessions skip it"). This changes how an interrupted run resumes: `owner` should look |
| M6 | I4 | no "otherwise" branch | What if tickets remain and none is on the frontier (`needs-info`, `ready-for-human`, `implemented`, `wontfix`, blocked)? | (a) STOP and report; (b) continue to the full gate | (a) **repo**: `skills/ship/THE-RUN.md` ("Tick `implement` when every ticket is `Status: done`") |
| M7 | I3 | R9: the ticket loop has no maximum | What bounds the loop? | (a) one pass of S2 for each Ticket; (b) a fixed number | (a) |
| M8 | I6 | R6: "as they pass" | What shows that a criterion passes? | (a) a command run in this session; (b) the agent's reading of the code | (a) **repo**: `skills/method/SKILL.md` (Definition of done, item 1) |
| M9 | I7 | R5: "finished" | When is a ticket finished? | (a) every acceptance criterion is ticked; (b) the code is written | (a) **repo**: `skills/issues/SKILL.md` ("A `done` ticket has every acceptance criterion ticked") |
| M10 | I7 | no "otherwise" branch, and a loop with no maximum | What if a criterion does not pass after the change? | (a) return to S4, at most 3 runs of S4 for one Ticket, then STOP; (b) STOP at once; (c) return with no limit | (a) |
| M11 | I8 | R5: "bigger than a surgical edit" has no threshold | What is the test? | (a) the meaning comes from `delegate`, and this skill adds no threshold; (b) a threshold here, such as one file and 20 lines; (c) every ticket goes to `delegate` | (a) **repo**: `skills/README.md` (`delegate` owns "Delegation to claudius and heavy"; "An orchestrator adds no rules of its own"). `delegate` has no threshold either: `owner` should look |
| M12 | I10 | R4: "as it says" | What is "it"? | (a) `delegate`; (b) the card | (a) |
| M13 | I11 | R5: "hands back" | What is handed back? | (a) work that `delegate` tells you to do inline; (b) each card that failed | (a) **repo**: `skills/delegate/SKILL.md` ("finish the remainder inline", "do the work inline") |
| M14 | I10 | no "otherwise" branch | What if the verification fails and no work is handed back? | (a) STOP; (b) make the change yourself | (a) |
| M15 | I13 | R6: "where possible" | When is `tdd` not used? | (a) it is used for each Ticket that changes behaviour; (b) it is used for every Ticket | (a) **repo**: `skills/README.md` ("`tdd` wherever behaviour is written"), `skills/method/SKILL.md` (Definition of done, item 3) |
| M16 | I13 | R5: "pre-agreed seams" | Who defines them? | (a) `tdd`, cited and not restated; (b) a definition here | (a) **repo**: `skills/tdd/SKILL.md` ("Test only at pre-agreed seams") |
| M17 | I14, I15 | R6: "regularly" | When do the typecheck and the test files run? | (a) before each commit; (b) after each file edit; (c) once for each Ticket | (a) |
| M18 | I14 | no "otherwise" branch | What if the project has no typecheck command? | (a) skip the typecheck; (b) STOP | (a) |
| M19 | I15 | R5: "single test files" | Which files? | (a) each test file that the change touches; (b) only the test file written for the Ticket | (a) |
| M20 | I27 | R9: the correction loop has no maximum | How many corrections for one commit? | (a) 3; (b) 1; (c) 5 | (a) |
| M21 | I16, I27 | conflict: "once at the end" against a gate that fails | What happens when the full gate fails? | (a) the Check does not run in S4; in S6 a failure is corrected and the Check runs again, at most 3 corrections; (b) one run, then STOP | (a) |
| M22 | I16 | no "otherwise" branch | What if the project has no `check` target? | (a) STOP; (b) run the typecheck, then the tests | (a) **repo**: `skills/method/SKILL.md` (Definition of done, item 2: "not a subset") |
| M23 | I17, I18 | conflict: `audit` runs "once done", and Done in `method` includes `audit` | Which comes first? | (a) `audit` runs when every Ticket is `done` and the Check exits 0, and Done is claimed only in the DONE report; (b) Done is claimed before `audit` | (a) |
| M24 | I19 | R5: "running under `ship`" | What shows it? | (a) `ship` loaded this skill in this session; (b) `spec.md` has a `## Ship` section | (a) |
| M25 | I18 | no "otherwise" branch | What if `audit` reports findings? | (a) report them in DONE and correct nothing; (b) correct them and run `audit` again | (a). `owner` should look |
| M26 | I22 | R5: the commit is not named | Which commit holds the `docs/issues/` files? | (a) the one that `branching` prescribes; (b) the code commit | (a) **repo**: `skills/branching/SKILL.md` ("Docs are their own commits") |
| M27 | I23 | no "otherwise" branch | What if there is no feature branch? | (a) follow `branching` to pin the base and reach the feature branch; (b) STOP | (a) **repo**: `skills/branching/SKILL.md` ("Before any change: pin the base") |
| M28 | I4 | S5: finding the frontier gives the same output for the same input | Script or inline? | (a) inline: the `grep` that `issues` gives, then the agent reads each `Blocked by:` line; (b) a script in `skills/implement/scripts/` | (a) **repo**: `profile/config.yaml` runs `terminal()` in a docker sandbox that mounts `/srv/data/projects` only, and `Makefile` links the skills under `HERMES_HOME`, outside that mount, so a script beside the skill may be out of the sandbox's reach; `skills/issues/SKILL.md` owns "Finding work" |

## Compact pass

- Defaults: the limits of 3 corrections for one commit (S4) and for the Check (S6) are now the loop default of `method`.
- Definitions "Ticket" (I2) → parameter `work`; "Frontier ticket" (I3, I4) → S2.2; "Surgical edit" (I8) → S2 Next.
- Definitions "Handed back" (I11) → S3 Next; "Done" (I17) → DONE; "Under `ship`" (I19) → S6 Next.
- S1 (I12, I20, I23): S1.2 loads `branching` and `tdd`, S1.3 pins the base. S4 (I14, I15, I21): S4.2 runs the checks, S4.4 commits.
- The bound on the ticket loop (M7): S2 Constraints → S5 Next.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- a resumed run did not find its `in-progress` ticket
- a spec without tickets had no criteria, so S5 was true at once
