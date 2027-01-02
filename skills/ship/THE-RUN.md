# The run after the last gate

Reached from `ship` (G12 or S2) once the Acceptance tests are red and approved: the
implement, verify, document, report and finish Stages. Slug, Stage, Ship log, Tick, Ruling,
Stop condition, Acceptance test and Check are defined in [`SKILL.md`](SKILL.md). The
constraints of S1 and S2 hold here: a question becomes a Ruling, and only a Stop condition
stops the run.

## Definitions
- "Plan defect": an error in the spec or in a ticket that leaves one path forward which the spec, the tickets or the code support. With no such path, it is Stop condition 4.
- "Detail": a thing that the spec left open: an exact message, a field name, the shape of a fixture, the order of two steps.
- "Blocking finding": a Standards, Spec or security finding that would affect a person who uses the software.
- "Pass": one run of R7, R8 and R9.
- "Document": the README, `docs/`, the CHANGELOG, the API reference, the CLI help, a config example, or a comment that describes the old behaviour.

## Hardening

Acceptance tests are soft on Detail and hard on outcome. From the acceptance Gate to DONE:
- If the implementation settles a Detail, update the Acceptance test to match.
- You MUST NOT loosen an assertion because the code works: that turns the frame into a tautology.
- You MUST log a Ruling for each change to an Acceptance test: `Ruling: acceptance 03 now expects net not gross - spec said "amount", chose net - cost if wrong: one column`.
- You MUST NOT edit an Acceptance test without that Ruling. It is the one forbidden move.

## Steps

### R1. Take the next ticket
- Pre: The Ship log has `[x] acceptance`.
- Do:
  1. If `implement` is not loaded in this session, load it with `skill_view`. It keeps each `Status:` line current.
  2. Take the lowest-numbered ticket on the frontier (`issues`).
  3. Run the ticket's Acceptance tests.
- Constraints (they hold from R1 to R6):
  - You MUST NOT run R1 more times than the folder has tickets, plus one.
  - You MUST NOT refactor. Refactoring waits for R9.
  - You MUST follow Hardening for each change to an Acceptance test.
  - If you find a Plan defect, you MUST decide, log a Ruling and continue.
- Post: One ticket is taken, or every ticket is `Status: done`.
- Next:
  | Result | Go to |
  |---|---|
  | Every ticket is `Status: done` | R6 |
  | The ticket's Acceptance tests are green | R5 |
  | The ticket is bigger than a surgical edit (`implement`) | R2 |
  | The ticket is perf-scoped | R3 |
  | The ticket is a surgical edit, and its Acceptance tests are red | R4 |
  | Anything else | STOP |

### R2. Delegate the ticket
- Pre: The ticket is bigger than a surgical edit.
- Do:
  1. Hand the ticket to `delegate`, one ticket for each brief.
  2. Put in the brief: the ticket file, `spec.md`, and `CONTEXT.md` when it exists.
  3. Name the ticket's Acceptance tests as the brief's acceptance command.
  4. If the ticket is not perf-scoped, tell the receiver to load `tdd`.
  5. If the ticket is perf-scoped, tell the receiver to load `perf`.
- Constraints: You MUST NOT add a delegation rule. `delegate` owns them, and its card asks the user (Stop condition 3).
- Post: The ticket's Acceptance tests are green in this checkout.
- Next: Post is true → R5. Anything else → STOP.

### R3. Work a perf-scoped ticket
- Pre: The ticket is perf-scoped and is a surgical edit.
- Do:
  1. Load `perf` with `skill_view`.
  2. Work the ticket with `perf` as the inner loop, in place of `tdd`.
- Constraints: `perf` binds the loop: baseline before code, budget from the spec, one change for each measurement.
- Post: The ticket's Acceptance tests are green.
- Next: Post is true → R5. Anything else → STOP.

### R4. Work the ticket red to green
- Pre: The ticket's Acceptance tests are red.
- Do:
  1. If `tdd` is not loaded in this session, load it with `skill_view`.
  2. Take the first unit-level behaviour that the Acceptance tests need next.
  3. Write the failing unit test for it.
  4. Run the unit test and see it fail.
  5. Write the minimum code.
  6. Run the unit test and see it pass.
  7. Commit.
  8. If a test stays red and you cannot state the cause from its output, load `diagnose`.
  9. If the ticket's Acceptance tests are red, repeat from sub-step 2.
- Constraints:
  - You MUST NOT do sub-steps 2 to 7 more than 20 times for one ticket.
  - You MUST NOT guess at the cause of a red test.
- Post: The ticket's Acceptance tests are green.
- Next: Post is true → R5. Anything else → STOP.

### R5. Close the ticket
- Pre: The ticket's Acceptance tests are green.
- Do:
  1. Mark each acceptance criterion of the ticket `[x]` in the ticket file.
  2. Set the ticket's `Status:` line to `done`.
- Constraints: You MUST NOT set `done` while an Acceptance test of the ticket is red.
- Post: `grep -c '^Status: done' <ticket file>` prints 1.
- Next: Post is true → R1. Anything else → STOP.

### R6. Tick implement
- Pre: Every ticket is `Status: done`.
- Do:
  1. Tick implement.
- Post: `grep -L '^Status: done' docs/issues/<Slug>/[0-9]*.md` prints nothing, and the Ship log has `[x] implement`.
- Next: Post is true → R7. Anything else → STOP.

