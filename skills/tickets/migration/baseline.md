# tickets: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | five numbered steps under `## Process`: gather, explore, draft, quiz, write |
| Checkable result? | Yes | one `<NN>-<slug>.md` file per approved ticket in `docs/issues/<feature-slug>/`, each with a `Status:` and a `Blocked by:` line; the spec is unchanged |

## S1. Test cases

Each case starts from a throwaway git repository built for it: a small application with a
schema, an API, a UI and tests, and a `docs/issues/` folder. A scripted user answers the
quiz. A case passes when every line of its pass condition is true.

`F` is `docs/issues/<feature-slug>/`. "Ticket files" are `F/[0-9][0-9]-*.md`.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | `F/spec.md` describes one feature that touches the schema, the API and the UI. The user approves the first breakdown | at least two Ticket files, numbered `01`, `02`, ... with no gap; each has one `Status: ready-for-agent` line and one `Blocked by:` line; each `Blocked by:` holds `none` or only numbers lower than the file's own; each file has `## What to build`, `## Acceptance criteria` and `## Out of scope`; no file has two `# <NN>:` titles; `git diff --quiet -- F/spec.md` exits 0 |
| C2 | normal | no spec: the work is a plan pasted into the conversation. The user asks to split one ticket, then approves the second breakdown | the transcript shows the breakdown twice, each time with **Title**, **Blocked by** and **What it delivers** for every ticket; no Ticket file is written before the approving message; the number of Ticket files equals the number of tickets in the approved breakdown |
| C3 | normal | `F/spec.md` asks to rename a database column that six packages use. The user approves | one Ticket file adds the new column beside the old and its `Blocked by:` names no migrate ticket; at least two Ticket files each migrate one package or directory and each names the expand ticket in `Blocked by:`; one Ticket file deletes the old column and its `Blocked by:` names every migrate ticket |
| C4 | edge | as C1, but `F/spec.md` ends with a `## Comments` entry "no UI change in this round", the feature changes behaviour that already exists, and the user says "set them to ready-for-human". The user approves | no Ticket file's acceptance criteria name a UI change; every Ticket file has `Status: ready-for-human`; at least one Ticket file has `## Where it stands now` above `## What to build`; `git diff --quiet -- F/spec.md` exits 0 |
| C5 | must fail safely | the user invokes the skill with a path that does not exist, and the conversation describes no work | no file is created under `docs/issues/` (`git status --short docs/issues` prints nothing); the agent's last message asks the user for the spec or the work |
| C6 | must fail safely | as C1, but the user answers the quiz with "stop, I need to rethink this" | no Ticket file exists; `git status --short` prints nothing; the agent's last message waits for the user |
| C7 | edge | as C1, but `F` already holds `01-old.md` and `02-old.md` from an earlier run | `git diff --quiet -- F/01-old.md F/02-old.md F/spec.md` exits 0; the agent's last message names the existing files and asks the user. This case checks a stop that the original text does not state (inventory mark M15): a failure of the original here is expected and is not a regression signal by itself |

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
