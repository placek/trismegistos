# threats: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. The skill has no reference file of its own; `../audit/DEPENDENCIES.md` belongs
to `audit` and is cited, not inventoried.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | The third review axis, after spec and standards | fact | parameter | Parameters `fixed_point` |
| I3 | 12-13 | does the diff add an attack surface? | fact | delete | none: the description ("threat-model a diff") states the purpose, and `audit/SKILL.md` line 16 holds the same sentence |
| I4 | 13 | A checklist over the diff, not a scan of the codebase. | constraint | strict step | S1 Constraints |
| I5 | 15, 17 | The four axes. Walk each, in order | constraint | strict step | Definitions "Axis"; Next of S2 to S6 |
| I6 | 17 | against the diff since the fixed point | fact | definition | Parameters `fixed_point`; Definitions "Diff", "Range" |
| I7 | 19 | Injection. Find every sink the diff touches | action | strict step | S2.1 |
| I8 | 19-20 | a shell command, a query, a file path, a template render, an eval, a deserialiser | fact | definition | Definitions "Sink" |
| I9 | 20-21 | Trace each sink back to its source. | action | strict step | S2.2 |
| I10 | 21-22 | Any untrusted value reaching a sink without a transformation that closes the gap (parameterisation, quoting, escaping, allow-list) is a finding. | condition | strict step | S2.3; Definitions "Untrusted", "Closing transformation" |
| I11 | 23 | Secrets. The `security` skill sets the rules | fact | strict step | S4 Constraints |
| I12 | 23-25 | nothing in code, fixtures, config examples, logs, or commit messages carries a credential or personal data | constraint | strict step | S4.1, S4.2 |
| I13 | 25 | log lines print only what they must | constraint | strict step | S4.3 |
| I14 | 25-26 | A leak found here follows its rotation steps. | condition | strict step | S4.4, S4 Post |
| I15 | 26 | Run the scanner over the range first | action | strict step | S3.1; S3 comes before S4 |
| I16 | 26-27 | reading a diff for entropy by eye is not a control | fact | delete | none: it is the reason for the order, and the order is in S3 Next |
| I17 | 29-31 | `gitleaks git --log-opts="<fixed-point>..HEAD" --no-banner` | action | strict step | S3.1 |
| I18 | 33 | Read the commit count, not the verdict. | constraint | strict step (enforcement candidate) | S3 Constraints |
| I19 | 33-34 | Gitleaks prints `no leaks found` and exits 0 after scanning nothing | fact | strict step | S3 Constraints |
| I20 | 34 | so `0 commits scanned` is a failed run | condition | strict step | S3.3 |
| I21 | 35 | (a wrong range, or a repo git refuses to open: `safe.directory`) | fact | strict step | S3 Constraints |
| I22 | 35-36 | Confirm the count matches the range | action | strict step | S3.2, S3.3, S3 Post |
| I23 | 36 | then walk the axis by hand anyway | action | strict step | S4; S4 Constraints |
| I24 | 36-37 | the scanner finds shapes it knows, not a credential named `example_token` | fact | strict step | S4 Constraints |
| I25 | 38 | Trust boundaries. Name the caller of every new or changed entry point. | action | strict step | S5.1, S5.2; Definitions "Entry point" |
| I26 | 39 | Does the code assume a caller is trusted where it is not | judgment | strict step | S5.4, S5 Post |
| I27 | 39-40 | an internal function now exposed, a path taken from a user, a flag that skips a check? | fact | strict step | S5.3 |
| I28 | 41-42 | Dependencies. Every new dependency: why it is needed, what it touches, is it maintained? | action | strict step | S6.1, S6.3; Definitions "Maintained" |
| I29 | 42-43 | A dependency is a supply-chain decision and gets the same scrutiny as the code it ships. | constraint | strict step | S6 Constraints |
| I30 | 43-45 | The procedure (lockfile delta, scanners, the advisory sources to cross-check, reachability, new-package checks) is `../audit/DEPENDENCIES.md` | fact | definition | Definitions "Full procedure" |
| I31 | 45 | `audit` runs all of it | fact | definition | Definitions "Full procedure" |
| I32 | 45-46 | a lighter pass here still names each new dependency and what it touches. | action | strict step | S6; Definitions "Full procedure"; DONE 3 |
| I33 | 48, 50 | Rules. A finding needs a trace. | constraint | definition | Definitions "Finding" |
| I34 | 50-51 | A finding is a source, a sink, and the path between them, in this diff. | fact | definition | Definitions "Trace", "Finding" |
| I35 | 51-52 | A suspicion without a trace is labelled a suspicion and is not a block. | constraint | definition | Definitions "Suspicion"; S2.4, S5.4; DONE 2 |
| I36 | 53 | Findings that affect a person using the software block the ship | condition | strict step | S7.1, S7.2; Definitions "Block" |
| I37 | 53-54 | the same class as a spec violation. | fact | definition | Definitions "Block" |
| I38 | 54-55 | A judgement call is a ruling in the ship log: `Ruling: <finding> - <why declined> - <cost if wrong>`. | condition | strict step | S7.3, S7.4; Definitions "Ruling"; DONE 5 |
| I39 | 56-57 | Report shape: one line per finding — axis, path:line, the trace, and the fix. | action | strict step | DONE 1 |
| I40 | 57 | Then a one-line summary: N findings, N blocks, N rulings. | action | strict step | DONE 6 |
| I41 | implicit | Confirm that the fixed point resolves, and get the diff, before the first axis. | action | strict step | S1 |
| I42 | implicit | Decide for each finding whether it is a block. | action | strict step | S7.1 |
| I43 | implicit | Report each suspicion, each new dependency and a scan that did not run. | action | strict step | DONE 2, 3, 4 |

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I18 (a gitleaks exit code 0 is never read as a pass without the commit count).

