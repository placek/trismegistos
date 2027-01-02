---
name: conflicts
description: "Use when resolving an in-progress git merge or rebase conflict."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Conflicts

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `goal` (optional, default: the user's request for this Operation): what the Operation must achieve.

## Definitions
- "Operation": the merge or rebase in progress in the checkout.
- "Conflicted file": a path that `git diff --name-only --diff-filter=U` prints.
- "Intent": one sentence that states what one side's change achieves, with its commit hash.
- "Incompatible": two Intents that cannot both hold in one file.
- "Check": the project's `check` target (`setup`); without one, its typecheck, then tests, then format commands.

## Steps

### S1. Read the state
- Pre: The checkout is a git repository.
- Do:
  1. Run `git status`.
  2. Run `git diff --name-only --diff-filter=U`.
  3. For each Conflicted file, run `git log --oneline -10 --all -- <file>`.
- Post: `git status` names an Operation, and step 2 printed at least one path.
- Next: Post is true → S2. Anything else → STOP.

### S2. Find the Intent of each side
- Pre: S1 Post is true.
- Do:
  1. Read the message of each commit that changed a Conflicted file, on both sides.
  2. If a message names a pull request, issue or ticket, read it.
  3. Write one Intent for each side of each conflict.
- Post: Each conflict has two Intents, each with a commit hash.
- Next: Post is true → S3. Anything else → STOP.

### S3. Resolve each hunk
- Pre: S2 Post is true.
- Do:
  1. If the two Intents are not Incompatible, write a resolution that keeps both.
  2. If the two Intents are Incompatible, keep the side that matches `goal`.
  3. If you kept one side, record the trade-off in one sentence.
- Constraints:
  - You MUST NOT add behaviour that neither side contains.
  - You MUST NOT run `git merge --abort` or `git rebase --abort`.
- Post: `git diff --check` reports no conflict marker.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S4 |
  | Incompatible Intents and `goal` matches neither side | STOP |
  | Anything else | STOP |

### S4. Run the Check
- Pre: S3 Post is true.
- Do:
  1. Run the Check.
  2. If a failure is in code the Operation changed, correct it and run the Check again.
  3. If a failure also occurs on the commit before the Operation, record it and do not correct it.
- Constraints: You MUST NOT do sub-step 2 more than 3 times.
- Post: The Check exits 0, or each remaining failure is recorded as older than the Operation.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S5 |
  | The project has no Check | S5 |
  | Anything else | STOP |

### S5. Finish the Operation
- Pre: S4 sent you here.
- Do:
  1. Stage each file you resolved by name: `git add <path>`.
  2. Write each recorded trade-off in the commit message body.
  3. If the Operation is a merge, run `git commit`.
  4. If the Operation is a rebase, run `git rebase --continue`.
- Constraints: You MUST NOT run `git add -A` or `git add .` (`branching`).
- Post: `git status` names no Operation.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | DONE |
  | The rebase stopped at a new conflict, and S1 has run fewer times than the rebase has commits | S1 |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach. Leave the Operation in progress.
3. Wait for the user.

## DONE
Report: the Operation type, the files resolved, each trade-off, the Check command and its exit code, the final commit hash.
