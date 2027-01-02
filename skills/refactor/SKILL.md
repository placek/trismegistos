---
name: refactor
description: "Use on refactor, clean up, simplify, or any ask to improve structure, not behaviour: small test-gated steps."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Refactor

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `target` (required): the files, module or symbol the user named.
- `operation` (optional, default none): the one Technique the user named ("extract this", "rename X").

## Definitions
- "Behaviour": outputs, side effects, errors and public contracts. Adding Behaviour is `tdd`; judging a finished diff is `audit`.
- "Technique": a named refactoring, such as Extract Function.
- "Operation": one Technique applied in one place. One commit holds it, and `git revert` undoes it alone.
- "Gate": the project's `check` target (`setup`); without one, the static check (typecheck, linter, compile), then the full test command from the config, README or CI.
- "Step check": the static check, if the project has one, then the tests of the changed code.
- "Red": a command of the Gate or Step check exits non-zero. "Green": not Red.
- "Covered": a test calls `target` through its public interface.
- "Rank": Blocker, Major or Minor, as `TECHNIQUES.md` defines them.
- "Red line": a change that `PLAN.md` lists.
- "Follow-up": a bug, feature or smell that you saw and did not change.
- "Base": the commit hash that S3 records.

## Steps

### S1. Prove the baseline
- Pre: `target` is in a git checkout.
- Do:
  1. If a condition in [`WHEN-NOT.md`](WHEN-NOT.md) holds (no need, a deadline, a `ship` run), do what it states.
  2. Read every file in `target` in full.
  3. If the project has a `CONTEXT.md`, read it.
  4. Read each ADR that names a file in `target`.
  5. Run the Gate.
- Constraints: You MUST NOT edit `target` before S6.
- Post: The Gate is Green.
- Next:
  | Result | Go to |
  |---|---|
  | A `WHEN-NOT.md` condition holds | STOP |
  | Post is true, `target` is Covered | S3 |
  | Post is true, `target` is not Covered | S2 |
  | Anything else | STOP |

### S2. Cover `target`
- Pre: S1 sent you here.
- Do:
  1. Tell the user that no test covers `target`.
  2. Write characterization tests: they assert what `target` does now, right or wrong, at its public interface.
  3. If you cannot write them, ask the user to accept manual verification.
  4. If you wrote them, run the Gate.
  5. If the Gate is Green, commit the tests (`branching`).
- Post: The committed tests are Green, or the user said yes to manual verification.
- Next: Post is true → S3. Anything else → STOP.

### S3. Clean the tree
- Pre: S1 or S2 sent you here.
- Do:
  1. Stash each change outside `target`: `git stash push -u -- <paths>`.
  2. Commit each change in `target` by name (`branching`).
  3. Record the output of `git rev-parse HEAD` as Base.
- Post: `git status --porcelain` prints nothing, and Base is recorded.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, `operation` is set | S5 |
  | Post is true, `operation` is not set | S4 |
  | Anything else | STOP |

### S4. Diagnose
- Pre: S3 sent you here.
- Do:
  1. Load the smell baseline of `audit`: `skill_view("audit", "SMELLS.md")`.
  2. List each smell in `target` with its Rank, location and Technique ([`TECHNIQUES.md`](TECHNIQUES.md)).
  3. Ask the user to pick from the list, Blockers first.
- Post: The user picked at least one smell.
- Next: Post is true → S5. Anything else → STOP.

### S5. Plan
- Pre: S3 or S4 sent you here.
- Do:
  1. Split the agreed work into Operations, Blockers first.
  2. If the plan must place a seam or set a module's depth, load `design` (`skill_view`); use its terms.
  3. Ask the user to confirm each Operation that crosses a Red line.
  4. Make each Operation that the user did not confirm a Follow-up.
  5. State the plan in the format of [`PLAN.md`](PLAN.md).
- Constraints:
  - Each Operation MUST leave the code compiling and the tests runnable.
  - New names MUST use the words of the `CONTEXT.md` read in S1.
  - You MUST NOT plan an Operation that contradicts an ADR, or that changes Behaviour without a confirmed Red line.
- Post: The plan is stated, with each Red line in it confirmed.
- Next: Post is true → S6. Anything else → STOP.

### S6. Apply one Operation
- Pre: `git status --porcelain` prints nothing, and the plan has an Operation left.
- Do:
  1. State the Operation in the format of [`PLAN.md`](PLAN.md).
  2. Read again each file that the Operation edits.
  3. Apply exactly that change.
  4. Run the Step check.
  5. Show each command and its result.
  6. If Green, commit: the Technique as an imperative subject, the reason in the body (`branching`).
  7. If Red, undo the whole edit: `git checkout -- .`, plus each file the Operation created.
  8. If Red, say which test failed and why.
  9. If Red, replace the Operation in the plan with smaller Operations, or make it a Follow-up.
- Constraints:
  - You MUST NOT correct a Red result with a further edit.
  - You MUST NOT fix a bug or add a feature: record it as a Follow-up.
  - The subject MUST NOT carry a `refactor:` prefix.
- Post: `git status --porcelain` prints nothing.
- Next:
  | Result | Go to |
  |---|---|
  | A stated Operation and its replacements were undone 3 times, or the Operation would change Behaviour | STOP |
  | Post is true, the plan has an Operation left | S6 |
  | Post is true, the plan has none left | S7 |
  | Anything else | STOP |

### S7. Verify
- Pre: The plan has no Operation left.
- Do:
  1. Run the Gate, even if every Step check was Green.
  2. List each test file that `git diff --stat <Base> HEAD` names.
- Post: The Gate is Green.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output, and each Follow-up.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report: each Operation applied; the files touched; what got shorter or simpler; each test file changed since Base, as a change of Behaviour; manual verification, if accepted; the stash, if S3 made one; each Follow-up (smells left, bugs seen, ideas), for tickets.