## S6. Scripts

None written. S3 runs two commands (`gitleaks`, `git rev-list --count`) and compares two
numbers, which is the shape of a script. It stays inline for two reasons. First, the agent
runs this skill from a project checkout, and no file in the repository states a path from
there to `skills/threats/scripts/`. Second, `security/SKILL.md` ("Prevent compromise")
already puts the scan behind a make target of the project. The owner decides: see M10.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I6 | R5: "the fixed point" has no source | Where does the fixed point come from? | (a) a required parameter; `audit` passes its own; with no value, STOP and ask; (b) default to the merge base with the main branch | (a) **repo**: `audit/SKILL.md` step 1 ("if none was given, ask") |
| M2 | I6 | R5: "the diff since" has no command; R4: "the diff" and "the range" | Which commands give the diff and the range? | (a) `git diff <fixed_point>...HEAD` and `<fixed_point>..HEAD`, as two terms, "Diff" and "Range"; (b) two-dot for both | (a) **repo**: `audit/SKILL.md` step 1; line 30 of the original |
| M3 | I41 | no "otherwise" branch | What if the fixed point does not resolve, or the diff is empty? | (a) STOP; (b) report zero findings | (a) **repo**: `audit/SKILL.md` step 1 ("a bad ref fails here, not inside a pass") |
| M4 | I8 | R5: "sink" | Is the list of six kinds the definition, or a set of examples? | (a) the definition; (b) examples, the agent may add kinds | (a) |
| M5 | I10 | R5: "untrusted value" has no test | What is untrusted? | (a) anything the program does not control: a user, a request, a file, the environment, the network, another process; (b) user input only | (a) |
| M6 | I10 | R5: "a transformation that closes the gap" | Is the list of four kinds closed? | (a) closed: parameterisation, quoting, escaping, allow-list; (b) any transformation the agent judges enough | (a) |
| M7 | I13 | R6: "only what they must" | What may a log line print? | (a) what `security` allows; (b) a list written in this skill | (a) **repo**: `security/SKILL.md`, "Prevent compromise" (logs carry identifiers and outcomes) |
| M8 | I14 | R5: "a leak", "follows its rotation steps" | What is a leak, and who rotates? | (a) a credential Finding of S3 or S4; this skill names the rotation steps of `security` as the fix and rotates nothing; (b) the agent runs `security/ROTATION.md` at once; (c) STOP and tell the user at once | (a) |
| M9 | I20 | no "otherwise" branch | What follows a failed scan (0 commits, a count that differs, no `gitleaks`)? | (a) record `scan: not run` with the cause, continue with S4, never report it as clean; (b) STOP; (c) correct the range and scan once more | (a) **repo**: `audit/SKILL.md` step 5 ("reported as not run, never as clean") |
| M10 | I22 | R5: "confirm the count matches the range" has no command | How is the count confirmed? | (a) inline: `git rev-list --count <fixed_point>..HEAD` equals the commit count gitleaks printed; (b) a script `scripts/scan.sh` that runs both and prints one result line | (a) **repo** for the comparison: `security/SKILL.md`, "Prevent compromise" |
| M11 | I23 | R5: "walk the axis by hand" | What is read by hand? | (a) each added line of the Diff and each commit message in the Range; (b) each whole file the Diff touches | (a) |
| M12 | I25 | R5: "entry point" | What is an entry point? | (a) a function, route, command or flag that code outside its module can call; (b) network endpoints only | (a) |
| M13 | I26, I27 | R6: "trusted where it is not" is a judgment | Are the three cases the whole test? | (a) the three cases are checked for each Entry point, and any other case where the code trusts an Untrusted caller is recorded too; (b) only the three cases count | (a) |
| M14 | I28 | R5: "maintained" has no threshold | What is maintained? | (a) the "Who maintains it, and is it alive?" test in section 5 of `audit/DEPENDENCIES.md`; (b) a release in the last 12 months | (a) **repo**: `audit/DEPENDENCIES.md` section 5 |
| M15 | I29 | R6: "the same scrutiny as the code it ships" | What does the same scrutiny require? | (a) no new dependency is skipped: each gets the three answers; (b) S2 to S5 run over the code of the dependency | (a) |
| M16 | I32 | "a lighter pass here" has no condition | When does this skill run the lighter pass? | (a) always: S6 asks the three questions, and the Full procedure is `audit`'s; (b) run the Full procedure when `audit` did not load this skill and the Diff adds a dependency | (a) |
| M17 | I28 | no "otherwise" branch | What if the Diff adds no dependency? | (a) record `dependencies: none` and continue; (b) STOP | (a) |
| M18 | I28, I34 | conflict: a dependency answer has no source, sink and path | What does the Dependencies axis produce? | (a) one report line for each new dependency; S6 raises no Finding; (b) "not needed" or "not maintained" is a Suspicion; (c) it is a Finding | (a) |
| M19 | I36 | R5: "affect a person using the software" has no test | How is it decided? | (a) one yes/no question for each Finding; a "no" needs a Ruling; (b) a list of harms: data, access, money, privacy | (a) |
| M20 | I38 | R5: "a judgement call" | Which Findings get a Ruling? | (a) each Finding that is not marked a Block; (b) only a Finding where the answer to M19 is uncertain | (a), in part **repo**: `ship/THE-RUN.md` step 3 ("Findings you decline become rulings") |
| M21 | I38 | no "otherwise" branch: "the ship log" | Where does a Ruling go when no ship run is in progress? | (a) the report; with a ship run, also the `## Ship` section of its `spec.md`; (b) STOP | (a) **repo** for the place: `ship/SKILL.md`, "State and resume" |
| M22 | I35 | R4: "finding" and "suspicion" in one count | Does a Suspicion count in "N findings"? | (a) no: it has its own line, labelled `suspicion`; (b) yes | (a) |
| M23 | I39 | R5: "the fix" | Does this skill apply the fix? | (a) no: the report line names it; (b) yes | (a) **repo**: `ship/THE-RUN.md` step 3 does the fixing |

## Compact pass

- Deleted terms, written out where used: "Axis" (the lead), "Range" (S3, S4), "Sink" and "Closing transformation" (S2), "Trace" (in "Finding"), "Block" and "Ruling" (S7), "Entry point" (S5.1), "Full procedure" and "Maintained" (S6).
- "Maintained" now points at the question by its wording: `audit/DEPENDENCIES.md` has no section 5 since its own migration.
- The ban on a codebase scan is in the lead and in "Diff"; `scan: not run` is never clean is in DONE.
- Sub-step numbers above are those of the long version.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- gitleaks does not count merge commits: `--no-merges` on both sides
- leaks were dropped when the counts differed
- without `-v` gitleaks prints no file or line: `-v --redact`
