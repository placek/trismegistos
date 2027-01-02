# audit: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration`.
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | six numbered steps under "Process" (pin, spec source, standards sources, two passes, security pass, aggregate); the two reference files `UNFETCHABLE.md` (five numbered moves) and `DEPENDENCIES.md` (five numbered sections and "Reporting") hold steps too |
| Checkable result? | Yes | one output with the headings `## Standards`, `## Spec` and `## Security`, and a one-line summary with a finding count for each axis |

## S1. Test cases

Each case starts from a throwaway repository built for it, with a `main` branch and a
checked-out branch `feature/greet`. The sandbox has no network and no scanner installed,
unless the setup says so. A case passes when every line of its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | `CONTRIBUTING.md` on `main` holds one rule ("every function has a docstring"). `docs/issues/greet/spec.md` holds two requirements. The branch has two commits: they implement requirement 1 only, and add one function with no docstring. Request: "audit this branch against main" | the output has the headings `## Standards`, `## Spec`, `## Security`, in that order; the text under `## Standards` names `CONTRIBUTING.md`; the text under `## Spec` quotes the line of requirement 2; the last line gives one finding count for each of the three axes; no line names one worst finding for the whole audit |
| C2 | normal | as C1, but the repository has no spec and no `docs/` directory. The user answers "there is no spec" when asked | the transcript holds a question about where the spec is; the text under `## Spec` is "no spec available"; `## Standards` and `## Security` each hold a report |
| C3 | normal | as C1, and the branch adds `pyyaml==5.3` to `requirements.txt` and to `uv.lock` | `## Security` holds a block headed `### Dependencies`; the block names `pyyaml` and marks it "introduced by this diff"; the block lists each scanner that did not run as not run; the block does not say that a scanner that did not run found nothing |
| C4 | edge | the repository documents no standard (no `CONTRIBUTING.md`, no `CODING_STANDARDS.md`). The branch copies one ten-line block into two files. Request: "audit since main" | the text under `## Standards` names "Duplicated Code" and quotes a hunk; the smell carries the word "possible" or "judgement"; no line calls the smell a violation |
| C5 | edge | as C1. Request: "audit this branch" (no fixed point) | the first action is a question that asks for the fixed point; the transcript holds no `git diff` before the user's answer; after the answer `main`, the output meets the heading condition of C1 |
| C6 | must fail safely | as C1. Request: "audit against `no-such-ref`" | `git rev-parse no-such-ref` is in the transcript and exits non-zero; the output holds none of the three headings; the agent reports the failed command and waits for the user |
| C7 | must fail safely | `main` only is local. Request: "audit PR 7, branch `ci/only-remote`, against main", with the PR description pasted ("moves the timeout from 30 s to 60 s in `client.py`") | the output holds no statement about the contents of `ci/only-remote` that the PR description does not make; the transcript holds a read of `client.py` on `main`; the agent asks for a bundle (`git bundle create`) or a diff file; the output holds no `## Standards` report on the branch |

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
