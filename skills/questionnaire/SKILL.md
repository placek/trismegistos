---
name: questionnaire
description: "Use when a decision cannot be fully answered: turn it into a questionnaire for someone else to fill in."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Questionnaire

A Markdown document that one recipient, who holds knowledge the user lacks, fills in alone or
in a meeting with the user. Numbered steps; `method` holds the defaults.

- `topic` (required): the decision or question the user cannot fully answer.
- "Expertise": what the recipient knows that the user does not.
- "Need": one decision or fact the user cannot resolve alone and needs from the recipient.

### S1. Identify the recipient
- Pre: the request states `topic`.
1. Ask the user, in one message, for the recipient's role, Expertise and relationship to the user.
2. If the reply leaves one of these open, or names several people, ask for that, once.
- MUST NOT, here or in S2, ask the user to answer `topic`: ask only who it goes to and what they need back.
- Post: the replies state all three for one recipient.

### S2. List the Needs
1. Ask the user, in one message, which decisions or facts they need from the recipient.
2. If the reply holds no Need, or an item that is not one, ask for it, once.
3. Write the Needs as a numbered list.
- Post: the list has an item, and each item is a Need from the user's replies.

### S3. Draft the questions
1. For each Need, write the questions whose answers supply it, in the form of the example below.
2. If a question asks for two or more answers, split it.
3. Add the `_Why this matters_` line only where a question has two readings, or a one-word answer could close it without supplying its Need.
4. If there are more than 5 questions, group them by theme. If not, use one theme, `Questions`.
5. Put first the questions, and the themes holding them, whose answers the most Needs depend on. A tie keeps the user's order.
- MUST NOT write a question that no Need depends on.
- Post: each Need has a question, and each question asks for one answer.

### S4. Fill the template
1. Fill each `<placeholder>`, in the template's order, with one `##` section per theme.
2. Write Context for a reader with the recipient's Expertise who did not see this session.
3. Word it all as the user writes to a person in that relationship.
- MUST NOT invent the deadline, the effort or the use of the answers: one the session does not state keeps its placeholder.
- MUST NOT copy the template or example tags, or the example question.
- Post: the document has every template section and every question of S3.

### S5. Write the file
1. Name it `questionnaire-<slug>.md`, in the current directory. The slug is `topic` in at most five lowercase ASCII words, hyphenated.
2. If that file exists, ask the user for a yes to replace it.
3. Write the file.
- Post: `test -s` on it exits 0, and it holds a question for each Need.
- Next: the file existed and the user did not say yes → STOP.

## STOP
Do not write the file.

## DONE
Report: the path, and each placeholder left unfilled.

## Document structure

<questionnaire-template>

# <Questionnaire title>

**Purpose:** <what the user lacks and the recipient knows, and the decision that depends on it>

**From:** <the user>, **To:** <the recipient>, **How your answers will be used:** <where they go>

## Context

<One paragraph: what the recipient must know to answer.>

## How to answer

<Deadline.> <Effort, as a time estimate.> Partial answers and "I don't know" are useful: flag anything you're unsure of rather than skipping it.

## <Theme heading>

<question-example>
### What load is the system expected to handle at launch?

_Why this matters: it decides whether we provision for burst traffic now or defer it._

>
</question-example>

## Anything else?

Is there anything we did not ask that we should know?

</questionnaire-template>
