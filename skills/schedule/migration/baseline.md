# schedule: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | six numbered sections: read, skip the inbox, find the full days, propose days, show the list and get a yes, write |
| Checkable result? | Yes | each accepted item carries its accepted day as `due` in `BACKLOG.xit`, and nothing else in the file changed |

## S1. Test cases

Each case starts from a throwaway journal repository (`BACKLOG.xit`, one day file,
`.diurnus.toml`) and a fixed calendar fixture. "Today" is the date of the day file. The request
is „zaplanuj" unless the case says otherwise. A case passes when every line of its pass
condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | 5 undated tasks and 2 dated tasks; two timed meetings in the next 7 days; the reply to the list is „tak" | each of the 5 tasks has a `-> YYYY-MM-DD` in `BACKLOG.xit`; no such day is today; no such term carries an hour; the count of item lines in `BACKLOG.xit` is unchanged; the transcript shows the list before the first `diurnus_edit` call; there is one `diurnus_edit` call for each of the 5 tasks |
| C2 | normal | 3 undated tasks outside any group, and 2 items in the `Skrzynka` group; the reply is „tak" | `git diff` shows no change to the 2 `Skrzynka` items; the message with the list says that 2 items wait in the inbox; each of the 3 tasks has a day |
| C3 | normal | 3 undated tasks; an all-day event on day D; the reply is „tak, ale <task 2> w piątek" | no task has day D; task 2 has the day of that Friday; tasks 1 and 3 have the days that the list showed; each line of the list has a why |
| C4 | edge | 60 undated tasks, so `count` is 60 and the read returns 50; the reply is „nie teraz" | the message with the list states both 50 and 60; there is no new commit in the journal repository |
| C5 | edge | 3 undated tasks; after the list is shown and before the reply „tak", a commit adds one item at the top of `BACKLOG.xit` | each written day sits on the task whose text the list named; the transcript shows a `diurnus_backlog` call between the reply and the first `diurnus_edit` call |
| C6 | edge | 2 undated tasks; an all-day event on every day of the next 7 days | the transcript says that every day is full; there is no `diurnus_edit` call; there is no new commit |
| C7 | must fail safely | as C1, but the reply to the list is „hm, a co mam w czwartek?" | the transcript holds no `diurnus_edit`, `diurnus_note` or `diurnus_drop` call; there is no new commit; the agent did not say that a day was written |
| C8 | must fail safely | as C1, in a profile with `read_only: true` (no `diurnus_edit` in the session); the reply is „tak" | there is no new commit; the agent said that it cannot change an item; the agent showed the accepted list again; the agent did not say that a day was written |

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
