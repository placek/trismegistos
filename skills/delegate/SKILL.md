---
name: delegate
description: "Use when work is past a surgical edit: hand it to claudius first, heavy second, as a kanban card; verify what comes back."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Delegate

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

[`RULES.md`](RULES.md) binds every step. The facts behind the steps: [`FACTS.md`](FACTS.md).

## Definitions
- "Receiver": `claudius` or `heavy`. The board has no other assignee.
- "`claudius`": `claude -p` on Paweł's subscription, in a checkout. It spends subscription hours, so it goes first.
- "`heavy`": Hermes on `claude-sonnet-5` through the Anthropic API. It spends metered tokens, so it is the fallback.
- "Card": what `claude_card` or `heavy_card` creates. Everything you hand over is a Card.
- "Mechanical work": a commit, a file move or a surgical edit. A Card for a typo is a mistake; so is a half-change from work that does not fit you.
- "Text work": reasoning over text with nothing to run, such as a design or a review.
- "Own data": Paweł's own data, such as a quoted mail, an agenda or a day from the journal. No Receiver is local.
- "Acceptance command": the command in the Brief's `Acceptance:` field.
- "Failure": the Acceptance command fails, or a change breaks the Brief's `Constraints:`, even when the command passes.
- "Child", "sub-agent" (older notes): a Card for big work, your own inline pass for small work. `delegate_task` is off; nothing runs in parallel on the one model slot.
- "Brief": the Card body, read cold, to the standard of a ticket:

```
Goal: <one sentence, the behaviour that must exist afterwards>
Where: <files / module / seam; what to read first>
Branch: <the feature branch the receiver cuts from the base and commits on, e.g. feature/<slug>>
Acceptance: <the exact command that must pass, e.g. `pytest tests/test_x.py -q`>
Constraints: touch nothing outside <paths>; no refactors; no new dependencies unless named here.
Context: <only what the receiver cannot find by reading the code>
```

## Steps

### S0. Decide who does the work
- Pre: You have implementation work, or a skill sent work here.
- Do:
  1. Decide whether the work is Mechanical work.
  2. Decide whether the work needs Own data in a Brief.
- Post: Both answers are "no".
- Next: Post is true → S1. Anything else → DONE: the work is yours; do it inline.

### S1. Write the Brief
- Pre: S0 or S5 sent you here.
- Do:
  1. If no Acceptance command exists, write the failing test first (`tdd`).
  2. Write the six fields of the Brief.
  3. If the work has a `docs/issues/` ticket, name the ticket; do not inline it.
- Constraints: You MUST NOT put Own data in the Brief. It names a file and a question.
- Post: The Brief has six fields, an Acceptance command and no Own data.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and the user asked for `claude_task`, a run without a Card | H1 in [`HANDOFF.md`](HANDOFF.md) |
  | Post is true | S2 |
  | Anything else | STOP |

### S2. Hand over the Card
- Pre: S1 or S5 sent you here.
- Do:
  1. If `claudius` had a Failure on this work or is locked out (`claude_status()` tells), choose `heavy`.
  2. If the work is Text work, you MAY choose `heavy`.
  3. Otherwise, choose `claudius`.
  4. If `claudius` tried this work, add to the Brief what it tried.
  5. For `claudius`, call `claude_card(brief=<the Brief>, workdir=<the checkout>)`.
  6. For `heavy`, call `heavy_card(brief=<the Brief>, workdir=<the checkout>)`, with no `workdir` for Text work.
- Constraints:
  - Both tools ask the user first. You MUST NOT give that approval yourself.
  - You MUST NOT create a Card with `kanban_create`: the worker refuses it.
- Post: The call returned a card id.
- Next: Post is true → S3. Anything else → STOP.

### S3. Wait for the Card
- Pre: S2 Post is true.
- Do:
  1. Tell the user that you are waiting, before you block.
  2. Call `kanban_await(task=<id>)`. It blocks up to 300 s, 380 s maximum.
  3. If the reply has `done: false`, tell the user the Card still runs, and call again.
  4. If `report` names `RAPORT.md`, read that file before you summarise it.
- Constraints:
  - You MUST NOT treat `done: false` as an error.
  - You MUST NOT do sub-step 3 more than 24 times.
- Post: The reply has `done: true`.
- Next: Post is true → S4. Anything else → STOP.

### S4. Verify every Card
- Pre: S3 Post is true.
- Do:
  1. Run the Acceptance command yourself and read the output (`verify`).
  2. If the Card has a `workdir`, run `git status` and `git diff --stat` there.
  3. If the Card has a `workdir`, compare the `summary` with the branch's log and the tree, item by item.
  4. If there is no Failure, finish the remainder inline, on the Brief's branch (`branching`).
  5. Call `record_outcome` with the verdict: `receiver='claude'` for `claudius`, `'heavy'` for `heavy`.
- Constraints: The Receiver's "done" is a claim, also when a stronger model makes it.
- Post: `record_outcome` holds this Card's verdict.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, no Failure | DONE |
  | Post is true, a Failure | S5 |
  | Anything else | STOP |

### S5. Park the Failure
- Pre: S4 recorded a Failure.
- Do:
  1. If the Receiver left uncommitted work, run `git stash push -m "card <id>"`.
  2. If the Receiver committed work, leave its branch unmerged and switch back to your branch.
  3. Choose one move from Next, and tell the user which one.
- Constraints:
  - You MUST NOT build on a Failure, or hand-patch it into passing.
  - You MUST NOT hand over more than 3 Cards for one piece of work.
- Post: `git status` shows none of the Card's changes, and the user knows the move.
- Next:
  | Move | Go to |
  |---|---|
  | A tighter Brief or a smaller slice | S1 |
  | The same Brief to `heavy`, when the Receiver was `claudius` | S2 |
  | The work inline | DONE |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report: who did the work, the card id, the Acceptance command and its result, the branch, the recorded verdict.
