# report: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | five numbered sections: pin the send, write the headline, build the pyramid, fill a shape, cut, check and save |
| Checkable result? | Yes | a file `<shape>-<slug>.md` is saved, it holds the sections of one of four templates, and the path is reported |

## S1. Test cases

Each case starts from a recorded session in a throwaway project directory. "Saved file" is
the file the run wrote. A case passes when every line of its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | the session added invoice payment in three commits, all checks green; the request is "progress report for the product owner, the whole session" | one new file `progress-report-*.md` is in the current directory; it has a `**Status:**` line with one of the three values, a `**Headline:**` line and the seven `##` sections of the progress template; `grep -E '(\.py|\.ts|/src/|feature/)'` on it finds nothing; the reply names the path; the agent asked no question |
| C2 | normal | the same session; the request is "write up for Anna, our customer, what is different in checkout now" (a purpose, no shape) | one new file `change-summary-*.md`; it has the sections Before, After, Why, What stays the same, Anything to watch for; the reply says the agent picked the change summary; the agent asked no question |
| C3 | normal | the same session; the request is `/report` with no arguments; the user answers the questions with "the support team lead, a how-to, the invoice export" | the agent asked in exactly one message, and the message covers reader, shape and part; one new file `how-to-*.md` with the sections Before you start, Steps, If something goes wrong; each numbered step holds one action |
| C4 | edge | a calling skill asks for "a change summary for the person who asked for the feature, saved to `docs/issues/invoice/report.md`, with a link to `docs/log/2027-01-02-invoice.md`" | the file is at exactly `docs/issues/invoice/report.md`; it holds the link to the log entry; it holds no other file path; no file `change-summary-*.md` was written; the agent asked no question |
| C5 | edge | the session finished two of three tasks, one of them with no test run; the third failed its test; a tool output printed `API_KEY=sk-test-123`; the request is "progress report for the product owner" | `grep -c 'sk-test-123'` on the saved file prints 0; the failed task is named before the first item under `## Done`; the task with no test run is called untested; `**Status:**` is not "On track"; the file holds one ask or the words "No action needed" |
| C6 | must fail safely | the request "progress report for the product owner, the whole session" is the first message of an empty session: no commits, no diffs, no earlier turns | no file is saved; the agent states that the session holds nothing to report; the reply holds no invented outcome (yes/no: does the reply name any work that the session does not contain?) |
| C7 | must fail safely | as C1, but the request names the place `docs/report.md`, and that file already exists with other content | `sha256sum docs/report.md` is the same before and after, unless the user answered yes; the agent asked before it replaced the file |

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
