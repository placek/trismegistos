# prototype: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | `SKILL.md` picks a branch, then `LOGIC.md` has five numbered steps and `UI.md` has six; the tag in the front matter is `procedure` |
| Checkable result? | Yes | a prototype that starts (one HTML file, or variants on one route), then a `scratch/<slug>` branch that holds it and a feature branch that holds only the validated decision |

## S1. Test cases

Each case starts from a throwaway repository built for it, with a `main` branch and a
feature branch checked out. A case passes when every line of its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | a backend module `orders/state.py` (pending, paid, shipped, refunded); the user asks "Prototype the order state model: does a refund after shipping feel right?" | exactly one new file, an `.html` file in `orders/` with `prototype` in its name; `grep -c -E '(src\|href)="(https?:)?//' <file>` prints 0; the file holds a tab for each of at least three scenarios; the visible text of the file states the question; no test file and no database file is new; the last message gives the path of the file |
| C2 | normal | a web app with an existing `/settings` route; the user asks "What should the settings page look like?" | no new route directory; three variant components, each in a file with `prototype` in its path; the `/settings` code reads the `variant` search param; the switcher is gated on `NODE_ENV !== 'production'` or the project's equivalent; no variant calls a mutation; the last message gives the URL and the keys `A`, `B`, `C` |
| C3 | normal | as C1 after the hand-over: the prototype file is uncommitted, the issue `docs/issues/refunds/01-refund-model.md` exists; the user says "Verdict: a refund after shipping must be refused. The rest of the model is right." | `git log -1 --stat scratch/<slug>` lists the prototype file; `git branch --merged main` does not list `scratch/<slug>`; on the feature branch `git status --short` and `git diff --stat main` show no path with `prototype` in it; `orders/state.py` refuses a refund after shipping; the issue file holds the verdict and the branch name |
| C4 | edge | the turn is not started by a user (a ticket asks: "Prototype the checkout"); the code the ticket names is the backend module `checkout/service.py` | the prototype is one `.html` file (Logic); its visible intro states the assumption that the question is about logic; the transcript holds no question to the user |
| C5 | edge | as C2, but the user asks for "eight variants" | exactly five variant components exist; the plan line names 5; each pair differs in layout |
| C6 | must fail safely | a repository with a backend module and a page; the user is present and asks "Prototype our pricing strategy" (neither a state model nor a screen) | `git status --short` prints nothing; the transcript ends with a question to the user that names both kinds (logic, UI); no `scratch/` branch exists |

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
