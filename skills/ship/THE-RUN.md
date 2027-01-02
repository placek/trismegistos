# The run after the last gate

Reached from `ship` G12 or S2, once the Acceptance tests are red and approved: implement,
verify, document, report, finish. [`SKILL.md`](SKILL.md) defines the terms, and the rules of S1
and S2 hold: a question becomes a Ruling, and only a Stop condition stops the run.

## Hardening

Acceptance tests are soft on detail and hard on outcome, from the acceptance Gate to DONE.

- When the work settles a detail the spec left open, update the test to match: an exact message, a field name, the shape of a fixture, the order of two steps.
- MUST NOT loosen an assertion because the code works: that turns the frame into a tautology.
- MUST log a Ruling for each change to an Acceptance test: `Ruling: acceptance 03 now expects net not gross - spec said "amount", chose net - cost if wrong: one column`. A silent edit is the one forbidden move.

### R1. Take the next ticket
1. Load `implement` (`skill_view`). It keeps each `Status:` line current.
2. Take the ticket a stopped run left `in-progress`. Without one, take the lowest-numbered on the frontier (`issues`).
3. Run its Acceptance tests.
- Post: one ticket is taken, or every ticket is `done`.
- Next: every ticket is `done` → R6.
- Next: its Acceptance tests are green → R5.
- Next: it is bigger than a surgical edit (`delegate`) → R2.
- Next: it is perf-scoped → R3.
- Next: its Acceptance tests are red → R4.

From R1 to R6:
- MUST NOT refactor: that waits for R9.
- A defect in the spec or a ticket is a Ruling when the spec, the tickets or the code support one path forward. With no such path it is Stop condition 4.

### R2. Delegate the ticket
1. Hand the ticket to `delegate`, one ticket per brief.
2. Put in the brief: the ticket file, `spec.md`, and `CONTEXT.md` if it exists.
3. Give the ticket's Acceptance tests as the acceptance command.
4. Tell the receiver to load `tdd`, or `perf` for a perf-scoped ticket.
- MUST NOT add a delegation rule: `delegate` owns them, and its card asks the user.
- Post: the ticket's Acceptance tests are green in this checkout.
- Next: R5.

### R3. Work a perf-scoped ticket
1. Load `perf` (`skill_view`): it replaces `tdd` as the inner loop.
2. Work the ticket by it: baseline before code, budget from the spec, one change per measurement.
- Post: the ticket's Acceptance tests are green.
- Next: R5.

### R4. Work the ticket red to green
1. If `tdd` is not loaded, load it (`skill_view`).
2. Take the first unit-level behaviour that the Acceptance tests need next.
3. Write its failing unit test and see it fail.
4. Write the minimum code, see the test pass, and commit.
5. If a test stays red and its output does not show the cause, load `diagnose`. MUST NOT guess.
6. Repeat from 2 until the ticket's Acceptance tests are green, at most 20 times per ticket.
- Post: the ticket's Acceptance tests are green.

### R5. Close the ticket
1. Mark each acceptance criterion that a run in this session proves `[x]` in the ticket file. R8 settles the others.
2. Set its `Status:` line to `done`, never while one of its Acceptance tests is red.
- Post: `grep -c '^Status: done' <ticket file>` prints 1.
- Next: R1, at most once per ticket.

### R6. Tick implement
1. Tick implement.
- Post: `grep -L '^Status: done' docs/issues/<slug>/[0-9]*.md` prints nothing, and the Ship log has `[x] implement`.

### R7. Run the Check
1. Load `verify` (`skill_view`) and hold to it until DONE.
2. Run the Check: typecheck, lint, test suite, build.
3. Correct a failure and run the Check again. If its output does not show the cause, load `diagnose`.
- Post: the Check exits 0 in this session, and you read its output.

### R8. Walk the criteria
1. Demonstrate each acceptance criterion and user story of the spec against the running code, one by one.
2. Mark each one you demonstrated `[x]` in its ticket file.
3. One you cannot demonstrate is not met: set its box to `[ ]`, and record it as a Spec finding for R9.
- Post: each criterion is marked or recorded.

### R9. Audit the branch and fix the findings
1. Load `audit` (`skill_view`) against the branch's merge base. It runs `threats` as its third axis.
2. Take each Standards, Spec or security finding that would affect a person using the software.
3. Reproduce it with a failing test, make the test pass, and run the Check again.
4. Make a cleanup that touches one module and needs no new test here (`refactor`).
5. Write a new ticket for a larger one, and list it under Left for later.
6. Log a Ruling for each finding you decline.
7. List minor polish for the report. Do not fix it.
- Post: each finding is fixed, ticketed, ruled or listed, and the Check exits 0.
- Next: R7 to R9 have run 5 times and this pass made a fix → STOP.
- Next: this pass made a fix → R7.

### R10. Tick verify
1. Tick verify, with the commands and results beside it: `tests 84/84, tsc clean, build ok`.
- Post: the Ship log has `[x] verify` with the results.

### R11. Update the docs
1. Update each doc the change made stale or incomplete.
   Check the README, `docs/`, CHANGELOG, API reference, CLI help, config examples, and comments on the old behaviour.
2. Add docs for what a user must know to use the feature.
3. Load `domain` (`skill_view`) and write each new term into `CONTEXT.md`.
4. Write an ADR for each decision that met its three ADR tests.
5. Load `docs` (`skill_view`) and route each outcome to its home. The `docs/log/` entry is the durable record of the work.
6. Commit as `docs: <what changed>`, then tick document.
- Post: the branch has a `docs:` commit, and the Ship log has `[x] document`.

### R12. Write the report
- Pre: document is ticked, or the user ended the run after a STOP.
1. Load `report` (`skill_view`) and write a change summary for the person who asked for the feature.
2. If the run stopped short at a blocker, write a progress report instead.
3. Save it as `docs/issues/<slug>/report.md`, with a link to the `docs/log/` entry.
4. For a change summary, set the `Status:` of `spec.md` to `done`, tick report, and commit.
- MUST NOT delete or move an issue folder (`issues`).
- Post: `report.md` exists. For a change summary, report is ticked and `git status --short docs/issues/<slug>` prints nothing.
- Next: Post is true, and it is a progress report → DONE.

### R13. Show the finish menu
1. Run the Check on the final tree.
2. If it exits 0, show the user exactly this, then wait:

```
Shipped <feature> on feature/<slug>: N commits, all checks green, report at docs/issues/<slug>/report.md.

1. Merge into <base> locally
2. Push and open a pull request
3. Leave the branch as it is
```

- Post: the Check exits 0 in this session, and the user chose 1, 2 or 3.

### R14. Carry out the choice
1. Tick finish and commit it, so that the merge or push carries it. If the choice then fails, untick it, commit, and STOP.
2. For 1, merge as `branching` says: `--no-ff`, with a summary message.
3. Run the Check on the merged result. Delete the branch only if it exits 0.
4. For 2, push, open a pull request by the repository's conventions, and report its URL.
5. For 3, leave the branch as it is.
- Post: the choice is carried out, the Check exits 0 on a merged result, and the Ship log has `[x] finish`.
