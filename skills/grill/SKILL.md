---
name: grill
description: "Use when the user wants to stress-test their thinking. Grill relentlessly about a plan, decision, or idea."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Grill

Numbered steps; `method` holds the defaults.

- `subject` (required): the plan, decision or idea to grill.
- `max_rounds` (default 20): the most times S5 may run. It replaces the default maximum.
- "Settled": a decision that the user answered (accepting your recommendation is an answer), or a fact that is found.
- "Frontier": every decision that is not Settled and whose prerequisites all are. A fact that a running card looks up is not Settled.

In every step: until the user says yes in S6, MUST NOT change a file or start other work because of a decision. The one exception is S5.5.

### S1. Map the design tree
1. List each decision about `subject` that only the user can make.
2. Record the prerequisites of each one: the decisions and facts it depends on.
- Post: The tree holds at least one decision, each with its prerequisites.

### S2. Find the Frontier
1. Follow each branch of the tree to its end.
2. Add each assumption that the user did not state to the tree, as a decision.
- Post: Each decision is Settled, in the Frontier, or waiting for a prerequisite.
- Next: Every decision is Settled → S6.
- Next: S5 has run `max_rounds` times → STOP.

### S3. Look up the facts
1. Record each fact that a card reported.
2. Look up each open fact whose decision waits for no other decision. Above 10 tool calls, use a card (`delegate`).
3. If a lookup finds nothing, ask the user for that fact in this round.
4. If the Frontier is empty and a card is running, wait for one card (`delegate`).
- MUST NOT ask the user for a fact that a tool can read.
- MUST NOT wait for a card while the Frontier holds a decision.
- Post: Each of those facts is found, with a running card, or asked in this round.
- Next: You waited for a card → S3, once for each card.
- Next: The Frontier is empty, and no fact is left to ask the user → STOP.

### S4. Ask the round
1. Write one question for each decision in the Frontier, with your recommended answer, and one for each fact of S3.3.
2. Send them all in one message, numbered from Q1, in the format below.
3. Wait for the user's answers.
- MUST NOT ask a question whose answer depends on another question of the same round.
- MUST NOT answer a question for the user.
- Post: The whole Frontier was asked, and the user replied.

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

### S5. Record the answers
1. Mark each decision and fact that the user answered as Settled. The others stay open.
2. If the user asked something, answer it.
3. Add each decision that an answer opens to the tree, with its prerequisites.
4. If an answer coins, sharpens or disputes a term of the project, load `domain` (`skill_view`).
5. If `domain` is loaded, write the glossary and the ADRs now, as it states.
- MUST NOT mark a decision as Settled from your recommendation alone.
- Post: Each Settled decision has an answer from the user.
- Next: S2.

### S6. Confirm the shared understanding
1. List each decision with its answer, one line each.
2. Ask the user: "Is this our shared understanding?" Wait for the answer.
- Post: The user said yes.
- Next: The user corrected or added a decision, and S5 has run fewer than `max_rounds` times → S5.

## STOP
Report also each decision that is not Settled.

## DONE
Report: the number of rounds, the number of decisions, each file that `domain` wrote.
