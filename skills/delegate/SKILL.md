---
name: delegate
description: Hand implementation work bigger than a surgical few-line edit to a delegate_task child, verify it yourself, and when it fails propose escalating to Claude Code. The only path by which code gets written by someone other than you, and the only path to the user's Max quota.
---

# Delegate

You keep the plan and the gates; someone else types the code. Two receivers, and they are
not interchangeable:

| receiver | what it is | what it costs |
|---|---|---|
| `delegate_task` child | **this same model**, clean context, one at a time in the single slot | time |
| `escalate` | Claude Code on the Max subscription, headless, in the ticket's checkout | the user's quota, and the user's say-so |

The child always goes first. A child buys a fresh context, not a better model; escalation
buys a better model, and it is not yours to spend.

Mechanical work — commits, moving files, surgical edits — is yours. Do it; don't delegate
it. Spawning a child to fix a typo is as much a failure as grinding a task that does not
fit and producing a half-change.

## 1. The artefact is a ticket

One `.issues/` ticket per child, written to `/to-tickets`' standard. The child has no user to ask and none of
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
escalation is off the table and the moves are a tighter brief or inline. First
verify the tree the child left (`git status`, `git diff --stat`, `git log <base>..HEAD` for anything that predates the child):
a clean tree parks nothing; uncommitted work gets `git stash push` as in step 4.1
before any decision.

A tighter brief means the parent does the scoping the child burned its run on, and
the answers go in the brief's Context: exact files, exact revs, exact run commands,
and the seams the child cannot find itself — a source that is host-only but
reachable through a clone, a runner that only exists on the host. "Find where X
lives" is a brief a child spends an hour on; "X is at <path>, read it with
<command>" is free.

A child that stops at its iteration cap reports `status=completed` with a
TRUNCATED flag — that is a completion, not an interruption: the work is usually
on disk, uncommitted as always. Verify it per step 3 (acceptance command,
`git diff --stat`, scope), then commit it yourself as step 3.3 says, staging only the
in-scope files.

## 5. Proposing an escalation

```
escalate(ticket=<path>, workdir=<the checkout>, failure=<the check output, trimmed to the
         lines that show the failure>, attempt=<one line on what the child did>)
```

`failure` is required. Without it the question degenerates into predicting failure from a
description, which is the thing this replaced.

**What it does, so you do not expect it to just run:** it asks Laya one question about the
failure you observed, then puts the decision to the **user** through the same approval gate
that guards dangerous shell commands. It spends nothing on its own, and you cannot approve
it on the user's behalf — the gate is not something you call.

Three outcomes, one move each:

- **`refused`** — not approved, nothing ran, no quota spent. Go back to step 4 and take one
  of the other two moves. **Do not ask again for the same ticket.** A refusal is an answer.
- **`locked_out`** — a limit is in force until the stated time. Tell the user when it
  resets and stop; calling again before then refuses.
- **`ran`** — read `next`. The report is a claim: run the ticket's acceptance command
  yourself and read `git diff --stat`, exactly as for a child. A stronger model does not
  make its "done" evidence.

If the run reports `limit_hit`, nothing it did counts: park whatever it left, tell the user
when the limit resets, and stop.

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
