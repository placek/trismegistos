---
name: delegate
description: Hand implementation work bigger than a surgical few-line edit to a delegate_task child with a fresh context, then verify it yourself. The only path by which code gets written by someone other than you.
---

# Delegate

You keep the plan and the gates; someone else types the code. There is one receiver: a
`delegate_task` child running on **this same model** with a clean context, one at a time,
in the single slot, while you wait. It buys a fresh context, not a better model.

Mechanical work — commits, moving files, surgical edits — is yours. Do it; don't delegate
it. Spawning a child to fix a typo is as much a failure as grinding a task that does not
fit and producing a half-change.

## 1. The artefact is a ticket

One `.todo/` ticket per child, written to `/to-tickets`' standard. The child has none of
this conversation, so the ticket carries everything: what to build, the exact acceptance
command, what is out of scope. Hand it the ticket's path and nothing else.

If the work has no ticket yet and is small enough not to need one, a standalone brief in
the same shape works:

```
Goal: <one sentence, the behaviour that must exist afterwards>
Where: <files / module / seam; what to read first>
Acceptance: <the exact command that must pass, e.g. `pytest tests/test_x.py -q`>
Constraints: touch nothing outside <paths>; no refactors; no new dependencies unless named here.
Context: <only what the receiver cannot find by reading the code>
```

A brief handed over right now may name paths; a ticket that may sit for weeks may not.
Same information, different shelf life.

**No acceptance command means it is not ready to delegate.** Write the failing test first
(`/tdd`), then delegate making it pass.

## 2. Run it

`delegate_task(tasks=[{"goal": <the ticket path, or the brief>}])`. One child at a time:
it holds the slot while you wait, and it sees only what you gave it.

## 3. Verify — every attempt, without exception

1. Run the acceptance command yourself. Read the output. The child's "done" is a claim;
   `/verify` applies in full.
2. Read `git diff --stat`. Changes outside the ticket's scope are a failure **even when
   the acceptance command passes**.

## 4. On a failed check

1. **Park it rather than building on it:** `git stash push -m "delegate <ticket>"`.
   Nothing is lost, and the next attempt starts from the same clean base.
2. Append to the brief's Context what the previous attempt tried and the failing output,
   trimmed to the lines that show the failure. Nothing more — not its reasoning, not its
   diff.
3. You have two moves, and you say which one you took: retry with a tighter brief or a
   smaller slice, or do the work inline.

Do not loop, and do not hand-patch a result into passing. After a second failure, report
to the user what was tried, the failing output, and the stash name.

## Rules

- Never delegate `/ship`, an unscoped "make it work", or the decision that something is
  done. Delegation does not transfer responsibility: you write the brief, you read the
  diff, you run the tests.
- Keep the outer loop. You hold the plan, the tickets and the gates; a child executes a
  bounded slice.
- One child at a time is not a preference. The model serves a single slot, so a second
  child queues and evicts the first one's KV cache.

## Not yet available

Escalation to a stronger model is being rebuilt and is **not** reachable today. Until it
lands, a task beyond this model's reach is one you cut into pieces that fit, or hand back
to the user with what you tried — not something to grind at. Do not run `claude` from the
terminal to work around it: that spends the user's quota with nothing recorded and no
confirmation asked.
