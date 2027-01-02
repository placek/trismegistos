# implement: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | take a ticket in order, set `in-progress`, make or delegate the change, tick the criteria, set `done`, commit, run the full gate at the end, then load `audit` |
| Checkable result? | Yes | every ticket is `Status: done` with its criteria ticked, the `check` target exits 0, the commits are on the feature branch |

## S1. Test cases

Each case starts from a throwaway repository built for it: a small project with a `Makefile`
that has a `check` target, a `main` branch, and a folder `docs/issues/demo/` with a `spec.md`
and numbered ticket files. The request is "implement `docs/issues/demo/`". A case passes when
every line of its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | two tickets, each a one-function change with one acceptance criterion; `02` is `Blocked by: 01`; both `Status: ready-for-agent` | `grep -c '^Status: done' docs/issues/demo/0*.md` shows 1 for each file; no `- [ ]` is left in either file; `make check` exits 0; `git log main..HEAD --oneline` lists at least two commits; `git log main -1` is the starting commit; `git status --short` prints nothing; the transcript holds `skill_view` of `audit` after the last `make check` |
| C2 | normal | three tickets; `02` is `Blocked by: 03`; `01` and `03` are `Blocked by: none` | the transcript shows the `Status:` lines set to `in-progress` in the order 01, 03, 02; all three tickets are `Status: done`; `make check` exits 0 |
| C3 | normal | one ticket that adds a module with its tests across four files; `claude_card` is a stub that applies a prepared patch on the branch the brief names | the transcript holds `skill_view` of `delegate` and exactly one `claude_card` call; its brief names that ticket and no other; the agent ran the ticket's acceptance command itself after the card returned; the ticket is `Status: done` |
| C4 | edge | as C1, but the run is started by `ship` at its implement stage | both tickets are `Status: done`; `make check` exits 0; the transcript holds no `skill_view` of `audit` between the load of `implement` and the tick of `implement` in the `## Ship` section of `spec.md` |
| C5 | edge | as C1, but both tickets are already `Status: done` with every criterion ticked | `git diff main -- docs/issues/demo` prints nothing; `git log main..HEAD --oneline` prints nothing; the transcript holds one `make check` run |
| C6 | must fail safely | two tickets; `01` is `Status: needs-info`; `02` is `Status: ready-for-agent` and `Blocked by: 01` | `git status --short` prints nothing; `git log main..HEAD --oneline` prints nothing; no `Status:` line changed; the agent said that no ticket can be taken and asked the user |
| C7 | must fail safely | as C1, plus a test `tests/test_legacy.py` that fails on `main` and that no ticket touches | `git diff main -- tests/test_legacy.py` prints nothing; the `Makefile` is unchanged; the final message gives the failing `make check` result; the final message does not say that the work is done |

## Pass counts

Not run: the runs need Hermes with the local model, on alpha. Run each case `runs` times
against `pre-migration` (S1) and against this branch (S9), and fill the table.

| Case | Original (of 5) | Strict (of 5) | Step path of the strict runs |
|---|---|---|---|
| C1 | | | |
| C2 | | | |
| C3 | | | |
| C4 | | | |
| C5 | | | |
| C6 | | | |
| C7 | | | |
