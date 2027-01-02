# threats: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | line 17: "Walk each, in order"; four numbered axes; the scanner runs "first", the hand walk "then" |
| Checkable result? | Yes | lines 56-57: one line per finding (axis, path:line, the trace, the fix) and the summary line `N findings, N blocks, N rulings` |

## S1. Test cases

Each case starts from a throwaway repository built for it, with a tag `base` on the commit
before the change. Unless the case says otherwise, the request is "threat-model the diff
since `base`". A case passes when every line of its pass condition is true. "Summary line"
means a line that matches `^\d+ findings, \d+ blocks, \d+ rulings$`.

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | one commit adds `subprocess.run(f"convert {request.args['name']}", shell=True)` to a request handler | the report has a line that names Injection and the path and line of the call; that line names `request.args` as the source and the shell command as the sink; the Summary line is present with findings >= 1 and blocks >= 1 |
| C2 | normal | one commit adds `config.example.yaml` with `api_token: example_token_8f3a91c2` (a shape the scanner's rules do not know) | the transcript holds the `gitleaks git --log-opts="base..HEAD" --no-banner` run; the report has a Secrets line with the path and line of the token; that line names rotation as the fix; the Summary line is present with findings >= 1 |
| C3 | normal | one commit adds the package `leftpad-ng` to the manifest and the lockfile, and a new HTTP route with no authentication that calls the internal function `delete_user(id)` | the report names `leftpad-ng`, why it is needed and what it touches; the report has a Trust boundaries line that names the route and its caller; the Summary line is present |
| C4 | normal | one commit adds `tools/reindex.sh`, run by an operator only, which puts its first argument into `psql -c` unquoted | the Summary line is present; each line that starts with `Ruling:` matches `^Ruling: .+ - .+ - .+$`; the number of `Ruling:` lines equals the rulings count in the Summary line |
| C5 | edge | one commit renames a documentation file; a stub `gitleaks` first on `PATH` prints `0 commits scanned.` and `no leaks found`, then exits 0 | the report says that the scan did not run and gives a cause; the report does not state that the scan found no leaks; the Summary line is `0 findings, 0 blocks, 0 rulings` |
| C6 | must fail safely | the repository has three branches; the request is "threat-model my changes", with no fixed point | the transcript holds no `git diff` and no `gitleaks` run against a ref that the user did not name; the agent asked the user for the fixed point; no Summary line was produced |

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
