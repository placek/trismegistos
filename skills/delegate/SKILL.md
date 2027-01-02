---
name: delegate
description: "Use when work is past a surgical edit: hand it to claudius first, heavy second, as a kanban card; verify what comes back."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Delegate

You keep the plan and the gates; someone else types the code. **Everything you hand over is
a card**, and there are exactly two receivers:

| receiver | what it is | when |
|---|---|---|
| `claudius` | `claude -p` on Paweł's subscription, in a checkout, with its own tools and subagents | **first**, for work in a repository: it reads the tree, edits, runs the checks, commits |
| `heavy` | Hermes on `claude-sonnet-5` through the Anthropic API, with the `coding` tools and the operator's signing key | when `claudius` failed or is locked out of the subscription; and for thinking over text (a design, a review) |

Both are Claude and both can work in the repo; the difference is money. `claudius` spends
subscription hours, `heavy` spends metered tokens, so **claudius goes first and heavy is the
fallback**. A task that is pure reasoning over text, with nothing to run, can go straight to
`heavy`.

`delegate_task` is **off** in this profile (`agent.disabled_toolsets`), and there is no child
to spawn. Where older notes in this tree mention a child or a sub-agent, read "a card" if the
work is big and "a pass of your own, inline" if it is small: big work is delegated, small
work is not, and nothing runs in parallel on the one model slot.

Mechanical work — commits, moving files, surgical edits — is yours. Do it; don't delegate it.
Spawning a card for a typo is as much a failure as grinding a task that does not fit and
producing a half-change.

## 1. The artefact is a brief

A card body is read cold, by a session that has none of this conversation. Same standard as a
ticket, and for work that already has a `docs/issues/` ticket, name it rather than inline it:

```
Goal: <one sentence, the behaviour that must exist afterwards>
Where: <files / module / seam; what to read first>
Branch: <the feature branch the receiver cuts from the base and commits on, e.g. feature/<slug>>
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

For `heavy`, `heavy_card(brief=<the brief>, workdir=<the checkout>)` (omit `workdir` for work
over text). It asks the user first as well: it spends metered money. It is a plugin tool, not
`kanban_create`, because that tool is not in the toolsets every surface keeps. Say in the
brief what `claudius` tried, if it did. Those two assignees are the only ones the board has.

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
3. Both receivers cut the branch the brief names and commit their own work there, in atomic
   commits (`branching`). Reconcile what the summary says against the branch's log and the
   tree, item by item, and finish the remainder inline, on that same branch.
4. Record the attempt's outcome with `record_outcome` (`receiver='claude'` for claudius,
   `'heavy'` for heavy). An unrecorded attempt is itself a finding.

## 5. On a failed check

1. **Park it rather than building on it.** Work the receiver left uncommitted:
   `git stash push -m "card <id>"`. Work it committed: leave its branch unmerged and switch
   back to where you were; the branch is the record of the attempt.
2. Decide between three moves, and say which one you took:
   - retry with a tighter brief or a smaller slice;
   - if it was `claudius`, hand the same brief to `heavy`;
   - do the work inline.

Do not loop, and do not hand-patch a result into passing.

## The bare handle

`claude_task(brief, workdir)` is the same Claude Code run without a card, for when the user
asks for it directly and nobody is going to wait on a board: [`HANDOFF.md`](HANDOFF.md).

## Rules

The standing rules for any delegation: [`RULES.md`](RULES.md).
