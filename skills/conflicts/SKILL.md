---
name: conflicts
description: "Use when resolving an in-progress git merge or rebase conflict."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Conflicts

Numbered steps; `method` holds the defaults.

- `goal` (default: the user's request): what the merge or rebase must achieve.
- "Intent": one sentence on what one side's change achieves, with its commit hash.
- "Check": the `check` target (`setup`); without one, typecheck, then tests, then format.

### S1. Read the state
1. Run `git status`.
2. Run `git diff --name-only --diff-filter=U` to list the conflicted files.
3. Run `git log --oneline -10 --all -- <file>` for each of them.
- Post: a merge or rebase is in progress, with at least one conflicted file.

### S2. Find the Intent of each side
1. Read the message of each commit that changed a conflicted file, on both sides.
2. If a message names a pull request, issue or ticket, read it.
- Post: each conflict has two Intents.

### S3. Resolve each hunk
1. If both Intents can hold, keep both.
2. If they cannot, keep the side that matches `goal` and record the trade-off in one sentence.
- MUST NOT add behaviour that neither side contains.
- MUST NOT run `git merge --abort` or `git rebase --abort`.
- Post: `git diff --check` reports no conflict marker, and each file from S1 has a decision. A modify/delete conflict leaves no marker.
- Next: both cannot hold and `goal` matches neither → STOP.

### S4. Run the Check
1. Run the Check.
2. Correct a failure in code the merge changed, then run the Check again.
3. Record a failure that also occurs on the commit before the merge. Do not correct it.
- Post: the Check exits 0, or only recorded failures remain.
- Next: the project has no Check → S5.

### S5. Finish
1. Stage each file you resolved or corrected, by name (`branching`: never `git add -A`).
2. Commit, with each trade-off in the message body. For a rebase, keep the original message above them, then run `GIT_EDITOR=true git rebase --continue`.
- Post: `git status` names no merge or rebase.
- Next: the rebase stopped at a new conflict → S1, at most once per commit in the rebase.

## STOP
Leave the merge or rebase in progress.

## DONE
Report: the files resolved, each trade-off, the Check and its exit code, the final commit.
