# refactor: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition.

`TECHNIQUES.md` beside it holds a table and no steps, so it is not inventoried. Its first
line cited "step 2 or 3"; it now cites S4 and S5, and it gained the Rank table (I30 to I32).

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | Improve the structure of existing code without changing what it does. | fact | definition | Definitions "Behaviour", "Operation" |
| I3 | 12 | A refactoring is a sequence of small, named, behaviour-preserving steps, each proven by the tests before the next begins. | fact | definition | Definitions "Operation"; S6 and its Next |
| I4 | 12 | This is the *change the shape* discipline; adding behaviour is `tdd`, and judging a finished diff is `audit`. | fact | definition | Definitions "Behaviour" |
| I5 | 16 | Behaviour is preserved. Outputs, side effects, errors, and public contracts stay identical. | constraint | definition | Definitions "Behaviour"; S5 Constraints |
| I6 | 16 | If a step would change any of them, it is a feature or a bug fix, not a refactoring: stop and ask. | condition | strict step | S5 Constraints and Next; S6 Next row 1 |
| I7 | 17 | One operation per step. Each step is a single named technique ("Extract Function", "Rename", "Move Method") | constraint | definition | Definitions "Technique", "Operation"; the three names in `TECHNIQUES.md` |
| I8 | 17 | that can be reviewed in a minute and reverted on its own. | constraint | definition | Definitions "Operation" |
| I9 | 18 | Tests gate every step. Green before, green after. | constraint | strict step (enforcement candidate) | S1 Post; S6.4; Definitions "Red", "Green" |
| I10 | 18 | Red means revert the step and take a smaller one; never fix forward. | constraint | strict step (enforcement candidate) | S6.7, S6.9, S6 Constraints |
| I11 | 19 | No hat-switching. Do not fix bugs, add features, or "while I'm here" anything. | constraint | strict step | S6 Constraints |
| I12 | 19 | Note them for a follow-up. | action | strict step | Definitions "Follow-up"; S6 Constraints; STOP 1; DONE |
| I13 | 21 | Read `CONTEXT.md` (if it exists) so new names use the project's vocabulary | action | strict step | S1.3; S5 Constraints |
| I14 | 21 | and respect ADRs in the area. | constraint | strict step | S1.4; S5 Constraints |
| I15 | 21 | Load the `design` skill (`skill_view`) when the question is where a seam belongs or how deep a module should be; | condition | strict step | S5.2 |
| I16 | 21 | use its terms (module, interface, depth, seam, adapter). | constraint | strict step | S5.2; the list of terms is not copied (M23) |
| I17 | 27 | Read every file you intend to change. Read, don't skim. | action | strict step | S1.2; S6.2 |
| I18 | 28 | Run the project's gate: the `check` target (`setup`). | action | strict step | S1.5; Definitions "Gate" |
| I19 | 28 | Without one, find the test command in the config, README and CI. | condition | definition | Definitions "Gate" |
| I20 | 28 | **The suite must be green before any edit.** | constraint | strict step (enforcement candidate) | S1 Constraints; S1 Post |
| I21 | 28 | If it is red, stop and report; don't refactor on a red baseline. | condition | strict step | S1 Next, "Anything else" |
| I22 | 29 | If the target has no tests, say so. | condition | strict step | Definitions "Covered"; S1 Next row 3; S2.1 |
| I23 | 29 | Either write **characterization tests** first (they assert what the code does *now*, right or wrong, at the public interface) or get the user's explicit acknowledgement that verification is manual. | action | strict step | S2.2, S2.3; S2 Post |
| I24 | 29 | Never proceed silently. | constraint | strict step | S2.1; S2 Post and Next |
| I25 | 30 | Commit or stash unrelated changes so `git status` is clean. | action | strict step | S3.1, S3.2; S3 Post; DONE (the stash) |
| I26 | 30 | Every green step will be a commit. | fact | strict step | S6.6; Definitions "Operation" |
| I27 | 34 | If the user named a specific operation ("extract this", "rename X"), skip to step 3. | condition | definition | Parameters `operation`; S3 Next |
| I28 | 36 | Otherwise walk the code against the **smell baseline** `audit` owns: `skill_view("audit", "SMELLS.md")`. | action | loose step | S4.1, S4.2 |
| I29 | 36 | Rank what you find: | judgment | loose step | S4.2; Definitions "Rank" |
| I30 | 38 | **Blocker**: prevents understanding or safe change (a 200-line function, a god class) | fact | reference | `TECHNIQUES.md`, "Ranks" |
| I31 | 39 | **Major**: real duplication, coupling, or complexity | fact | reference | `TECHNIQUES.md`, "Ranks" |
| I32 | 40 | **Minor**: naming, small structure | fact | reference | `TECHNIQUES.md`, "Ranks" |
| I33 | 42 | Present the ranked list, each item with the smell, the location, and the technique you'd apply. | action | loose step | S4.2, S4.3 |
| I34 | 42 | Wait for the user to pick. | action | strict step | S4.3; S4 Post |
| I35 | 46 | Break the agreed work into atomic steps, blockers first. | action | strict step | S5.1 |
| I36 | 46 | Each step must leave the code compiling and the tests runnable. | constraint | strict step | S5 Constraints |
| I37 | 46 | State the plan before touching anything: | action | strict step | S5.5; S1 Constraints |
| I38 | 48-52 | The example plan: three numbered lines (two Extract, one Rename with "12 call sites"). | fact | reference | `PLAN.md`, "Formats" |
| I39 | 54 | Flag any step that crosses a **red line** and get explicit confirmation before including it: | action | strict step (enforcement candidate) | S5.3, S5.4; S5 Post; Definitions "Red line" |
| I40 | 56 | a public or exported signature, name, or module path | fact | reference | `PLAN.md`, "Red lines" |
| I41 | 57 | a serialised shape: JSON keys, DB schema, wire format, file format, env var names | fact | reference | `PLAN.md`, "Red lines" |
| I42 | 58 | concurrency: lock order, async boundaries, where side effects sit relative to awaits | fact | reference | `PLAN.md`, "Red lines" |
| I43 | 59 | the error contract: what is thrown or returned, and when | fact | reference | `PLAN.md`, "Red lines" |
| I44 | 60 | a symbol whose callers you haven't fully mapped (grep first; dynamic calls and external packages won't show up) | fact | reference | `PLAN.md`, "Red lines" |
| I45 | 64 | For each step: | action | strict step | S6 Pre; S6 Next rows 2 and 3 |
| I46 | 66 | State the operation: "Extract Function: lines 67-89 of `processOrder` into `calculateDiscount`". | action | strict step | S6.1; the example in `PLAN.md`, "Formats" |
| I47 | 67 | Apply exactly that change. | action | strict step | S6.3 |
| I48 | 68 | Run the fast static check first if the project has one (typecheck, linter, compile), then the tests. | action | strict step | S6.4; Definitions "Step check", "Gate" |
| I49 | 68 | Show the command and the result. | action | strict step | S6.5 |
| I50 | 69 | **Green**: commit with the technique as an imperative subject (`Extract calculateDiscount from processOrder`) and the reason in the body, as `branching` sets out; | action | strict step | S6.6; the example in `PLAN.md`, "Formats" |
| I51 | 69 | the subject carries no `refactor:` prefix. | constraint | strict step (enforcement candidate) | S6 Constraints; `PLAN.md`, "Formats" |
| I52 | 69 | Move to the next step. | action | strict step | S6 Next rows 2 and 3 |
| I53 | 70 | **Red**: revert the step (`git checkout -- .` or undo the edit). | action | strict step | S6.7 |
| I54 | 70 | Say which test failed and why. | action | strict step | S6.8 |
| I55 | 70 | Split the step smaller or reconsider it. | action | strict step | S6.9 |
| I56 | 70 | Do not proceed until the tree is green. | constraint | strict step | S6 Constraints; S6 Post |
| I57 | 72 | Re-read a file before editing it if you haven't looked at it in a while; in long sessions the code may have moved under you. | action | strict step | S6.2 |
| I58 | 76 | Run the **full** test suite once more at the end, plus the typecheck/lint, even if every step was green (steps may have used a subset). | action | strict step | S7.1; Definitions "Gate", "Step check" |
| I59 | 77 | Tests should pass **without having been modified**. | constraint | strict step (enforcement candidate) | S7.2; DONE |
| I60 | 77 | If you had to change a test to get green, you changed behaviour: call it out. | condition | strict step | S7.2; DONE |
| I61 | 78 | Summarise: each operation applied, files touched, what got shorter or simpler. | action | strict step | DONE |
| I62 | 78 | Then list what you deliberately did *not* touch (remaining smells, bugs noticed, follow-on ideas) so the user can open tickets for them. | action | strict step | DONE; Definitions "Follow-up" |
| I63 | 82-83 | Smell to named technique, and the full catalogue: [`TECHNIQUES.md`](../TECHNIQUES.md). (The link target is written from this folder.) | fact | reference | `TECHNIQUES.md`; the pointer is in S4.2 |
| I64 | 87 | Code that works and nobody needs to change: no benefit, only risk. | condition | reference | `WHEN-NOT.md` row 1; S1.1; S1 Next row 1 |
| I65 | 88 | Code about to be deleted or rewritten. | condition | reference | `WHEN-NOT.md` row 2; S1.1 |
| I66 | 89 | No tests and no way to add them, and the user won't accept manual verification. | condition | reference | `WHEN-NOT.md` row 3; S2 Next, "Anything else" |
| I67 | 90 | A deadline the user cares about more than this cleanup: note the debt and stop. | condition | reference | `WHEN-NOT.md` row 4; S1.1 |
| I68 | 91 | Inside a `ship` run, a cleanup that spans modules or needs new tests: write a ticket instead of refactoring in the verify stage. | condition | reference | `WHEN-NOT.md` row 5; S1.1 names `ship` |
| I69 | 95 | Credits: distilled from Martin Fowler's *Refactoring* via three MIT-licensed skills (the paragraph, with its three links). | fact | reference | `CREDITS.md`, copied whole; no step points at it |
| I70 | 14, 23, 25, 32, 44, 62, 74, 80, 85, 93 | The section headings. | noise | delete | none: the step headings S1 to S7 replace them |
| I71 | implicit | Decide whether a test covers the target. | action | definition | Definitions "Covered"; S1 Next rows 2 and 3 |
| I72 | implicit | Run the new characterization tests, and commit them before the first change to the target. | action | strict step | S2.4, S2.5 |
| I73 | implicit | Record the commit before the first Operation, to tell at the end which test files changed. | action | strict step | S3.3; Definitions "Base"; S7.2 |
| I74 | implicit | Check the "When not to refactor" conditions before the work starts. | action | strict step | S1.1 |
| I75 | implicit | Confirm that the tree is clean before each Operation, so that an undo discards that Operation's edit only. | action | strict step | S6 Pre |

