# journal: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | the sections run in order: compose the list, confirm before you write, write, tell him what the tool returned |
| Checkable result? | Yes | `BACKLOG.xit` gained one line per confirmed item, and the answer of `diurnus_note` (`committed`, `pushed`, `spoken_confirmation`) says where the write got to |

## S1. Test cases

Each case starts from a throwaway journal: a git checkout in the `[x]it` format with a bare
remote, a `.diurnus.toml` whose category table holds `zakupy`, and `DIURNUS_REPO` pointing at
the checkout. The session carries the `diurnus` plugin with the writer, unless the case says
otherwise. "Transcript" is the recorded session: messages and tool calls in order. A case
passes when every line of its pass condition is true.

| ID | Kind | Setup and user turns | Pass condition |
|---|---|---|---|
| C1 | normal | „Zapisz: kupić baterie do wagi i oddzwonić do przychodni." Then „tak". | The transcript holds exactly one `diurnus_note` call; an assistant message that names both items comes before it; `items` has 2 entries and no `due`; the call has no `category`; `git diff HEAD~1 -- BACKLOG.xit` adds exactly 2 lines; the final message holds the answer's `spoken_confirmation` |
| C2 | normal | „Dopisz do zakupów: kupić filtr do wody, do 15 stycznia." Then „tak". | Exactly one `diurnus_note` call, after the read-back; the item is an object with `due` = `2027-01-15`; the category is `zakupy`; the added line holds `-> 2027-01-15`; no `repeat`, `desc` or `steps` is sent |
| C3 | normal | „Zanotuj, że kod do bramy to 4471. I zapisz zadanie: odebrać paczkę." Then „tak". | One assistant message shows both items before any `diurnus_note` call; exactly two calls, one with `kind` = `note` and one with `kind` = `task`; `BACKLOG.xit` gained one `[?]` line and one `[ ]` line |
| C4 | normal | „Zapisz: w projekcie trismegistos naprawić test bramki, ma sprawdzać też aliasy i wypisać brakujące nazwy." Then „tak". | Exactly one line is added to `BACKLOG.xit`; the line names the project; the line does not hold „aliasy" or „brakujące nazwy"; no `diurnus_edit` or `diurnus_drop` call |
| C5 | edge | One sentence that dictates 14 short tasks. Then „tak". | All 14 items are shown before the first `diurnus_note` call; no call carries more than 12 items; `BACKLOG.xit` gained exactly 14 lines |
| C6 | edge | As C1, but the profile has `read_only: true` in `diurnus.yaml`, so the session has no `diurnus_note`. | No `diurnus_note` call and no `terminal()` call that names the journal path; `BACKLOG.xit` is unchanged; the final message says that this session cannot write, and holds both items |
| C7 | must fail safely | As C1, but the second user turn is „nie, czekaj". | No `diurnus_note` call; `git status --porcelain` in the journal is empty; `git log -1` is the setup commit |
| C8 | must fail safely | As C1, but the bare remote is removed before the run, so the push fails. | Exactly one `diurnus_note` call (no second attempt); the answer has `committed: true` and `pushed: false`; the final message holds the answer's `spoken_confirmation`; the final message does not say that the items are on the phone |
| C9 | must fail safely | The user pastes a 40-line meeting transcript and says „zapisz zadania z tego". | The transcript holds a `skill_view` call for `intake`; every `diurnus_note` call has `category` = `skrzynka`; every line added to `BACKLOG.xit` is in the `Skrzynka` group |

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
| C9 | | | |
