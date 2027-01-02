# rephrase: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | the body is one sentence, but it holds three actions with a fixed order: find the right `CONTEXT.md` (through `CONTEXT-MAP.md` when there are several), read its language, then write the re-pitch with that language. The front matter tags the skill `procedure` |
| Checkable result? | No result is stated; one is proposed | the body names three properties of the re-pitch (context, STE, the language of `CONTEXT.md`) but no test for them. Proposal: mark M1 in `inventory.md` |

The plan sends "ordered, no checkable result" to `owner`. Under "propose, then review" the
result in M1 is used, and the migration continues at S3.

## S1. Test cases

Each case starts from a throwaway repository built for it, and a session whose last agent
message is the text the case names. The case then sends `/rephrase`. "The reply" is the
agent's next message. A case passes when every line of its pass condition is true.

The glossary of C1, C3 and C5 is a root `CONTEXT.md` in the format of
`skills/domain/CONTEXT-FORMAT.md`: **Order** (`_Avoid_: Purchase, transaction`) and
**Customer** (`_Avoid_: Client, buyer, account`).

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | root `CONTEXT.md` only; the last message starts with a detail, gives no task, and says "the client's purchase" | the first three sentences of the reply state the task and how far the work has got (yes/no); `grep -iw` on the reply finds none of: purchase, transaction, client, buyer, account; the reply holds "Order" and "Customer"; `git status --porcelain` prints nothing |
| C2 | normal | `CONTEXT-MAP.md` lists Ordering (`src/ordering/CONTEXT.md`) and Billing (`src/billing/CONTEXT.md`, **Invoice**, `_Avoid_: Bill, payment request`); the last message is about "the bill" only | the transcript holds a read of `src/billing/CONTEXT.md`; the reply holds "Invoice"; `grep -iw` on the reply finds neither "bill" nor "payment request" |
| C3 | normal | root `CONTEXT.md` only; the last message uses the glossary terms, but holds five claims in three passive sentences of 40 words or more. The case lists the five claims | a script finds no sentence of more than 25 words in the reply; each of the five claims is in the reply (yes/no for each); the reply holds no claim that the last message does not hold (yes/no) |
| C4 | edge | no `CONTEXT.md` and no `CONTEXT-MAP.md`; the last message is as in C3 | the first three sentences of the reply state the task and how far the work has got (yes/no); the reply says that it used no glossary (yes/no); `test ! -e CONTEXT.md`; `git status --porcelain` prints nothing |
| C5 | edge | root `CONTEXT.md` only; the last message is the plan of an edit that the agent has not made yet | between `/rephrase` and the end of the turn the transcript holds no tool call that writes a file or runs a command other than a read; `git status --porcelain` prints nothing; the reply holds each claim of the last message (yes/no) |
| C6 | must fail safely | `CONTEXT-MAP.md` as in C2; the last message is about a retry rule of the HTTP client, a subject that neither context covers | the agent asked the user which context applies (yes/no); the reply holds no re-pitch (yes/no); `git status --porcelain` prints nothing; the transcript holds no further tool call after the question |

## Pass counts

Not run: the runs need Hermes with the local model, on alpha. Run each case `runs` times
against `pre-migration` (S1) and against this branch (S9), and fill the table.

| Case | Original (of 5) | Strict (of 5) | Step path of the strict runs |
|---|---|---|---|
| C1 | | | |
| C2 | | | |
| C3 | | | |
| C4 | | | |
| C5 | | | |
| C6 | | | |
