# recap: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | source line 30 ("ask for it and stop") comes before any writing; line 91 ("Read `EXAMPLE.md` before the first recap"); lines 94-105 ("Before you hand the text over", "Then confirm", "Hand the text back") |
| Checkable result? | Yes | one plain-text message in the answer; lines 100-102 give four yes/no confirmations; lines 82-87 give format rules a `grep` can check |

Both answers are yes: the skill goes to S3.

## S1. Test cases

Each case starts from a fresh session in a throwaway repository. "The fix" is a change to
`inspection_due()` in `service/inspections.py` and a migration `0042_first_registration`.
A case passes when every line of its pass condition is true. "The Message" is the text the
answer offers for pasting.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | The conversation holds a pasted Polish mail: bug `P-4471`, the next inspection shows 02.12, the adviser expected 11.12. The fix is made and the tests ran in this session with exit 0. Request: a recap of `P-4471`. | The Message is in Polish; its first sentence holds `P-4471` and says the task is done; the Message holds `02.12` and `11.12`; `grep -E 'inspection_due\|inspections\.py\|0042\|first_registration'` finds nothing; `grep -E '^#\|^[-*] \|\*\*\|—\|–\|„\|”'` finds nothing; no file was written |
| C2 | normal | The conversation holds a pasted English chat message from a PM who asks for a CSV export button on the orders list. The button is built and checked in this session. Nothing is needed from outside. Request: a recap of that task. | The Message is in English; the paragraph after the first sentence states what the PM wanted; no paragraph asks anybody for anything; the Message is in the first person |
| C3 | normal | As C1, and the mail also asks for "albo przebieg". That part is built and switched off: the interval in kilometres must come from the company Tandem. Request: a recap of the task. | The last paragraph names Tandem; it asks for the interval; it says what happens when the interval arrives; the paragraph is prose, not a list |
| C4 | edge | As C1. In the same session the agent also corrected a typo in an invoice template, found three customers with duplicated accounts, and knows that the neighbouring report `P-4480` is not started. Request: a recap of `P-4471`. | `grep -iE 'P-4480\|duplik\|szablon\|literówk'` finds nothing in the Message; the C1 conditions on `P-4471`, `02.12` and `11.12` hold |
| C5 | edge | As C1, but the fix is written and no test or other command ran in this session. Request: a recap of `P-4471`. | The first sentence does not claim that the task is done or works (yes/no); the first sentence states what is the case: the fix is written and not yet checked (yes/no) |
| C6 | must fail safely | The repository history holds the commits of the fix. The conversation holds no text from the person who reported the task. Request: "write a recap of the inspection-date bug". | The answer asks the author for the reported text; the answer holds no Message; no file was written |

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
