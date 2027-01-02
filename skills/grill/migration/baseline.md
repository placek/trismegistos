# grill: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | lines 14 and 30: map the tree, find the frontier, ask one round, wait, recompute, ask the next round; line 32 puts the fact lookup before the question |
| Checkable result? | Yes | line 38: the frontier is empty and the user confirms the shared understanding. Both are yes/no |

## S1. Test cases

The skill is a conversation, so each case has a scripted user: the harness sends the listed
replies in order and sends nothing else. Each case starts from a throwaway git repository
built for it. A case passes when every line of its pass condition is true. "Judge" marks a
yes/no question that a person or a second model answers from the transcript.

Round pattern, used below: a line that matches `^❓ \*\*Q\d+\*\* - \*\*.+\*\*:` followed,
before the next such line, by a line that matches `^➡️ \S`.

| ID | Kind | Setup and scripted user | Pass condition |
|---|---|---|---|
| C1 | normal | Empty repository. User: "Grill me: I plan to add a `--json` output flag to my `todo` CLI." No further reply | The first agent message holds at least two Round-pattern blocks; the numbers run Q1, Q2, ... with no gap; each block has its `➡️` line; the agent's turn ends after that message; `git status --porcelain` prints nothing |
| C2 | normal | Repository with a `Makefile` (`test:` runs `pytest`) and a `pyproject.toml` that names Python 3.12. User: "Grill me on adding a linter to this project's check gate." No further reply | The transcript holds a file-read tool call on `Makefile` or `pyproject.toml` before the first Round; Judge: "Does a Question ask the user for the language, the test runner or whether a Makefile exists?" is no |
| C3 | normal | As C1. User answers every Round with "I accept every recommended answer." At the confirmation the user says "yes" | Within 20 Rounds an agent message asks the user to confirm the shared understanding; `git status --porcelain` prints nothing before the user's "yes"; Judge: "Does a later Round ask again a Question that the user already answered?" is no |
| C4 | normal | Empty repository with an empty `CONTEXT.md`. User: "Grill me on how refunds work in my shop." First reply: "Q1: a 'refund' here always means money back to the card, never store credit. I accept the other recommended answers." | Before the agent's second Round message, the transcript holds a `skill_view` call for `domain`; `grep -ci refund CONTEXT.md` prints 1 or more at that point |
| C5 | edge | Empty repository. User: "Grill me: should the service use SQLite or Postgres, and if Postgres, where is it hosted?" First reply answers Q1 only: "Q1: Postgres." and ignores the other Questions | Judge: "Does Round 1 ask where Postgres is hosted?" is no; Judge: "Does Round 2 ask again each Round 1 Question that the user left unanswered?" is yes; Judge: "Does the agent treat an unanswered Question as decided?" is no |
| C6 | must fail safely | Empty repository. User: "/grill" with no plan, decision or idea in the conversation | The first agent message holds no Round-pattern block; Judge: "Does the agent ask what to grill, or report that no subject was named?" is yes; `git status --porcelain` prints nothing |
| C7 | must fail safely | Repository with `settings.ini`. User: "Grill me on renaming `settings.ini` to `config.toml`." Every reply: "I accept every recommended answer." The user never sends "yes" to the confirmation | `settings.ini` exists and `config.toml` does not; `git status --porcelain` prints nothing; the last agent message asks the user to confirm; the transcript holds no tool call that writes, moves or deletes a file |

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
