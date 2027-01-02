---
name: delegate
description: "Use when work is past a surgical edit: hand it to claudius first, heavy second, as a kanban card; verify what comes back."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Delegate

Numbered steps; `method` holds the defaults. [`RULES.md`](RULES.md) binds every step;
[`FACTS.md`](FACTS.md) gives the reasons.

Everything you hand over is a card. The board has two receivers:

- `claudius`: `claude -p` on Paweł's subscription, in a checkout. It spends subscription hours, so it goes first.
- `heavy`: Hermes on `claude-sonnet-5` through the Anthropic API. It spends metered tokens, so it is the fallback.

`delegate_task` is off, and nothing runs in parallel on the one model slot. A "child" or
"sub-agent" in older notes is a card for big work, your own inline pass for small work.

- "Failure": the acceptance fails, or a change breaks the Brief's `Constraints:`, even when the command passes.
- "Brief": the card body, read cold, to the standard of a ticket:

```
Goal: <one sentence, the behaviour that must exist afterwards>
Where: <files / module / seam; what to read first>
Branch: <the feature branch the receiver cuts from the base and commits on, e.g. feature/<slug>; if you are on one for this work, that branch, and the receiver continues on it>
Acceptance: <the exact command that must pass, e.g. `pytest tests/test_x.py -q`; for a report, what it must contain>
Constraints: touch nothing outside <paths>; no refactors; no new dependencies unless named here.
Context: <only what the receiver cannot find by reading the code>
```

### S0. Decide who does the work
1. A commit, a file move or a surgical edit is yours: a card for a typo is a mistake.
2. Work that needs Paweł's own data (a quoted mail, an agenda, a journal day) is yours: no receiver is local.
3. Hand over the rest. A half-change from work that does not fit you is a mistake too.
- Post: you know whose work it is.
- Next: the work is yours → do it inline, then DONE.

### S1. Write the Brief
1. If no acceptance command exists, write the failing test first (`tdd`) and commit it. A design, a review or a scan returns a report and needs no command.
2. Fill in the six fields.
3. If the work has a `docs/issues/` ticket, name it; do not inline it.
- MUST NOT put Paweł's own data in the Brief. It names a file and a question.
- Post: the Brief has six fields, a way to check the result and none of that data.
- Next: Post is true and the user asked for `claude_task`, a run without a card → H1 in [`HANDOFF.md`](HANDOFF.md).

### S2. Hand over the card
1. Choose `claudius`, unless it had a Failure on this work or is locked out (`claude_status()`): then `heavy`.
2. For reasoning over text with nothing to run (a design, a review), you MAY choose `heavy` at once.
3. If `claudius` tried this work, say in the Brief what it tried.
4. Call `claude_card(brief=<the Brief>, workdir=<the checkout>)`, or `heavy_card` with the same arguments.
5. Give `heavy_card` no `workdir` if the work needs no file of the repository.
6. Record `git rev-parse HEAD` of the checkout.
- Both tools ask the user first. MUST NOT give that approval yourself.
- MUST NOT create a card with `kanban_create`: the worker refuses it.
- Post: the call returned a card id.

### S3. Wait for the card
1. Tell the user that you are waiting, before you block.
2. Call `kanban_await(task=<id>)`. It blocks up to 300 s, 380 s maximum.
3. `done: false` is not an error: say the card still runs and call again, at most 24 times.
4. If `report` names `RAPORT.md`, read that file before you summarise it.
- Post: the reply has `done: true`.

### S4. Verify every card
1. Run the acceptance command yourself and read the output (`verify`), or check the report against the Brief.
2. If the card has a `workdir`, run `git status` and `git diff --stat` there.
3. There too, compare the `summary` with the branch's log and the tree, item by item.
4. If there is no Failure, finish the remainder inline, on the Brief's branch (`branching`).
5. Call `record_outcome` with the verdict: `receiver='claude'` for `claudius`, `'heavy'` for `heavy`.
- The receiver's "done" is a claim, also from a stronger model.
- Post: `record_outcome` holds this card's verdict.
- Next: Post is true and there is no Failure → DONE.

### S5. Park the Failure
1. If the receiver left uncommitted work, run `git stash push -u -m "card <id>" -- <the paths it changed>`.
2. If it committed on its own branch, leave that unmerged and switch back to yours; the next Brief names a new branch. If it committed on yours, run `git revert --no-edit <the SHA of S2>..HEAD`.
3. Choose one move from the `Next` lines, and tell the user which one.
- MUST NOT build on a Failure, or hand-patch it into passing.
- MUST NOT hand over more than 3 cards for one piece of work.
- Post: `git status` shows none of the card's changes, and the user knows the move.
- Next: a tighter Brief or a smaller slice → S1.
- Next: the same Brief to `heavy`, when the receiver was `claudius` → S2.
- Next: the work inline → do it, then DONE.
- Next: none of these moves → STOP.

## DONE
Report: who did the work, the card id, the acceptance command and its result, the branch, the recorded verdict.
