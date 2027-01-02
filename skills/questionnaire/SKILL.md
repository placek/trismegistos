---
name: questionnaire
description: "Use when a decision cannot be fully answered: turn it into a questionnaire for someone else to fill in."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Questionnaire

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `topic` (required): the decision or question the user cannot fully answer, from the user's request.

## Definitions
- "Questionnaire": a Markdown document, made from the Template, that one Recipient fills in, alone or in a meeting with the user.
- "Recipient": the one person who holds the knowledge the user lacks.
- "Expertise": what the Recipient knows that the user does not.
- "Send": who the Recipient is, and what the user needs back.
- "Need": one decision or fact that the user cannot resolve alone and needs from the Recipient.
- "Question": one `###` heading that asks for one answer, with an answer stub `>` below it.
- "Compound": asking for two or more answers.
- "Fragile": a Question with two readings, or one that a one-word answer could close without supplying its Need.
- "Rank": a Question ranks higher when more Needs depend on its answer. A tie keeps the order the user gave. A theme takes the Rank of its highest Question.
- "Template": the text between the `<questionnaire-template>` tags below. Its `<question-example>` block shows one Question.
- "Placeholder": text in angle brackets in the Template, other than those two tag pairs.
- "Fact field": the deadline, the effort, and how the answers will be used.
- "Slug": `topic` as at most five lowercase ASCII words joined by hyphens.
- "File": `questionnaire-<Slug>.md` in the current directory.

## Steps

### S1. Identify the Recipient
- Pre: The session states `topic`.
- Do:
  1. Ask the user, in one message, for the Recipient's role, Expertise and relationship to the user.
  2. If the reply leaves one of the three open, or names several people, ask once for that.
- Constraints:
  - You MUST ask only about the Send. You MUST NOT ask the user to answer `topic`.
  - You MUST NOT send a third message in this step.
- Post: The user's replies state the role, the Expertise and the relationship of one Recipient.
- Next: Post is true → S2. Anything else → STOP.

### S2. List the Needs
- Pre: S1 Post is true.
- Do:
  1. Ask the user, in one message, which decisions or facts they need from the Recipient.
  2. If the reply holds no Need, or an item that is not one decision or fact, ask once for it.
  3. Write the Needs as a numbered list.
- Constraints: The two S1 constraints apply in this step too.
- Post: The list holds one item or more. Each item is a Need and comes from the user's replies.
- Next: Post is true → S3. Anything else → STOP.

### S3. Draft the Questions
- Pre: S2 Post is true.
- Do:
  1. For each Need, write the Questions whose answers supply it.
  2. If a Question is Compound, split it into one Question for each answer.
  3. If a Question is Fragile, add one `_Why this matters: …_` line below its heading.
  4. If there are more than 5 Questions, group them by theme.
  5. If there are 5 Questions or fewer, put them in one theme named `Questions`.
  6. Order the themes, and the Questions in each theme, by Rank, highest first.
- Constraints:
  - You MUST NOT write a Question that no Need depends on.
  - You MUST NOT add a `_Why this matters_` line to a Question that is not Fragile.
- Post: Each Need has one Question or more, and no Question is Compound.
- Next: Post is true → S4. Anything else → STOP.

### S4. Fill the Template
- Pre: S3 Post is true.
- Do:
  1. Fill the title, Purpose, From and To as their Placeholders say.
  2. Write Context: one paragraph for a reader with the Recipient's Expertise who did not see this session.
  3. If the session states a Fact field, fill its Placeholder with that value.
  4. If the session does not state a Fact field, leave its Placeholder unfilled.
  5. Put each theme under its own `##` heading, with its Questions below in the S3 order.
  6. Word the Questionnaire as the user writes to a person in the Recipient's relationship.
- Constraints:
  - You MUST NOT invent a Fact field value.
  - You MUST NOT copy the two tag pairs or the example Question into the Questionnaire.
- Post: The Questionnaire has each Template section in the Template's order, and each Question from S3.
- Next: Post is true → S5. Anything else → STOP.

### S5. Write the File
- Pre: S4 Post is true.
- Do:
  1. Form the Slug.
  2. If the File exists, ask the user for a yes to replace it.
  3. If the File does not exist, or the user said yes, write the Questionnaire to the File.
- Constraints: You MUST NOT replace an existing File without that yes.
- Post: `test -s questionnaire-<Slug>.md` exits 0, and the File holds a Question for each Need.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | DONE |
  | The File existed and the user did not say yes | STOP |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last question or command, and its reply or output.
2. Do not try another approach. Do not write the File.
3. Wait for the user.

## DONE
Report: the path of the File, and each Placeholder left unfilled.

## Document structure

<questionnaire-template>

# <Questionnaire title>

**Purpose:** <why this Questionnaire exists: the knowledge the user lacks and the Recipient holds, and the decision that depends on it>

**From:** <the user>, **To:** <the Recipient>, **How your answers will be used:** <where they go>

## Context

<One paragraph: what the Recipient must know to answer.>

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
