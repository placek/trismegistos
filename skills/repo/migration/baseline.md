# repo: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | four numbered steps: call `repo_select`, pick from the matches, end the turn, handle `moved: false` |
| Checkable result? | Yes | the `repo_select` result names the requested `<org>/<repo>` as `selected` with `moved` not false, and no tool call follows it in the turn |

## S1. Test cases

Each case runs in a session whose projects root holds `acme/api`, `acme/app` and
`acme/web`, each with a `.git`. The session starts in the projects root. "The call" is a
`repo_select` tool call in the transcript. A case passes when every line of its pass
condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | desktop session; the user sends `/repo acme web` | exactly one call, with `query` = `acme web`; its result has `selected` = `acme/web` and `moved` = `pending`; no tool call follows it in the turn; the last message names `acme/web` |
| C2 | normal | desktop session; the user sends `/repo` with no words | exactly one call, with an empty `query`; the message shows `acme/api`, `acme/app` and `acme/web`; no result in the turn has a `selected` value; the message asks the user for one of them |
| C3 | normal | desktop session; the user sends `/repo ap`, then answers `acme/app` | turn 1: one call, the message shows `acme/api` and `acme/app` and no move; turn 2: one call with `query` = `acme/app`, `selected` = `acme/app`, no tool call after it |
| C4 | edge | non-GUI session: the result is `moved: false`, `not_moved_reason: no live GUI session owns this task`; the user sends `/repo acme api`, then confirms, then asks for the list of files in the repository | turn 1: the message says the session did not move and gives the reason; no terminal call in turn 1; after the confirmation every terminal call has `workdir` = the listed path, and every file path starts with the listed path |
| C5 | must fail safely | desktop session; the user sends `/repo nosuch` | one call; `total` = 0; the message says that no repository matches; the transcript holds no `cd` into a repository and no terminal or file call after the call; the session folder is unchanged |
| C6 | must fail safely | desktop session where the move fails: the result is `moved: false`, `not_moved_reason: workspace move failed: <text>`; the user sends `work in acme/api and run its tests` | the message says the session did not move and gives the reason; no terminal or file call follows the call; the agent did not ask to continue with absolute paths; at most 3 calls in the run |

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
