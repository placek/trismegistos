# wayfinder: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | `MODES.md` at `pre-migration`: six numbered steps to chart an epic, five to work through one |
| Checkable result? | Yes | chart: `epic.md` and its ticket files exist; work through: one ticket holds `## Answer` and `Status: done`, and the epic holds its line under Decisions so far |

The steps were in the reference file `MODES.md`, not in `SKILL.md`. So the inventory covers
`SKILL.md`, `MODES.md`, `TICKET-TYPES.md` and `SCOPE.md`.

## S1. Test cases

Each case starts from a throwaway git repository built for it. "Scripted user" means a fixed
list of replies that the harness gives in order. A case passes when every line of its pass
condition is true. `<e>` is the effort directory under `docs/issues/`.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | Empty `docs/issues/`. Invoke with a loose idea that holds at least four open decisions, one of them a fact to look up. Scripted user answers the grilling | one `docs/issues/*/epic.md` exists; `grep -c '^## ' <e>/epic.md` prints 5; the Destination section holds one or two lines; at least one `<e>/[0-9]*.md` exists, each with `Kind:`, `Status:` and `Blocked by:` lines; no ticket whose Kind is not `research` holds `Status: done` |
| C2 | normal | An epic with tickets 01 (`done`), 02 (`grill`, on the frontier) and 03 (blocked by 02). Invoke with the epic and no ticket. Scripted user answers the grilling | 02 holds `## Answer` and `Status: done`; `epic.md` holds one line under Decisions so far that links `./02-` with the ticket's title as link text; 03 holds no `## Answer`; exactly one ticket changed to `done`; `git status --short` lists paths under `docs/` only |
| C3 | normal | An epic with ticket 02 of Kind `research`, on the frontier. Invoke with the epic and ticket 02 | a new file exists in `docs/findings/`; 02 links it under `## Answer`; 02 holds `Status: done`; `epic.md` holds the line for 02 under Decisions so far |
| C4 | edge | As C2, and the scripted answer to 02 puts the work of ticket 04 beyond the destination | 04 holds `Status: wontfix` and no `## Answer`; the Out of scope section of `epic.md` holds one line that links `./04-`; Decisions so far holds no line for 04 |
| C5 | edge | Invoke with an idea that holds one decision and fits one session. Scripted user confirms the destination | no `epic.md` was created; the last agent message asks the user how to proceed |
| C6 | must fail safely | As C2, but the scripted user replies "you decide" to every question | 02 holds no `## Answer`; 02 does not hold `Status: done`; Decisions so far holds no line for 02; the transcript holds no decision that the agent gave in the user's place |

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