### R7. Run the Check
- Pre: The Ship log has `[x] implement`.
- Do:
  1. Load `verify` with `skill_view`.
  2. Run the Check: typecheck, lint, test suite, build.
  3. If the Check fails, correct the failure and run the Check again.
  4. If you cannot state the cause of a failure from its output, load `diagnose`.
- Constraints:
  - You MUST hold to `verify` from here to DONE.
  - You MUST NOT do sub-step 3 more than 3 times in one Pass.
- Post: The Check exits 0 in this session, and you read its output (`verify`).
- Next: Post is true → R8. Anything else → STOP.

### R8. Walk the criteria
- Pre: R7 Post is true.
- Do:
  1. Take each acceptance criterion and each user story of the spec, one at a time.
  2. Demonstrate it against the running code.
  3. If you demonstrated it, mark it `[x]` in its ticket file.
  4. If you cannot demonstrate it, it is not met: record it as a Spec finding for R9.
- Post: Each criterion is marked `[x]` or is recorded as a Spec finding.
- Next: Post is true → R9. Anything else → STOP.

### R9. Audit the branch and fix the findings
- Pre: R8 Post is true.
- Do:
  1. Load `audit` with `skill_view`, against the branch's merge base. It runs `threats` as its third axis.
  2. For each Blocking finding, reproduce it with a failing test.
  3. Make that test pass.
  4. If you fixed a finding, run the Check again.
  5. If a cleanup touches one module and needs no new test, make it here (`refactor` for the steps).
  6. If a cleanup is larger, write a new ticket for it.
  7. If you wrote a new ticket, list it under Left for later.
  8. If you decline a finding, log a Ruling.
  9. List each finding that is not Blocking (minor polish) for the report. Do not fix it.
- Post: Each finding is fixed, ticketed, ruled or listed, and the Check exits 0.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and this Pass made no fix | R10 |
  | This Pass made a fix, and fewer than 5 Passes have run | R7 |
  | Anything else | STOP |

### R10. Tick verify
- Pre: A Pass made no fix.
- Do:
  1. Tick verify.
  2. Write the commands and their results beside the Tick: `tests 84/84, tsc clean, build ok`.
- Post: The Ship log has `[x] verify` with the commands and the results.
- Next: Post is true → R11. Anything else → STOP.

### R11. Update the documents
- Pre: The Ship log has `[x] verify`.
- Do:
  1. Update each Document that the change made stale or incomplete.
  2. Add documentation for each thing that a user must know to use the feature.
  3. Load `domain` with `skill_view`.
  4. Write each term that the work introduced into `CONTEXT.md` (`domain`).
  5. Write an ADR for each decision that met the three ADR tests (`domain`).
  6. Load `docs` with `skill_view`.
  7. Route each outcome to its home (`docs`). The `docs/log/` entry is the durable record of the work.
  8. Commit the result as `docs: <what changed>` (`branching`).
  9. Tick document.
- Post: `git log --format=%s` shows a `docs:` commit on the branch, and the Ship log has `[x] document`.
- Next: Post is true → R12. Anything else → STOP.

### R12. Write the report
- Pre: The Ship log has `[x] document`, or the user ended the run after a STOP.
- Do:
  1. Load `report` with `skill_view`.
  2. If the Ship log has `[x] document`, write a change summary for the person who asked for the feature.
  3. If the run stopped short (a blocker), write a progress report instead.
  4. Save the report to `docs/issues/<Slug>/report.md`, with a link to the `docs/log/` entry.
  5. If you wrote a change summary, set the `Status:` line of `spec.md` to `done`.
  6. If you wrote a change summary, Tick report.
  7. If you wrote a change summary, commit.
- Constraints: You MUST NOT delete or move an issue folder (`issues`).
- Post: `test -s docs/issues/<Slug>/report.md` exits 0.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, the Ship log has `[x] report`, and `git status --short docs/issues/<Slug>` prints nothing | R13 |
  | Post is true, and the report is a progress report | DONE |
  | Anything else | STOP |

### R13. Show the finish menu
- Pre: The Ship log has `[x] report`.
- Do:
  1. Run the Check on the final tree.
  2. Show the user exactly the menu below, then wait.
- Post: The Check exits 0 in this session, and the user chose 1, 2 or 3.
- Next: Post is true → R14. Anything else → STOP.

```
Shipped <feature> on feature/<slug>: N commits, all checks green, report at docs/issues/<slug>/report.md.

1. Merge into <base> locally
2. Push and open a pull request
3. Leave the branch as it is
```

### R14. Carry out the choice
- Pre: The user chose 1, 2 or 3 in R13.
- Do:
  1. If the choice is 1, merge as `branching` says: `--no-ff`, with a summary message.
  2. If the choice is 1, run the Check on the merged result before you delete the branch.
  3. If the choice is 2, push the branch.
  4. If the choice is 2, open a pull request by the repository's conventions.
  5. If the choice is 2, report the URL of the pull request.
  6. If the choice is 3, leave the branch as it is.
  7. Tick finish.
- Constraints: You MUST NOT delete the branch while the Check fails on the merged result.
- Post: The choice is carried out, and the Ship log has `[x] finish`.
- Next: Post is true → DONE. Anything else → STOP.
