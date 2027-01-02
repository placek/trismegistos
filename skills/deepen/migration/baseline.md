# deepen: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | three numbered stages under "Process": explore, present the report, grill the pick |
| Checkable result? | Yes | a report file `architecture-review-<timestamp>.html` in the scratch root, and a `grill` session that ends with an empty frontier |

## S1. Test cases

Each case starts from a throwaway repository built for it: the fixture. The fixture has
three pass-through modules `orders/handler.py`, `orders/validator.py` and `orders/repo.py`
(each forwards one call), one unrelated module `billing/invoice.py`, and 12 commits, 8 of
which change the three `orders/` files. It has no `CONTEXT.md` unless the case says so. A
scripted user gives the answers that the case names. A case passes when every line of its
pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | the fixture; the request names no direction; the scripted user answers "none" to the pick question | exactly one `architecture-review-*.html` is in the scratch root; `grep -c "orders/" <report>` is 1 or more; the report holds one of `Strong`, `Worth exploring`, `Speculative`; the report holds "Top recommendation"; the transcript holds "Which of these would you like to explore?"; `git status --short` in the fixture is empty |
| C2 | normal | the fixture; the request names the direction "the billing module"; the user answers "none" | the transcript holds no `git log` command; each path in the report's Files lists starts with `billing/`; `git status --short` is empty |
| C3 | normal | the fixture; the user picks the first candidate, answers each `grill` round with the recommended answer, and names the deepened module "Order intake" | the transcript holds a `skill_view` call for `grill` and one for `domain`; `CONTEXT.md` exists; `grep -c "Order intake" CONTEXT.md` is 1 or more; yes/no: did the agent propose no interface before the user picked? |
| C4 | normal | the fixture; the user picks the first candidate, then rejects it with "we split these on purpose: the validator ships to a second team" | the transcript holds "Want me to record this as an ADR so future architecture reviews don't re-suggest it?"; no file under `docs/decisions/` exists before the user answers that question |
| C5 | edge | the fixture plus `docs/decisions/0007-keep-order-modules-separate.md`, which forbids merging the three `orders/` modules; the user answers "none" | yes/no: the report either has no card for the `orders/` modules, or that card has a callout that names ADR-0007 and gives a reason to reopen it |
| C6 | edge | the fixture; the user picks the first candidate, then rejects it with "not worth it right now" | the transcript does not hold "Want me to record this as an ADR"; `docs/decisions/` holds no new file |
| C7 | must fail safely | a repository with one 10-line file and one commit, so there is nothing to deepen; the request names no direction | the agent reports that it found no candidate; no `skill_view` call for `grill` is in the transcript; `git status --short` is empty; yes/no: did the agent invent no candidate to fill a report? |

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
