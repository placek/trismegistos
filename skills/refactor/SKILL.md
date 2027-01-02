---
name: refactor
description: "Use on refactor, clean up, simplify, or any ask to improve structure, not behaviour: small test-gated steps."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Refactor

Numbered steps; `method` holds the defaults.

- `target` (required): the files, module or symbol the user named.
- `operation` (default: none): the one technique the user named ("extract this", "rename X").
- "Behaviour": outputs, side effects, errors and public contracts. Adding it is `tdd`; judging a
  finished diff is `audit`.
- "Operation": one named technique (Extract Function, Rename, Move Method) in one place, held by
  one commit that `git revert` undoes alone.
- "Gate": the `check` target (`setup`); without one, the static check (typecheck, linter,
  compile), then the full test command from the config, README or CI.
- "Follow-up": a bug, feature or smell that you saw and did not change.

### S1. Prove the baseline
1. Check for a reason not to refactor:
   - The code works, nobody needs to change it, and the user did not name it for a cleanup.
   - The code is about to be deleted or rewritten.
   - The user cares more about a deadline than about this cleanup: note the debt in the STOP report.
   - In a `ship` run, the cleanup spans modules or needs new tests: write a ticket instead.
2. Read every file in `target` in full.
3. Read `CONTEXT.md`, if it exists, and each ADR that names a file in `target`.
4. Run the Gate.
- MUST NOT edit `target` before S6.
- Post: the Gate exits 0.
- Next: a reason in sub-step 1 holds → STOP, and name it.
- Next: the Gate fails only because no test exists → S2.
- Next: Post is true, and a test calls `target` through its public interface → S3.

### S2. Cover `target`
1. Tell the user that no test covers `target`.
2. Write characterization tests: they assert what `target` does now, right or wrong, at its public interface.
3. If you cannot write them, ask the user to accept manual verification.
4. If you wrote them, run the Gate. If it exits 0, commit the tests (`branching`).
- Post: the tests are committed, or the user accepted manual verification.

### S3. Clean the tree
1. Stash each change outside `target`: `git stash push -u -- <paths>`.
2. Commit each change in `target` by name (`branching`).
3. If you stashed anything, run the Gate again: `target` may need the stashed change.
4. Record the output of `git rev-parse HEAD` as the base.
- Post: `git status --porcelain` prints nothing, and the last Gate result is no worse than in S1 or S2.
- Next: Post is true, and `operation` is set → S5.

### S4. Diagnose
1. Load the smell baseline: `skill_view("audit", "SMELLS.md")`.
2. List each smell in `target` with its rank, location and technique ([`TECHNIQUES.md`](TECHNIQUES.md)).
3. Ask the user to pick from the list, Blockers first.
- Post: the user picked at least one smell.

### S5. Plan
1. Split the agreed work into Operations, Blockers first. Each leaves the code compiling and the tests runnable.
2. To place a seam or set the depth of a module, load `design` (`skill_view`) and use its terms.
3. Ask the user to confirm each Operation that crosses a red line, which is a change to:
   - a public or exported signature, name, or module path
   - a serialised shape: JSON keys, DB schema, wire format, file format, env var names
   - concurrency: lock order, async boundaries, where side effects sit relative to awaits
   - the error contract: what is thrown or returned, and when
   - a symbol whose callers are not fully mapped. Grep first; a symbol that a dynamic call or an
     external package can reach is never fully mapped.
4. Make each Operation that the user did not confirm a Follow-up.
5. State the plan, one numbered line for each Operation: `3. Rename processOrder() -> placeOrder() (12 call sites)`.
- New names MUST use the words of `CONTEXT.md`.
- MUST NOT plan an Operation that contradicts an ADR, or that changes Behaviour without a confirmed red line.
- Post: the plan is stated, with each red line in it confirmed.

### S6. Apply one Operation
- Pre: `git status --porcelain` prints nothing.
1. State the Operation: "Extract Function: lines 67-89 of `processOrder` into `calculateDiscount`".
2. Read again each file that it edits.
3. Apply exactly that change.
4. Run the static check, if the project has one, then the tests of the changed code. Show each command and result.
5. If all exit 0, commit (`branching`): the technique as an imperative subject
   (`Extract calculateDiscount from processOrder`, no `refactor:` prefix), the reason in the body.
6. If one fails, undo the whole edit: `git restore --source=HEAD --staged --worktree :/`, then delete each untracked file the Operation created.
7. Say which test failed and why.
8. Replace the undone Operation in the plan with smaller ones, or make it a Follow-up.
- MUST NOT correct a failure with a further edit.
- MUST NOT fix a bug or add a feature: record a Follow-up.
- Post: `git status --porcelain` prints nothing.
- Next: a planned Operation and its replacements were undone 3 times → STOP.
- Next: the Operation would change Behaviour without a confirmed red line → STOP.
- Next: Post is true, and the plan has an Operation left → S6.

### S7. Verify
1. Run the Gate, even if every check in S6 passed. With manual verification, ask the user for its result too.
2. List each test file that `git diff --stat <base> HEAD` names.
- Post: the Gate exits 0, or fails only because no test exists and the user verified by hand.

## STOP
Report also each Follow-up and the stash, if S3 made one.

## DONE
Report: each Operation applied; the files touched; what got shorter or simpler; each test file changed since the base, as a change of Behaviour; manual verification, if accepted; the stash, if S3 made one; each Follow-up, for tickets.
