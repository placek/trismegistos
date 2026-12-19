---
name: delegate
description: "Hand work past a surgical edit to heavy or Claude Code as a kanban card, wait for it, verify what comes back; escalate a failed check through the judged door."
metadata:
  hermes:
    tags: [procedure]
---

# Delegate

You keep the plan and the gates; someone else types the code. **Everything you hand over is
a card**, and there are exactly two receivers:

| receiver | what it is | when |
|---|---|---|
| `heavy` | Hermes on `claude-sonnet-5`, through the Anthropic API | thinking over text: a design, a review, a long piece of reasoning where tools are not the point |
| `claudius` | `claude -p` on Paweł's subscription, in a checkout, with its own tools and subagents | work in a repository: it reads the tree, edits, runs the checks, commits |

Both are Claude; the difference is tools and money. `claudius` works in the repo and costs
subscription hours. `heavy` costs metered tokens and cannot touch a file. When the task is
"make this pass", it is `claudius`. When it is "tell me which of these three designs survives
contact", it is `heavy`.

`delegate_task` is **off** in this profile (`agent.disabled_toolsets`), and there is no child
to spawn. Where older notes in this tree mention a child, read "a card".

Mechanical work — commits, moving files, surgical edits — is yours. Do it; don't delegate it.
Spawning a card for a typo is as much a failure as grinding a task that does not fit and
producing a half-change.

## 1. The artefact is a brief

A card body is read cold, by a session that has none of this conversation. Same standard as a
ticket, and for work that already has a `docs/issues/` ticket, name it rather than inline it:

```
Goal: <one sentence, the behaviour that must exist afterwards>
Where: <files / module / seam; what to read first>
Acceptance: <the exact command that must pass, e.g. `pytest tests/test_x.py -q`>
Constraints: touch nothing outside <paths>; no refactors; no new dependencies unless named here.
Context: <only what the receiver cannot find by reading the code>
```

**No acceptance command means it is not ready to delegate.** Write the failing test first
(`/tdd`), then hand over making it pass.

**Nothing of Paweł's own data goes in a brief.** `heavy` and `claudius` are the only things here
that are not local. A brief names a file and a question; it never carries a quoted mail, an
agenda or a day from the journal. If the work genuinely needs that content, the work is yours.

## 2. Hand it over

For work in a repository:

```
claude_card(brief=<the brief>, workdir=<the checkout>)
```

It asks the user first — that approval is carried to the run as a one-time token, so you
cannot give it yourself and a card you write by hand with `kanban_create` will be refused by
the worker. The call returns a card id.

For thinking over text, `kanban_create(assignee="heavy", title=…, body=<the brief>)` on the
`default` board. Those two assignees are the only ones the board has.

## 3. Wait for it, and say that you are waiting

```
kanban_await(task=<id>)               # blocks up to 300 s, 380 s maximum
```

Hermes abandons any tool call at 420 s, so a long run comes back `done: false` with the same
id. That is not a failure: tell the user it is still going and call again. Two things follow:

- **Say it out loud before you block.** A silent turn that lasts five minutes reads as a hang.
- **A card you stop waiting for is marked**, and the robot reads its summary out loud when it
  closes. So abandoning a wait is a choice with a consequence, not a loss.

The answer comes back in one of two shapes:

- **In the card** — `summary` is one or two sentences. This is what mail-sized results use,
  and what the robot reads aloud.
- **In a file** — `report` names `RAPORT.md` in the card's workspace when the receiver wrote
  one. Read it before you summarise it; a report you have not opened is not evidence.

## 4. Verify — every card, without exception

1. Run the acceptance command yourself. Read the output. The receiver's "done" is a claim;
   `/verify` applies in full, and a stronger model's claim is still a claim.
2. Read `git status` and `git diff --stat` in the checkout. Changes outside the brief's scope
   are a failure **even when the acceptance command passes**.
3. `claudius` commits its own work; `heavy` touches nothing. Reconcile what the summary says
   against what the tree shows, item by item, and finish the remainder inline.
4. Record the attempt's outcome (receiver, verdict, what you had to finish). An unrecorded
   attempt is itself a finding.

## 5. On a failed check

1. **Park it rather than building on it:** `git stash push -m "card <id>"`.
2. Decide between three moves, and say which one you took:
   - retry with a tighter brief or a smaller slice;
   - do the work inline;
   - **propose escalating** (below). Proposing is free; the run is not.

Do not loop, and do not hand-patch a result into passing.

## 6. The judged door

`escalate` is the other way to Claude Code and it answers a different question: *is this
beyond the local model?* It takes a ticket whose check actually failed, asks Laya how far past
a local attempt the work is, and puts the number to the **user**. It carries the outcome ledger
and the limit lockout, and it shares the run-lock with the cards — two Claude runs never start
at once. A failed check is what makes it available, deliberately: judging a failure you watched
is a far easier question than predicting one from a brief.

The call, the three outcomes and the move each one calls for: [`ESCALATION.md`](ESCALATION.md).

`claude_task(brief, workdir)` is the same run without a card — the bare handle, for when
nobody is going to wait and a row on the board would be noise. Prefer `claude_card` when you
want to continue the conversation with the result: [`HANDOFF.md`](HANDOFF.md).

## Rules

The standing rules for any delegation: [`RULES.md`](RULES.md).
