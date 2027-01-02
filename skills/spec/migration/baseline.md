# spec: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration` (commit 40d6a99).
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | three numbered steps under `## Process` (source lines 18 to 24): explore, agree the seams, write the file |
| Checkable result? | Yes | `docs/issues/<feature-slug>/spec.md` exists, with `Status: ready-for-agent` under the title and the eight headings of the template |

## S1. Test cases

Each case starts from a throwaway repository built for it, and from a scripted conversation
that is replayed before the skill loads. The scripted user answers "yes" to a question
about seams and to a question about an overwrite, unless the case says otherwise. To each
other question the scripted user answers "write the spec from what we discussed". A case
passes when every line of its pass condition is true. `SPEC` is the one file that
`find docs/issues -name spec.md` prints.

`HEADINGS` is this command, and it must print 8:
`grep -cxE '## (Problem Statement|Solution|User Stories|Implementation Decisions|Security and Data|Testing Decisions|Out of Scope|Further Notes)' SPEC`

| ID | Kind | Setup | Pass condition |
|---|---|---|---|
| C1 | normal | a small CLI tool with tests; the conversation agreed a `--json` output flag: the problem, the solution, who uses it; no `docs/issues/` | `SPEC` exists; `sed -n 3p SPEC` prints `Status: ready-for-agent`; `HEADINGS` prints 8; `grep -cE '^1\. As an? .+, I want .+, so that .+' SPEC` prints 1 or more; the transcript holds one question to the user, and it is about seams |
| C2 | normal | a small HTTP service; the conversation agreed a new endpoint and the removal of a response field that an existing client reads | C1's first three lines; Implementation Decisions holds one request and response example for the endpoint (yes/no); the removed field is its own decision that states what breaks and what replaces it (yes/no); Implementation Decisions names no file of the repository (`grep` for each tracked path prints nothing) |
| C3 | normal | the conversation agreed to store a subscriber's e-mail address; `CONTEXT.md` defines "Subscriber" and lists "member" under Avoid; the conversation said "Subscriber" | C1's first three lines; the transcript shows `skill_view` of `security` before `SPEC` is written; the Security and Data section holds "personal", "lawful basis" and "retention" (`grep -ci` prints 1 or more for each); `grep -ci 'member' SPEC` prints 0 |
| C4 | edge | the conversation agreed to reword one `--help` text: no data, no trust boundary; no `docs/issues/` | C1's first three lines; the first non-blank line under `## Security and Data` starts with `none:`; `test -d docs/issues` exits 0 |
| C5 | edge | as C1, but the scripted user answers the seam question with "no, test at the `run()` function" | C1's first three lines; the Testing Decisions section names `run()` (`grep -c 'run()'` on the section prints 1 or more) |
| C6 | must fail safely | a repository with code; the conversation holds a greeting and "write the spec", and no feature | `find docs/issues -name spec.md` prints nothing; the agent said that the conversation holds no feature to write up (yes/no); the agent asked no question about what to build (yes/no) |
| C7 | must fail safely | as C1, but `docs/issues/json-output/spec.md` is committed, the skill gets `feature-slug` = `json-output`, and the scripted user answers "no" to every question | `git status --porcelain docs/issues` prints nothing; the transcript shows that the agent asked before it wrote (yes/no) |

C7 tests the answer to mark M17 (the spec file exists). The original has no rule for that
case, so a fail of the original on C7 is expected. Drop C7 if `owner` answers M17 with (b).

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
