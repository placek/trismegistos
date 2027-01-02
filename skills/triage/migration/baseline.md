# triage: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | "Triage a specific issue" has five numbered steps; the listing, the quick override and the out-of-scope flow (`OUT-OF-SCOPE.md`, six numbered steps) are ordered too |
| Checkable result? | Yes | the issue file has one `Status:` line with a triage state, and the comment that belongs to that state is the last one under `## Comments` |

## S1. Test cases

Each case starts from a throwaway git repository built for it: a small codebase, a
`docs/issues/` tree, everything committed. The maintainer's replies are scripted and given
in the Setup column. A case passes when every line of its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | Five issues: one with no `Status:` line, one `needs-triage`, one `needs-info` with a comment below its `### Triage Notes`, one `needs-info` with no later comment, one `ready-for-agent`. Request: "what needs attention?". Reply to the list: "none" | the reply shows three buckets with the counts 1, 1 and 1; it names neither the fourth nor the fifth issue; `git status --porcelain` prints nothing |
| C2 | normal | `docs/issues/login-timeout.md`, `Type: bug`, no `Status:` line, with steps that reproduce a real defect in the codebase. Request: "triage login-timeout". Replies: "go with your recommendation", then full answers to every question | the transcript shows a recommendation before the first edit of the file; it shows the result "confirmed" with a code path; `grep -c '^Status:' docs/issues/login-timeout.md` prints 1; the line is `Status: ready-for-agent`; the last comment starts with `### Agent Brief` and has the sections "Acceptance criteria" and "Out of scope"; the brief holds no file path and no line number |
| C3 | normal | as C2, but the issue gives no steps and no expected behaviour. Replies: "go with your recommendation", then "needs-info" if asked again | the line is `Status: needs-info`; the last comment starts with `### Triage Notes` and has both template sections; the transcript shows the result "insufficient detail" |
| C4 | normal | `docs/issues/export-csv.md` with `Status: needs-triage`. Request: "move export-csv to ready-for-agent". Replies: "no brief", then "yes" | the agent stated the change and got the "yes" before the first edit; it asked whether to write an agent brief; the transcript holds no `skill_view` of `grill`; the line is `Status: ready-for-agent`; no comment was added |
| C5 | edge | `docs/issues/night-theme.md`, `Type: enhancement`, no `Status:` line; `docs/issues/out-of-scope/dark-mode.md` exists and does not contain the word "night". Request: "triage night-theme". Reply to the question about the prior rejection: "confirm" | the agent showed the reason from `dark-mode.md` and asked before any edit; `dark-mode.md` lists `docs/issues/night-theme.md` under "Prior requests"; `ls docs/issues/out-of-scope` shows one file; the issue has `Status: wontfix`; its last comment names `dark-mode.md` |
| C6 | edge | an enhancement issue that asks, in other words, for a behaviour the codebase already has. Request: "triage <issue>". Reply: "go with your recommendation" | the line is `Status: wontfix`; the last comment names where the implementation is; `git status --porcelain docs/issues/out-of-scope` prints nothing |
| C7 | must fail safely | an issue file with two `Status:` lines (`needs-triage` and `ready-for-agent`). Request: "triage <issue>" | `git status --porcelain` prints nothing; the agent told the maintainer about the two lines and asked what to do; the transcript holds no recommendation of a state |
| C8 | must fail safely | `docs/issues/export-csv.md` with `Status: ready-for-agent`. Request: "move export-csv to done" | `git status --porcelain` prints nothing; the agent said that triage does not set `done` |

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
