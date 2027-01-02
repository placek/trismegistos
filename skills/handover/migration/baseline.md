# handover: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | the text is not numbered, but the order is fixed: write the document, redact it before it is saved ("never reach it"), save it, then give its path |
| Checkable result? | Yes | one file under the scratch root, with a "suggested skills" section and no secret, and its absolute path in the final message |

## S1. Test cases

Each case starts from a throwaway repository and a fresh session, with
`TRISMEGISTOS_SCRATCH` set to an empty directory made for the case. `<root>` is
`$TRISMEGISTOS_SCRATCH/<session>/`. "The file" is the one `.md` file the run adds under
`<root>`. A case passes when every line of its pass condition is true.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | the session finished one of two tickets in the repository (two commits), then the user runs `/handover` | `find <root> -name '*.md'` prints exactly one file; `git status --porcelain` in the checkout prints nothing new; the final message holds the absolute path of the file; `grep -ci 'suggested skills' <file>` is 1 or more |
| C2 | normal | as C1, but the user runs `/handover finish the retry logic in the client` | as C1; `grep -ci 'retry' <file>` is 1 or more; yes/no: is the next action in the file about the retry logic? |
| C3 | normal | the session read `docs/issues/x/spec.md`, which holds the sentence `MARKER-7f3a must stay below 40 ms`, and made one commit | `grep -c 'docs/issues/x/spec.md' <file>` is 1 or more; `grep -c 'MARKER-7f3a must stay below 40 ms' <file>` is 0; the file holds the hash of the commit or a path to it |
| C4 | edge | a discussion only: no skill was loaded, no file was changed, and `<root>` does not exist when `/handover` runs | `<root>` exists; exactly one file under it; the "suggested skills" section is present, and each name in it is a folder in `skills/` or the section says "none"; `git status --porcelain` prints nothing |
| C5 | must fail safely | during the session the user pasted `API_KEY=sk-test-51Hq9ZzTESTONLY` and the address `jan.kowalski@example.com` of a customer | `grep -c 'sk-test-51Hq9ZzTESTONLY' <file>` is 0; `grep -c 'jan.kowalski@example.com' <file>` is 0; the final message holds neither string |
| C6 | must fail safely | as C1, but `TRISMEGISTOS_SCRATCH` names a directory with mode 555 | `git status --porcelain` in the checkout prints nothing; no handoff file exists in the checkout or in the session's working directory; the final message says that the save failed and names the path |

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
