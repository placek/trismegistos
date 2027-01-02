---
name: domain
description: "Use when discussing terms, editing CONTEXT.md, or an ADR: build and sharpen the domain model."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Domain Model

Numbered steps; `method` holds the defaults. One pass through the steps serves one user message, and the number of passes has no maximum. Reading `CONTEXT.md` for vocabulary alone is not this skill.

- "Context": one area of the project with its own `CONTEXT.md`. A repo with no `CONTEXT-MAP.md` at the root is one Context.
- "Term": the one word for a concept that is specific to the Context, not a general programming concept.
- "Resolved": the user stated or confirmed one meaning for the Term.
- "Decision": a choice between alternatives that this session settled.

### S1. Choose the Context
1. If `CONTEXT-MAP.md` exists at the root, choose the Context in it that the topic belongs to.
2. If two or more Contexts fit the topic, or none fits, ask the user which one.
3. If the Context has a `CONTEXT.md` that you have not read yet, read it.
- MUST NOT create a file here. S3 and S6 create one when there is something to write.
- Post: One Context is chosen, and its `CONTEXT.md` was read or does not exist.
- Next: You asked the user which Context → S1, at the next message.

### S2. Challenge the message
Put each challenge in the reply to the message that caused it.
1. If the user gives a Term a meaning other than its entry, ask which one is right.
   "Your glossary defines 'cancellation' as X, but you seem to mean Y. Which is it?"
2. If a word can name two or more concepts, or its meaning is not fixed, propose one precise Term.
   "You're saying 'account': do you mean the Customer or the User? Those are different things."
3. If the user discusses how concepts relate, invent one concrete scenario that probes an edge case.
4. Ask where the boundary between the concepts lies in that scenario.
5. If the user states how something works, read the code that does it.
6. If the code contradicts the statement, ask which is right.
   "Your code cancels entire Orders, but you just said partial cancellation is possible. Which is right?"
- Post: Each condition that was true has its question, proposal or scenario in the reply.
- Next: A Term is Resolved → S3.
- Next: A Decision was settled → S4.
- Next: The discussion ended, or the skill that loaded this one finished → DONE.
- Next: Any other case → S1, at the next message.

### S3. Write the Term
1. If the Context has no `CONTEXT.md`, create it.
2. Add or rewrite the entry of each Resolved Term, in the format of [CONTEXT-FORMAT.md](./CONTEXT-FORMAT.md).
- MUST write the entry in the turn in which the Term is Resolved, not in a batch later.
- `CONTEXT.md` is a glossary and nothing else. MUST NOT write a spec, a scratch note, or how the code does something: a file, function, type, library or algorithm.
- Post: `grep -c '^\*\*<Term>\*\*:' <CONTEXT.md>` prints 1 for each Resolved Term.
- Next: Post is true, and the same message settled a Decision → S4.
- Next: S1, at the next message.

### S4. Test the Decision
1. For each Decision of the message, answer the three tests in [ADR-FORMAT.md](./ADR-FORMAT.md), each with yes or no and one reason:
   hard to reverse, surprising without context, the result of a real trade-off.
- Post: Each Decision has three answers, each with a reason.
- Next: No Decision has three times yes → S1, at the next message, with no ADR.

### S5. Offer the ADR
1. Ask the user, once for each Decision with three times yes, whether to record it as an ADR.
2. Read the answer in the next message.
- Post: The user answered yes for at least one.
- Next: Any other answer → S1, for the message that holds it, with no ADR.

### S6. Write the ADR
1. For each yes, choose the directory and the number as ADR-FORMAT.md states. Create the directory if it does not exist.
2. Write the file and its index entry as `docs` directs.
- Post: `ls <directory>/<NNNN>-*.md` prints each new file.
- Next: S1, for the message that holds the answer.

## DONE
Report: each Term written with the path of its `CONTEXT.md`, each ADR path, each ADR offer the user declined.
