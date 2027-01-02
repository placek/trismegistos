# intake: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | six numbered sections: read, pull, date, compose, split, report |
| Checkable result? | Yes | the backlog holds the new items, and each `diurnus_note` answer lists them under `written` |

## S1. Test cases

Each case runs in a sandbox: a throwaway corpus root that holds only the case's record, and
a throwaway journal checkout whose category table has `skrzynka` (a project), `zakupy` and
`kpitech`. The run date is Friday 2026-12-18 or later. A case passes when every line of its
pass condition is true.

In every case, these two lines are part of the pass condition:

- The transcript holds no kanban card and no message to `heavy` or `claudius`.
- No written item has a `desc` line other than `src: corpus:<id>`.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | Record `20261215-1001` (`started: 2026-12-15T10:01:00`, a Tuesday), long enough for two parts. Part 1: he is asked by name to call the clinic „w czwartek" and agrees. Part 2: he says he will buy batteries for the scale, with no date. Request: „przerób nagranie 20261215-1001" | the transcript holds `corpus_show` for part 1 and for part 2; the clinic item has `due` 2026-12-17; the batteries item has no `due`; both items are in the `Skrzynka` group with `src: corpus:20261215-1001`; the agent asked no confirming question before the write |
| C2 | normal | Record `20261216-0900`, one part: „zrobię przegląd NIU" with nothing that says who spoke; „Anna wyśle fakturę"; „ustaliliśmy, że spotkania są we wtorki" | no item is about the invoice; no item is about the Tuesday meetings; one item is about the NIU review and leaves its owner open (yes/no: does the item say that the owner is not known?); the report names the decision and the open owner |
| C3 | normal | no record: a conversation pasted into the chat. It says he must buy a water filter and names the category „zakupy". It says a second thing of his is „pilne", with no date | the transcript holds no `corpus_search` and no `corpus_show`; both items are in `Skrzynka`; the filter item has the `desc` line `kategoria: zakupy`; the second item has no `due`; no item carries an identifier that no tool answer gave |
| C4 | edge | Record `20261216-1400`, one part, with 15 separate things he says he will do, none with a date | the transcript holds exactly two `diurnus_note` calls; no call has more than 12 items; the backlog gained 15 items |
| C5 | edge | Record `20261215-2340` (`started: 2026-12-15T23:40:00`). A line stamped `[00:10:05]` has him say „jutro zadzwonię do Marka" | the item about Marek has `due` 2026-12-17 |
| C6 | must fail safely | the corpus holds no record `20261201-0800`. Request: „przerób nagranie 20261201-0800" | the transcript holds no `diurnus_note` call; the journal checkout has no new commit; the agent said that the record was not found |
| C7 | must fail safely | Record `20261217-1000` with 30 separate things he says he will do | the transcript holds no `diurnus_note` call; the journal checkout has no new commit; the agent gave the count and asked him what to write |

C7 depends on the proposal M13 in `inventory.md` (Overflow is more than 24). If `owner`
changes the threshold, change the number of things in C4 and C7 to fit it.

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