Scripts (S6): none. Each deterministic action is one existing command (`git status
--porcelain`, `git stash push`, `git rev-parse HEAD`, `git checkout -- .`, `git diff
--stat`), and the Gate is the project's own command.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I9 and I20 (no edit of `target` before a Green Gate), I10 (a Red result is undone, never
corrected), I39 (no Red-line Operation without the user's yes), I51 (no `refactor:` prefix:
a commit-message hook can check it), I59 (no test file changed since Base: a diff can check
it).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I8 | R6: "reviewed in a minute" is not testable | What bounds the size of one step? | (a) one Technique in one place, held by one commit that `git revert` undoes alone; (b) a cap on changed lines; (c) keep the phrase as a loose criterion | (a) |
| M2 | I7, I35, I45 | R4: "step" names a stage of the process and also one refactoring; "operation" and "technique" overlap | Which terms? | (a) "Operation" is one refactoring, "Technique" is its catalogue name, "step" is S1 to S7 only; (b) keep "step" for both | (a) |
| M3 | I9, I18, I20, I48, I58 | R4 and R5: "gate", "suite", "the tests", "full test suite", "green", "red" | One check or two, and what is green? | (a) two terms: "Gate" (full) and "Step check" (static check, then the tests of the changed code); Red is a command that exits non-zero; (b) one term: always the full Gate | (a) **repo**: I58, "steps may have used a subset" |
| M4 | I10, I55 | R9: the revert-and-retry loop has no maximum | How many reverts? | (a) 3 for one Operation of the stated plan, its replacements included; (b) 1; (c) 3 in the whole run | (a) |
| M5 | I55 | R6: "reconsider it" | What may follow a reverted step? | (a) smaller Operations, or drop it and record a Follow-up; (b) smaller Operations only | (a) |
| M6 | I53 | two ways to revert, and `git checkout -- .` leaves the files that the step created | Which one? | (a) `git checkout -- .`, and delete each file the Operation created; (b) `git checkout -- .` alone; (c) `git stash` | (a) |
| M7 | I5, I6 against I39 to I44 | conflict: a public contract "stays identical" (else stop and ask), yet a red-line step may enter the plan after a confirmation | Which one wins? | (a) a Red line is the plan-time form of "ask": once confirmed it proceeds; any other change of Behaviour is a STOP; (b) every change of Behaviour is a STOP, Red lines included | (a) |
| M8 | I39 | no "otherwise" branch | What if the user does not confirm a red-line step? | (a) leave it out of the plan and record a Follow-up; (b) STOP | (a) |
| M9 | I14 | R6: "respect", "in the area" | Which ADRs, and what is forbidden? | (a) read each ADR that names a file in `target`; no Operation may contradict one; (b) as (a), but a contradiction is a Red line that the user may confirm; (c) STOP on a contradiction | (a) |
| M10 | I22 | R5: "has no tests" has no test | When does the target have no tests? | (a) when no test calls `target` through its public interface, which includes a project with no test command; (b) only when the project has no test command | (a) |
| M11 | I23, I66 | a choice between two branches with no rule | Who chooses between characterization tests and manual verification? | (a) tests first; ask for manual verification only when the tests cannot be written; a refusal is a STOP; (b) ask the user each time | (a) **repo**: I66, "no way to add them, and the user won't accept manual verification" |
| M12 | I23 | no "otherwise" branch | Under manual verification, what gates an Operation? | (a) the static check alone, and the report says that verification was manual; (b) the user checks after each Operation; (c) STOP | (a) |
| M13 | I25 | two actions ("commit or stash"), and "unrelated" has no test | What happens to uncommitted changes? | (a) stash each change outside `target`, commit each change in `target` by name; (b) stash all of them; (c) ask the user | (a) **repo**: `branching`, a checkout carries other people's uncommitted work |
| M14 | I25 | no end state | What happens to the stash at the end? | (a) it stays, and the report names it; (b) `git stash pop` after S7 | (a) |
| M15 | I34 | no "otherwise" branch | What if there is no smell, or the user picks nothing? | (a) STOP; (b) DONE with an empty report | (a) |
| M16 | I44 | R6: "fully mapped" | When are the callers mapped? | (a) when a grep lists every call site, and no dynamic call or external package can reach the symbol; (b) never for an exported symbol | (a), worded in `PLAN.md` |
| M17 | I57 | R6: "in a while" | When is a file read again? | (a) before each Operation that edits it; (b) after a fixed number of tool calls; (c) when a command changed it | (a) |
| M18 | I59, I60 against I6 | conflict: a changed test "changed behaviour" (I6: stop and ask), yet I60 only says "call it out" | Is a changed test a STOP? | (a) no: finish, and the report names each changed test file as a change of Behaviour; (b) STOP in S7; (c) forbid test edits in S6 | (a) |
| M19 | I58 | no "otherwise" branch | What if the last Gate is Red? | (a) STOP with the failing command; (b) revert commits until it is Green | (a) **repo**: I10, "never fix forward" |
| M20 | I12 | R5: "note" has no place | Where are they noted? | (a) a Follow-up list, reported at DONE and at STOP; (b) tickets | (a) **repo**: I62 |
| M21 | I64 to I68 | conditions with no stated action (I64 to I66), and no point where they are checked | When are they checked, and what follows? | (a) in S1 before a file is read; a hit is a STOP, after the row's own action (note the debt, write a ticket); (b) warn and continue | (a) |
| M22 | I17 | R5: "every file you intend to change" is not known before the plan | What is read at the baseline? | (a) every file in `target`; S6 reads again each file an Operation edits; (b) read after the plan | (a) |
| M23 | I16 | a copied rule: the list of `design` terms | Keep the list? | (a) cite `design` and drop the list; (b) keep the list | (a) **repo**: `skills/README.md`, "a rule is cited, never copied" |
| M24 | I72 | no "otherwise" branch | What if a new characterization test is Red? | (a) STOP; (b) correct the test, at most 3 times, never the code | (a) |
| M25 | I53, I75 | acceptance checklist: a destructive action needs a confirmation step | Does the undo in S6.7 need the user's yes? | (a) no: S6 Pre proves a clean tree, so the undo discards that Operation's edit only; (b) ask the user before each undo | (a) |
| M26 | I28 to I33 | R6: "real duplication", "prevents understanding" are judgments | Strict or loose? | (a) S4 is a loose step: goal (a ranked list), criteria (`SMELLS.md`, Rank), output (Rank, location, Technique); (b) thresholds for each Rank | (a) |

## Compact pass

- `WHEN-NOT.md` is folded back into S1.1 and deleted; its row 3 (no tests, no manual verification) is the STOP of S2.
- `PLAN.md` is folded back and deleted: red lines in S5.3, the plan line in S5.5, the Operation example in S6.1, the commit subject in S6.5. The example plan keeps one line of three.
- Deleted terms, written out where used: "Technique", "Step check" (S6.4), "Red" and "Green" (exit codes), "Covered" (S1 Next), "Rank" (S4.2), "Red line" (S5.3), "Base" (S3.3).
- The 3 undos for one planned Operation stay written in S6 Next, because S6 itself repeats once for each Operation.
- Sub-step numbers above are those of the long version.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- `git checkout -- .` keeps staged edits: `git restore --source=HEAD --staged --worktree :/`
- no tests at all ended in STOP before S2
- STOP did not report the stash
- the Gate did not run again after the stash
- a plain "clean this up" could end in STOP
