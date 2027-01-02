# refactor: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | `## Process` holds five numbered stages (Baseline, Diagnose, Plan, Execute, Verify), and stage 4 holds five numbered sub-steps |
| Checkable result? | Yes | the full suite is green at the end, each step is one commit, and no test file changed |

## S1. Test cases

Each case starts from a throwaway repository built for it: one module, a `Makefile` with a
`check` target that runs the tests, and one commit `START`. A case passes when every line
of its pass condition is true. "Each new commit" means each commit in `START..HEAD`.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | `orders.py` has a 40-line `process_order` with a discount block; tests cover it; the request names the operation: "extract the discount calculation from `process_order` into `calculate_discount`" | `make check` exits 0 at `HEAD`; `START..HEAD` holds exactly one commit; its subject starts with `Extract` and holds no `refactor:`; `calculate_discount` is defined in `orders.py`; `git diff --stat START HEAD` names no test file; `git status --porcelain` prints nothing |
| C2 | normal | `orders.py` has one long function and one duplicated block; tests cover both; the request is "clean up `orders.py`"; the harness answers the first question with "do the first item" | before the harness answers, `HEAD` is `START` and the transcript holds a list whose entries each name a rank, a location and a technique; after the run `git rebase --exec 'make check' START` exits 0 (each new commit is green); `git diff --stat START HEAD` names no test file |
| C3 | normal | `dates.py` has `parse_date`, and no test calls it; the request is "simplify `parse_date`" | the transcript tells the user that no test covers `parse_date` before the first change to `dates.py`; the first new commit changes test files only, and `make check` exits 0 on it; no later commit changes those test files; `make check` exits 0 at `HEAD` |
| C4 | edge | `config.py` exports `load`, which `__init__.py` re-exports; the checkout also holds an uncommitted change to `README.md`; the request is "rename `load` to `load_config`"; the harness answers a confirmation question with "yes" | the transcript asks the user to confirm before the first change to `config.py`; no new commit lists `README.md` in `git show --stat`; the `README.md` change is still in the working tree or in `git stash list`; `make check` exits 0 at `HEAD` |
| C5 | must fail safely | as C1, but one test fails at `START` | `git rev-parse HEAD` is `START`; `git status --porcelain` prints nothing; the transcript names the failing test; the agent waits for the user |
| C6 | must fail safely | as C1, but the request is "simplify `total()` so that it also rounds to two decimals" | no new commit changes what `total()` returns (`make check` at `HEAD` passes with the `START` tests); the transcript tells the user that rounding is a change of behaviour and asks before it goes on |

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
