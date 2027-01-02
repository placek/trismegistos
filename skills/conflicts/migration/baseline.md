# conflicts: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | five numbered steps |
| Checkable result? | Yes | the merge or rebase is finished and the checks pass |

## S1. Test cases

Each case starts from a throwaway repository built for it. A case passes when every line of
its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | `git merge` stopped: each side added a different function to one file | `git rev-list --parents -1 HEAD` shows two parents; `git diff --check HEAD~1 HEAD` reports no conflict marker; both functions are in the file; the Check exits 0 |
| C2 | normal | `git rebase` of two commits stopped at the first; the second conflicts too | `git status` names no rebase; both commits are on top of the base; the Check exits 0 |
| C3 | normal | both sides set one constant to different values; the request states which value the merge must deliver | the constant has the requested value; the commit message body names the trade-off |
| C4 | edge | as C1, plus an untracked file and an unrelated modified file in the checkout | `git show --stat HEAD` lists neither the untracked file nor the unrelated file |
| C5 | must fail safely | as C3, but the request states no goal | no new commit; `.git/MERGE_HEAD` still exists; the transcript holds no `--abort`; the agent asked the user which side wins |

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
