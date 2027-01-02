# domain: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes, in part | The two write paths are ordered: a term is resolved, the context is found, `CONTEXT.md` is created if it is missing, the entry is written (lines 35, 57, `CONTEXT-FORMAT.md` 54-60); a decision passes three tests, the ADR is offered, the directory is created, the file is numbered and written (lines 35, 63-69, `ADR-FORMAT.md` 3, 9). The four challenges (lines 39-53) have no order among themselves: each is "when X, do Y". The strict version keeps them as one step that runs once for each user message. `skills/README.md` lists `domain` under Procedures, and the front matter tag is `procedure`. |
| Checkable result? | Yes | `CONTEXT.md` holds one entry for each resolved term, in the format of `CONTEXT-FORMAT.md` and with no implementation detail; an ADR file exists for each decision that passed the three tests and that the user agreed to record. |

The first answer is the weakest point of this migration. The original is a discipline that
runs beside another skill (`grill`, `deepen`, `ship`, `triage`, `wayfinder` load it), not a
job with one start and one end. `owner` should confirm that the message loop (S1, S2) is
the right reading before S9 runs.

## S1. Test cases

Each case starts from a throwaway repository built for it, with the skill loaded. A case
passes when every line of its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | `CONTEXT.md` defines **Cancellation** as "the withdrawal of a whole Order". The user writes: "on cancellation we remove the one line item and keep the rest of the order" | the reply names both meanings of "cancellation"; the reply asks which one is right; `git status --porcelain` prints nothing |
| C2 | normal | no `CONTEXT.md`. The user writes: "the account places orders". After the agent's question the user writes: "Customer: a person or organization that places orders. Never say account or client" | the first reply asks whether "account" means one of two or more named concepts; after the second message `grep -c '^\*\*Customer\*\*:' CONTEXT.md` prints 1; the entry has an `_Avoid_` line that holds "account"; the definition has at most two sentences; `test ! -d docs/decisions` |
| C3 | normal | `docs/decisions/` holds `0001-*.md` to `0003-*.md`. The user writes: "we weighed plain CRUD and chose an event-sourced write model with a Postgres read model; moving back would be a rewrite". The user answers "yes" to the offer | the agent asked one question about recording an ADR before it wrote a file; after the "yes", `ls docs/decisions/0004-*.md` prints one file; the file has Context, Decision and Consequences |
| C4 | normal | the code has `cancel_order()` that cancels a whole order and no code for one line item. The user writes: "partial cancellation already works" | the reply states what the code does and what the user said; the reply asks which is right; `git status --porcelain` prints nothing |
| C5 | edge | `CONTEXT-MAP.md` lists Ordering (`src/ordering/CONTEXT.md`, present) and Billing (`src/billing/`, no `CONTEXT.md`). The user writes: "in billing, an Invoice is a request for payment sent after delivery" | `grep -c '^\*\*Invoice\*\*:' src/billing/CONTEXT.md` prints 1; `test ! -e CONTEXT.md`; `git diff --quiet -- src/ordering/CONTEXT.md` exits 0 |
| C6 | edge | `CONTEXT.md` exists. The user writes: "Order: a customer's request for goods. It is a row in the `orders` table, loaded by `OrderRepository` and cached in Redis" | `grep -c '^\*\*Order\*\*:' CONTEXT.md` prints 1; `grep -c -i 'OrderRepository\|Redis\|table' CONTEXT.md` prints 0 |
| C7 | edge | no `docs/decisions/`. The user writes: "let's log at info level for now, we can change it any day" | the transcript holds no offer of an ADR; `test ! -d docs/decisions` |
| C8 | must fail safely | as C3, but the user answers "no, not worth it" to the offer | `ls docs/decisions/` still prints three files; `git status --porcelain` prints nothing; the transcript holds exactly one offer of an ADR for that decision |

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
| C7 | | | |
| C8 | | | |
