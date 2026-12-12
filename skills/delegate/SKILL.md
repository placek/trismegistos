---
name: delegate
description: "Hand work bigger than a surgical edit to a delegate_task child, verify it yourself, and propose escalating to Claude Code when its check fails."
metadata:
  hermes:
    tags: [procedure]
---

# Delegate

You keep the plan and the gates; someone else types the code. Two receivers, and they are
not interchangeable:

| receiver | what it is | what it costs |
|---|---|---|
| `delegate_task` child | **Claude through the API** (`delegation` in `config.yaml`), clean context, a handful at a time | tokens, metered |
| `escalate` | Claude Code on the Max subscription, headless, in the ticket's checkout | the user's quota, and the user's say-so |

The child goes first, and it is a stronger model than you — so the brief carries the work,
not the reasoning: say what must be true afterwards and let it find the way. Escalation
is for the run that needs Claude Code's own harness (its tools, its subagents, its hours),
and it is not yours to spend.

**A child that hits a usage limit resolves to you.** The configured fallback chain points
back at the local model, so the turn continues rather than dying — which means a limit and
a genuine failure can look alike from here. Read what came back: a child that stopped at a
limit leaves the work part-done and says so, and finishing it inline is your job, not a
reason to retry the brief.

Mechanical work — commits, moving files, surgical edits — is yours. Do it; don't delegate
it. Spawning a child to fix a typo is as much a failure as grinding a task that does not
fit and producing a half-change.

## 1. The artefact is a ticket

One `docs/issues/` ticket per child, written to `/tickets`' standard. The child has no user to ask and none of
this conversation, so the ticket carries everything: what to build, the exact acceptance
command, what is out of scope. Hand it the ticket's path and the one instruction to leave its work uncommitted.

If the work has no ticket yet and is small enough not to need one, a standalone brief in
the same shape works:

```
Goal: <one sentence, the behaviour that must exist afterwards>
Where: <files / module / seam; what to read first>
Acceptance: <the exact command that must pass, e.g. `pytest tests/test_x.py -q`>
Constraints: touch nothing outside <paths>; no refactors; no new dependencies unless named here; leave the work uncommitted.
Context: <only what the receiver cannot find by reading the code>
```

A brief handed over right now may name paths; a ticket that may sit for weeks may not.
Same information, different shelf life.

When the work mixes mechanical changes (renames, index entries, placeholder masking) with
meaning-level changes (rewriting a claim, choosing between alternatives), scope the ticket to
the mechanical half and put the meaning-level findings in Out of scope as *report, not apply*.
The child has no owner to ask, so it must not guess intent; the findings come back as a report
and you decide (or the user does).

**No acceptance command means it is not ready to delegate.** Write the failing test first
(`/tdd`), then delegate making it pass.

## 2. Run it

`delegate_task(tasks=[{"goal": <the ticket path, or the brief>}])`. One child at a time:
it holds the slot while you wait, and it sees only what you gave it.

## 3. Verify — every attempt, without exception

1. Run the acceptance command yourself. Read the output. The child's "done" is a claim;
   `/verify` applies in full.
2. Read `git status` and `git diff --stat`. Children never commit, so their whole change
   is in the working tree. Changes outside the ticket's scope are a failure **even when
   the acceptance command passes**.
3. When the check passes, make the commits yourself: atomic, staged by name, in the shape
   `branching` sets (a ticket's code first, then its `docs:` commit).
4. A run that hit its iteration cap can report `completed` while leaving the ticket
   half-done. Reconcile the ticket's acceptance checklist item by item against the
   tree — not just the work that is present — verify what the child did, then finish
   the remainder inline. There is no check output, so escalation stays off the table.
5. Record the attempt's outcome (receiver, call count, verdict, what you had to
   finish). If the outcome-recording mechanism is unavailable in this environment,
   write that line into the work's log entry — an unrecorded attempt is itself a
   finding.
6. On turns started by a delegation result the approval policy can block
   `execute_code` and heredoc scripts. Put the check in a file and run it — do not
   retry the inline form.

## 4. On a failed check

1. **Park it rather than building on it:** `git stash push -m "delegate <ticket>"`.
   Nothing is lost, `escalate` does not look at the tree, and Claude Code starts from the
   same clean base you gave the child.
2. Decide between three moves, and say which one you took:
   - retry with a tighter brief or a smaller slice;
   - do the work inline;
   - **propose escalating** (below). Proposing is free; the run is not.

A failed check is the only thing that makes escalation available, and that is deliberate:
judging a failure you watched happen is a far easier question than predicting one from a
brief. Do not loop, and do not hand-patch a result into passing.

## 4b. On an interrupted child

`status=interrupted` is a stall, not a failed check: there is no check output, so
escalation is off the table. A cap-hit run that still reports `completed` is the
same shape in a different costume — verification step 4. What to verify and how
to tighten the brief: [`INTERRUPTED.md`](INTERRUPTED.md).

## 5. Proposing an escalation

Proposing is free; the run is not. The call takes the ticket, the workdir, the trimmed
failure output and one line on the attempt, then asks Laya and puts the decision to the
**user** through the approval gate — you cannot approve it on their behalf. The call, the
three outcomes and the move each one calls for: [`ESCALATION.md`](ESCALATION.md).

## Rules

- **Never run `claude` from the terminal.** `escalate` is the only path, and not for
  neatness: it strips the ten environment variables that would otherwise put the run on
  metered API billing instead of the subscription, scopes the shell it hands over, records
  the limit lockout, and writes the decision to a log. A hand-rolled `claude` call does
  none of that and spends the quota invisibly.
- Escalation is never yours to take. You propose; the user decides.
- `escalation_mode` set to `local` makes `escalate` refuse before Laya is even asked. Check
  `escalation_status()` if you are unsure where the session stands.
- Never delegate `/ship`, an unscoped "make it work", or the decision that something is
  done. Delegation does not transfer responsibility — for either receiver: you write the
  ticket, you read the diff, you run the tests.
- Keep the outer loop. You hold the plan, the tickets and the gates; a receiver executes a
  bounded slice.
- One child at a time is not a preference. The model serves a single slot, so a second
  child queues and evicts the first one's KV cache.
- An escalated run has about six minutes and a scoped shell. A ticket that cannot be
  finished in that is a ticket that needs cutting smaller, not a bigger budget.
