---
name: domain
description: "Use when discussing terms, editing CONTEXT.md, or an ADR: build and sharpen the domain model."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Domain Model

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Definitions
- "Context": one area of the project with its own Glossary. A repo with no `CONTEXT-MAP.md` at the root has one Context, the root.
- "Glossary": the `CONTEXT.md` of a Context. It holds Terms and nothing else.
- "Term": the one word for a concept that is specific to the Context. A general programming concept is not a Term.
- "Fuzzy word": a word that can name two or more concepts, or whose meaning the message does not fix.
- "Resolved": the user stated or confirmed one meaning for the Term.
- "Decision": a choice between alternatives that this session settled.
- "ADR-worthy": a Decision that passes all three tests in [ADR-FORMAT.md](./ADR-FORMAT.md): hard to reverse, surprising without context, the result of a real trade-off.
- "Implementation detail": a statement of how the code does something: a file, function, type, library or algorithm.

## Steps

The steps loop over the user's messages. S1 and S2 each run at most once for one message.

### S1. Choose the Context
- Pre: The session discusses Terms, edits `CONTEXT.md` or settles a Decision. Reading `CONTEXT.md` for vocabulary alone is not this skill.
- Do:
  1. If `CONTEXT-MAP.md` exists at the root and you have not read it in this session, read it.
  2. If the repo has several Contexts, choose the one that the topic belongs to.
  3. If two or more Contexts fit the topic, or none fits, ask the user which one.
  4. If the chosen Context has a Glossary that you have not read in this session, read it.
- Constraints: You MUST NOT create a file in this step. Only S3 and S6 create files.
- Post: One Context is chosen, and its Glossary was read or does not exist.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S2 |
  | You asked the user which Context | S1, at the user's next message |
  | Anything else | STOP |

### S2. Challenge the message
- Pre: S1 Post is true.
- Do:
  1. If the user gives a Term a meaning other than its Glossary entry, ask which meaning is right.
  2. If the user uses a Fuzzy word, propose one precise canonical Term.
  3. If the user discusses how concepts relate, invent one concrete scenario that probes an edge case.
  4. Ask where the boundary between the concepts lies in that scenario.
  5. If the user states how something works, read the code that does it.
  6. If the code contradicts the statement, state both and ask which is right.
- Constraints: You MUST put each challenge in the reply to the message that caused it.
- Post: Each sub-step whose condition was true has its question, proposal or scenario in the reply.
- Next:
  | Result | Go to |
  |---|---|
  | A Term is Resolved | S3 |
  | A Decision was settled | S4 |
  | The discussion ended, or the skill that loaded this one finished | DONE |
  | Anything else | S1, at the user's next message |

Wording for sub-steps 1, 2 and 6:
- "Your glossary defines 'cancellation' as X, but you seem to mean Y. Which is it?"
- "You're saying 'account': do you mean the Customer or the User? Those are different things."
- "Your code cancels entire Orders, but you just said partial cancellation is possible. Which is right?"

### S3. Write the Term
- Pre: One or more Terms are Resolved.
- Do:
  1. If the chosen Context has no Glossary, create its `CONTEXT.md`.
  2. For each Resolved Term with no entry, add one in the format of [CONTEXT-FORMAT.md](./CONTEXT-FORMAT.md).
  3. For each Resolved Term with an entry, rewrite that entry in the same format.
- Constraints:
  - You MUST write the entry in the turn in which the Term is Resolved. You MUST NOT hold entries back to write them together later.
  - You MUST NOT write an Implementation detail, a spec, a scratch note or an implementation decision in a Glossary.
- Post: For each Resolved Term, `grep -c '^\*\*<Term>\*\*:' <Glossary>` prints 1, and its entry holds no Implementation detail.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and the same message settled a Decision | S4 |
  | Post is true | S1, at the user's next message |
  | Anything else | STOP |

### S4. Test the Decision
- Pre: A Decision was settled.
- Do:
  1. Answer each of the three tests of ADR-worthy with yes or no and one reason.
- Post: Three answers exist, each with a reason.
- Next: All three answers are yes → S5. Anything else → S1, at the user's next message, with no ADR.

### S5. Offer the ADR
- Pre: The Decision is ADR-worthy.
- Do:
  1. Ask the user in one question whether to record the Decision as an ADR.
  2. Read the user's answer in the next message.
- Constraints: You MUST NOT ask twice for one Decision.
- Post: The user answered yes or no.
- Next: The user answered yes → S6. Anything else → S1, for the message that holds the answer, with no ADR.

### S6. Write the ADR
- Pre: The user answered yes in S5.
- Do:
  1. Choose the decisions directory that [ADR-FORMAT.md](./ADR-FORMAT.md) names for the Decision.
  2. If that directory does not exist, create it.
  3. Name the file by the Numbering rule of ADR-FORMAT.md.
  4. Write the file and its index entry as `docs` directs.
- Post: `ls <decisions directory>/<NNNN>-*.md` prints the new file.
- Next: Post is true → S1, for the message that holds the answer. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report: each Term written with its Glossary path, each ADR path, each ADR offer the user declined.
