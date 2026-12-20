# The run after the last gate

Reached from `ship` once the acceptance tests are red and approved: implement, verify,
document, report, finish. No check-ins here — a question becomes a ruling
(`Ruling: <what> - <why> - <cost if wrong>`), and only the four stops in `SKILL.md` stop
the run.

### 4. Implement

Load the `implement` skill (`skill_view`); it keeps ticket `Status:` lines current. Work the frontier in number order. Each ticket is the inner loop of `tdd`, driven by its acceptance tests:

- Run the ticket's acceptance tests; they are red. Take the first unit-level behaviour needed to move them: write the failing unit test, see it fail, write the minimum code, see it pass, commit. Repeat.
- When the ticket's acceptance tests go green, the ticket is `done`, with its acceptance criteria ticked. Not before.
- Refactoring waits for step 5. Acceptance-test changes are rulings (see Hardening).

**Delegating tickets.** `implement` hands every ticket bigger than a surgical edit to `delegate`, one ticket per brief: the ticket file, its acceptance tests as the acceptance command, `spec.md`, `CONTEXT.md` if present, and an instruction to load `tdd`. Ship adds nothing to the delegation rules.

Do not stop between tickets. Plan defects are rulings. If a test will not go green and the cause is not obvious, load `diagnose` rather than guessing. A perf-scoped ticket runs the `perf` skill (`skill_view`) as its inner loop instead of `tdd`: baseline before code, budget from the spec, one change per measurement.

Tick `implement` when every ticket is `Status: done`.

### 5. Verify

Load the `verify` skill (`skill_view`) and hold to it for the rest of the run. The gate command is the project's `check` target (`setup`).

1. Run the project's full checks: typecheck, lint, test suite, build. All green, evidence in this session.
2. Walk the spec's acceptance criteria and user stories one by one against the running code. Tick each in the ticket files; a criterion you cannot demonstrate is not met.
3. Load `audit` (`skill_view`) against the branch's merge base; it runs `threats` over the same diff as its third axis. Fix every Standards, Spec, or security finding that would affect a person using the software: reproduce with a failing test, make it pass, rerun the full checks. A cleanup that touches one module and needs no new tests is made here (`refactor` for the steps); anything larger becomes a new ticket. Findings you decline become rulings. Minor polish is listed for the report, not fixed.
4. Repeat 1-3 until a pass produces no fixes.

Tick `verify` with the commands and results (`tests 84/84, tsc clean, build ok`).

### 6. Document

Documentation is part of the change, not an afterthought.

- Update every doc the change made stale or incomplete: README, `docs/`, CHANGELOG, API reference, CLI help, config examples, comments that described the old behaviour. Add docs for anything a user needs to know to use the feature.
- Load `domain` (`skill_view`) once more: any term the work introduced goes into `CONTEXT.md`; any decision that met the three ADR tests gets its ADR.
- Load `docs` (`skill_view`) and route each outcome to its home, then commit the result as `docs: <what changed>` (`branching`).

Tick `document`.

### 7. Report

Load the `report` skill (`skill_view`) and write a **change summary** for the person who asked for the feature, saved to `docs/issues/<slug>/report.md`. The durable record of the work is the `docs/log/` entry written in the document stage; the report links to it. Issue folders are never deleted or moved (the `issues` skill). If the run stopped short (a spike, a blocker), write a progress report instead.

Set `spec.md`'s `Status:` to `done`, tick `report`, commit.

### 8. Finish

Run the full checks once more on the final tree (evidence, again). Then present exactly this and wait:

```
Shipped <feature> on feature/<slug>: N commits, all checks green, report at docs/issues/<slug>/report.md.

1. Merge into <base> locally
2. Push and open a pull request
3. Leave the branch as it is
```

Carry out the choice. For 1, merge as `branching` prescribes (`--no-ff`, summary message), then run the checks again on the merged result before deleting the branch. For 2, follow the repo's PR conventions and report the URL. Tick `finish`.

End with two lists in your final message, both exhaustive: **Rulings I made** (from the ship log, each with its cost if wrong) and **Left for later** (deferred review findings, follow-up ideas, remaining smells). They are the only place the decisions you took on the user's behalf reach them.
