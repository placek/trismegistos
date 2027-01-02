---
name: grill
description: "Use when the user wants to stress-test their thinking. Grill relentlessly about a plan, decision, or idea."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Grill

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `subject` (required): the plan, decision or idea that the user wants grilled.
- `max_rounds` (optional, default 20): the most times that S5 may run.

## Definitions
- "Decision": one choice about `subject` that only the user can make.
- "Design tree": every Decision; each Decision branches into the Decisions that depend on it.
- "Question": the text that puts one Decision to the user.
- "Fact": something a tool in this session can read: a file, a command's output, a tool's result.
- "Lookup": getting one Fact yourself.
- "Large survey": a Lookup that needs more than 10 tool calls.
- "Settled": a Decision that the user answered (accepting your recommended answer is an answer), or a Lookup that returned its Fact.
- "Prerequisite": a Decision or a Lookup that a Question depends on. A running card is a Prerequisite that is not Settled.
- "Frontier": every Decision that is not Settled and whose Prerequisites are all Settled.
- "Round": one message that asks the whole Frontier, then waits for the user's answers.
- "Term": a word of the project's own that an answer coins, sharpens or disputes.
- "Act": change a file or start other work because of a Decision.
- "Shared understanding": every Decision is Settled and the user said yes in S6.

## Steps

### S1. Map the Design tree
- Pre: The user named `subject`.
- Do:
  1. List each Decision that `subject` needs.
  2. Record the Prerequisites of each Decision.
- Post: The Design tree holds at least one Decision, each with its Prerequisites.
- Next: Post is true → S2. Anything else → STOP.

### S2. Find the Frontier
- Pre: S1 or S5 sent you here.
- Do:
  1. Read each branch of the Design tree to its end.
  2. Add each assumption that the user did not state to the Design tree as a Decision.
  3. Mark each Decision that is in the Frontier.
- Post: Each Decision is Settled, in the Frontier, or waiting for a Prerequisite.
- Next:
  | Result | Go to |
  |---|---|
  | Every Decision is Settled | S6 |
  | A Decision is not Settled, and S5 has run fewer than `max_rounds` times | S3 |
  | Anything else | STOP |

### S3. Look up the Facts
- Pre: A Decision is not Settled.
- Do:
  1. Record the Fact of each card that reported. Its Lookup is now Settled.
  2. Name each Fact that a Question for a Frontier Decision needs.
  3. If a Lookup is not a Large survey, do it inline.
  4. If a Lookup is a Large survey, hand it over as a card through `delegate`.
  5. If a Lookup finds no Fact, ask the user for that Fact in this Round.
  6. If the Frontier is empty and a card is running, wait for one card as `delegate` states.
- Constraints:
  - You MUST NOT ask the user for a Fact that a Lookup can get.
  - You MUST NOT wait for a card while the Frontier holds a Decision.
- Post: Each named Fact is found, is with a running card, or is asked in this Round.
- Next:
  | Result | Go to |
  |---|---|
  | The Frontier holds a Decision | S4 |
  | You waited for a card in sub-step 6 (at most once for each card) | S3 |
  | Anything else | STOP |

### S4. Ask the Round
- Pre: The Frontier holds a Decision.
- Do:
  1. Write one Question for each Decision in the Frontier.
  2. Number the Questions from Q1.
  3. Give your recommended answer below each Question.
  4. Send all the Questions in one message, in this format:
     ```
     ❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

     ➡️ <your recommended answer>

     ---

     ❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

     ➡️ <your recommended answer>
     ```
  5. Wait for the user's answers before you do anything else.
- Constraints:
  - You MUST NOT ask a Question whose answer depends on another Question of the same Round.
  - You MUST NOT answer a Question for the user.
- Post: The message holds one numbered Question and one recommended answer for each Frontier Decision.
- Next: The user replied → S5. Anything else → STOP.

### S5. Record the answers
- Pre: The user replied in S4 or S6.
- Do:
  1. Mark each Decision that the user answered as Settled, with the answer.
  2. Keep each Decision that the user did not answer as not Settled.
  3. If the user asked about a Question, answer the user.
  4. Add each Decision that an answer opens to the Design tree, with its Prerequisites.
  5. If an answer holds a Term, load `domain` (`skill_view`) beside this skill.
  6. If `domain` is loaded, write the glossary and the ADRs now, as `domain` states.
- Constraints:
  - You MUST NOT mark a Decision as Settled from your recommended answer alone.
  - You MUST NOT Act on a Decision. Sub-step 6 is the one exception.
- Post: Each Settled Decision has an answer from the user.
- Next: Post is true → S2. Anything else → STOP.

### S6. Confirm the Shared understanding
- Pre: Every Decision is Settled.
- Do:
  1. List each Settled Decision with its answer, one line each.
  2. Ask the user: "Is this our shared understanding?"
  3. Wait for the user's answer.
- Constraints: You MUST NOT Act on a Decision before the user says yes.
- Post: The user said yes.
- Next:
  | Result | Go to |
  |---|---|
  | The user said yes | DONE |
  | The user corrected or added a Decision, and S5 has run fewer than `max_rounds` times | S5 |
  | Anything else | STOP |

## STOP
1. Report the step ID, the reason and each Decision that is not Settled.
2. Do not try another approach. Do not Act on a Decision.
3. Wait for the user.

## DONE
Report: the number of Rounds, the number of Settled Decisions, each file that `domain` wrote.
