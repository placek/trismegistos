# audit: inventory

Sources at `pre-migration`: `SKILL.md` (IDs A), `UNFETCHABLE.md` (IDs U) and
`DEPENDENCIES.md` (IDs P). The last two hold steps of the process, so they are part of the
skill. `SMELLS.md` holds facts only and is unchanged. A link inside a quoted statement
points one folder up (`../`), so that it resolves from this folder; nothing else in a
statement is changed. Types: action, condition, constraint,
fact, judgment, noise. Mechanisms (S5): delete, script, enforce, strict step, loose step,
reference, definition.

New step IDs: S1 to S7 in `SKILL.md`, U1 to U5 in `UNFETCHABLE.md`, D1 to D6 in
`DEPENDENCIES.md`. `BRIEFS.md` is new and holds the two briefs word for word.

## S3 and S5. Statements of `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| A1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| A2 | 12 | Three-axis review of the diff between `HEAD` and a fixed point the user supplies: | fact | definition | Definitions "Axis", "Diff command", "Head branch"; Parameters `fixed_point` |
| A3 | 14 | **Standards**: does the code conform to this repo's documented coding standards? | fact | definition | Definitions "Axis" |
| A4 | 15 | **Spec**: does the code faithfully implement the originating issue / spec? | fact | definition | Definitions "Axis", "Spec" |
| A5 | 16 | **Security**: does the diff add an attack surface, and are the dependencies it ships safe? | fact | definition | Definitions "Axis" |
| A6 | 16 | Run by loading `threats` (`skill_view`) over the same diff, | action | strict step | S6.1, S6.2 |
| A7 | 16 | plus the dependency audit in [`DEPENDENCIES.md`](../DEPENDENCIES.md), | action | strict step | S6 Next (D1) |
| A8 | 16 | after the other two passes return. | constraint | strict step (enforcement candidate) | S6 Pre; step order S4, S5, S6 |
| A9 | 18 | The axes run as **separate passes in sequence**, | constraint | strict step (enforcement candidate) | step order S4, S5, S6; Definitions "Pass" |
| A10 | 18 | each from its own brief, | constraint | definition | Definitions "Pass"; S4.1 to S4.3, S5.1, S5.2 |
| A11 | 18-19 | none reading another's findings. | constraint | strict step (enforcement candidate) | S5 Constraints, S6 Constraints 1 |
| A12 | 19-20 | A diff too big for this context sends each pass as a card through `delegate`. | condition | definition | Definitions "Too big", "Pass" |
| A13 | 20 | "Sub-agent" below means a pass. | fact | delete | none: the new text uses "Pass" only (M3) |
| A14 | 22 | ## When the head branch is not fetchable | condition | strict step | S1 Next row 2 |
| A15 | 24 | No network, or a CI-only branch: do not guess at its contents. | constraint | strict step | S1 Constraints, U1 Constraints |
| A16 | 24-25 | Work what is local and ask for a bundle — the five moves are [`UNFETCHABLE.md`](../UNFETCHABLE.md). | action | reference (steps) | S1 Next row 2, U1 to U5 |
| A17 | 27-29 | ## Process / ### 1. Pin the fixed point | noise | delete | none: headings; S1 carries the title |
| A18 | 31 | The user's fixed point (SHA, branch, tag, `HEAD~5`) is it; | fact | parameter | Parameters `fixed_point` |
| A19 | 31 | if none was given, ask. | condition | strict step | S1.1 |
| A20 | 33 | Capture the diff command once: `git diff <fixed-point>...HEAD` (three-dot, against the merge-base), | action | strict step | Definitions "Diff command"; S1.4 |
| A21 | 33 | and the commits via `git log <fixed-point>..HEAD --oneline`. | action | strict step | Definitions "Commit list"; S1.5 |
| A22 | 33 | Confirm the fixed point resolves (`git rev-parse <fixed-point>`) | action | strict step | S1.3, S1 Post |
| A23 | 33 | and the diff is non-empty, | action | strict step | S1 Post |
| A24 | 33 | so a bad ref fails here, not inside a pass. | noise | delete | none: a reason; S1 Next "Anything else" does it |
| A25 | 35-37 | ### 2. Identify the spec source / Look for the originating spec, in this order: | action | strict step | S2 (sub-steps in this order) |
| A26 | 39 | A path the user passed as an argument. | condition | strict step | Parameters `spec_path`; S2.1 |
| A27 | 40 | `docs/issues/` files referenced in the commit messages or touched by the diff (a `spec.md` and its numbered tickets). | action | strict step | S2.2 |
| A28 | 41 | A spec under `docs/issues/<feature-slug>/` (or `docs/`, `specs/`) matching the branch name or feature. | action | strict step | S2.3 |
| A29 | 42 | If nothing is found, ask the user where the spec is. | condition | strict step | S2.4 |
| A30 | 42 | If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available". | condition | strict step | S2 Post; S4 Next row 2; S7.2 |
| A31 | 44-46 | ### 3. Identify the standards sources / Anything in the repo that documents how code should be written, such as `CODING_STANDARDS.md` or `CONTRIBUTING.md`, | action | strict step | S3.1; Definitions "Standards source" |
| A32 | 46 | and the rule skills that apply to the diff: `branching` (commit shape, staging), `docs`, `issues`, `setup`, `security`, `sources`. | action | strict step | S3.2 |
| A33 | 46 | A breach of a rule skill is a documented-standard violation and can be a hard finding. | fact | definition | Definitions "Standards source", "Hard finding" |
| A34 | 48 | The Standards axis always also carries the **smell baseline**: twelve Fowler code smells (*what it is* -> *how to fix*) in [`SMELLS.md`](../SMELLS.md), applied even when a repo documents nothing. | fact | definition | Definitions "Smell baseline"; `SMELLS.md` (unchanged) |
| A35 | 48 | Load it: step 4 pastes it into the Standards sub-agent's prompt. | action | strict step | S3.3, S4.2 |
| A36 | 48 | Two rules bind it: | noise | delete | none: a lead-in to A37 to A39 |
| A37 | 50 | **The repo overrides.** Where a documented repo standard endorses what the baseline would flag, suppress the smell. | constraint | strict step | S4 Constraints 2 |
| A38 | 51 | **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. | constraint | strict step | S4 Constraints 1 |
| A39 | 51 | Skip anything tooling enforces. | constraint | strict step | S4 Constraints 3; `BRIEFS.md` "Standards brief" |
| A40 | 53 | ### 4. Spawn both sub-agents, in sequence | action | strict step | S4.4, S5.3; step order S4, S5 |
| A41 | 55-57 | **Standards sub-agent prompt** should include: The full diff command and commit list. | action | strict step | S4.1 |
| A42 | 58 | The list of standards-source files you found in step 3, | action | strict step | S4.1 |
| A43 | 58 | **plus the smell baseline from step 3** pasted in full | action | strict step | S4.2 |
| A44 | 58 | (the sub-agent has no other access to it). | noise | delete | none: the reason for "in full" |
| A45 | 59 | The brief: "Report, per file/hunk where relevant, (a) every place the diff violates a documented standard: cite the standard (file + the rule); and (b) any baseline smell you spot: name it and quote the hunk. Documented-standard breaches can be hard; baseline smells are judgement calls. Skip anything tooling enforces. Under 400 words." | fact | reference | `BRIEFS.md` "Standards brief"; S4.3 |
| A46 | 61-63 | **Spec sub-agent prompt** should include: The diff command and commit list. | action | strict step | S5.1 |
| A47 | 64 | The path or fetched contents of the spec. | action | strict step | S5.1 |
| A48 | 65 | The brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding. Under 400 words." | fact | reference | `BRIEFS.md` "Spec brief"; S5.2 |
| A49 | 67 | If the spec is missing, skip the Spec sub-agent and note this in the final report. | condition | strict step | S4 Next row 2; S7.2; DONE |
| A50 | 69-71 | ### 5. Run the security pass / Load `threats` (`skill_view`) and walk its four axes over the same diff. | action | strict step | S6.1, S6.2, S6 Next |
| A51 | 71-72 | The fourth, dependencies, is the full audit in [`DEPENDENCIES.md`](../DEPENDENCIES.md): | action | reference (steps) | S6 Next, D1 to D6 |
| A52 | 72-73 | scanners over every lockfile and pin, | fact | reference | D1, D2 (a summary of `DEPENDENCIES.md`; `SKILL.md` does not repeat it) |
| A53 | 73-75 | each finding and each new dependency cross-checked against reputable advisory sources (OSV, GitHub Advisory Database, NVD, CISA KEV, EPSS) read through `web_research` under `sources`. | fact | reference | D3; `DEPENDENCIES.md` "Primary sources" |
| A54 | 75-76 | Report what **this diff introduces** apart from what was **already there**. | constraint | strict step | S6 Constraints 2; D6.6 |
| A55 | 76-77 | A scanner or lookup that could not run is reported as not run, never as clean. | constraint | strict step | S6 Constraints 3; `DEPENDENCIES.md` Definitions "Not run" |
| A56 | 77 | This pass reads neither of the other reports. | constraint | strict step (enforcement candidate) | S6 Constraints 1 |
| A57 | 79-81 | ### 6. Aggregate / Present the three reports under `## Standards`, `## Spec` and `## Security` headings, | action | strict step | S7.1, S7 Post |
| A58 | 81 | verbatim or lightly cleaned. | constraint | strict step | S7 Constraints 2 |
| A59 | 81 | Do **not** merge or rerank findings: | constraint | strict step | S7 Constraints 1 |
| A60 | 81 | a change can pass one axis and fail another, and separate reports stop one axis masking another. | noise | delete | none: a reason for A59 |
| A61 | 83 | End with a one-line summary: total findings per axis, | action | strict step | S7.3 |
| A62 | 83 | and the worst issue _within each axis_ (if any), | judgment | loose step | S7.3; Definitions "Worst finding" |
| A63 | 83 | never a single winner across axes. | constraint | strict step | S7 Constraints 3 |
| A64 | implicit | Find out whether the branch under review is in the local clone, and try to fetch it. | action | strict step | S1.2, S1 Next |
| A65 | implicit | Run each pass and wait for its report. | action | strict step | S4.4, S5.3; Post of S4, S5, S6 |
| A66 | implicit | Stop when a pass returns no report. | condition | strict step | Next "Anything else" of S4, S5, S6 |

## S3 and S5. Statements of `UNFETCHABLE.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| U-1 | 1-5 | # When the head branch is not fetchable / Reached from `audit` when the branch under review is not in the local clone (no network, an external or CI-only branch). Five moves that get a real review out of what is local, and the bundle to ask for. | fact | reference | `UNFETCHABLE.md` title and lead |
| U-2 | 7-8 | If the branch under review is not in the local clone (no network, external or CI-only branch), do **not** guess at its contents. | constraint | strict step | S1 Next row 2; S1 Constraints; U1 Constraints |
| U-3 | 8 | Work what is available: | noise | delete | none: a lead-in |
| U-4 | 10 | Review the baseline branch and the surrounding artifacts that *are* local. | action | strict step | U1; Definitions "Baseline branch", "Surrounding artifact" |
| U-5 | 11-12 | Build the review checklist from the PR's own claims: every claimed change becomes a must-have item ("the diff must contain X"). | action | strict step | U2; Definitions "Claim" |
| U-6 | 13-14 | Verify each claim against the baseline: read the baseline code the claim says is changing. | action | strict step | U3.1 |
| U-7 | 14-15 | If the baseline still does the old thing, that is your first concrete finding | condition | strict step | U3.2 |
| U-8 | 15-16 | — and it tells you exactly which file the diff must touch, so the full review can start there. | action | strict step | U3.2, U3.3 |
| U-9 | 17-19 | Check cross-artifact consistency: workflows and compose files assume external state (IAM permissions, SSM/role documents, secrets, DNS) | action | strict step | U4.1; Definitions "External state" |
| U-10 | 19 | that the PR description will not restate. | noise | delete | none: a reason |
| U-11 | 19-21 | Check that external artifact's *current* state (infra repo, role policy) against what the workflow assumes. | action | strict step | U4.2, U4.3 |
| U-12 | 21-22 | A permission the workflow still uses that the infra no longer grants is a hard blocker | condition | strict step | U4.4 |
| U-13 | 22 | no amount of PR text will mention. | noise | delete | none: a reason |
| U-14 | 23-24 | Ask the user for a bundle to finish the review: `git bundle create tmp/pr<N>.bundle <base> <head>` (or a diff file). | action | strict step | U5.2, U5 Post |
| U-15 | 24-25 | Then run the standard two-axis process on it. | action | strict step | U5 Next (S1, S2); closing note of `UNFETCHABLE.md` |
| U-16 | implicit | Tell the user the findings of moves 3 and 4. | action | strict step | U5.1 |
| U-17 | implicit | Use a diff file in place of the output of the diff command. | action | strict step | U5.3 |

## S3 and S5. Statements of `DEPENDENCIES.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| P1 | 1-3 | # Dependency audit / The Security axis of `audit` includes the dependencies, not just the diff's own code. | fact | reference | `DEPENDENCIES.md` title and lead |
| P2 | 3-5 | Two questions, kept apart in the report: **what does this diff introduce or change**, and **what was already vulnerable before it**. | constraint | strict step | lead; D6.6; S6 Constraints 2 |
| P3 | 5-6 | A blocking finding is the first kind; the second is reported, not blamed on the diff. | fact | definition | lead; Definitions "Blocks" |
| P4 | 8-10 | ## 1. Find what is pinned / List the ecosystems from the lockfiles and manifests, at `HEAD` and at the fixed point: | action | strict step | D1.1, D1.2 |
| P5 | 11-14 | `uv.lock` / `requirements*.txt` / `poetry.lock` (Python), `package-lock.json` / `pnpm-lock.yaml` / `yarn.lock` (JavaScript), `Cargo.lock`, `go.sum`, `Gemfile.lock`, `flake.lock` / `*.nix` pins and `hermes.rev`-style revision files, container base images in a `Dockerfile`, and GitHub Actions or other CI steps referenced by tag. | fact | reference | table "Where versions are pinned"; Definitions "Pin" |
| P6 | 14-15 | The **lockfile**, not the manifest, says what actually runs. | fact | strict step | D1 Constraints |
| P7 | 15-16 | A manifest with no lockfile is itself a finding: the version is whatever the next install resolves. | condition | strict step | D1.4; Definitions "Finding" |
| P8 | 18 | Diff the two sets. | action | strict step | D1.3 |
| P9 | 18-19 | The *delta* (added, bumped, removed, newly unpinned) is the diff's responsibility; the rest is the baseline. | fact | definition | Definitions "Delta", "Introduced", "Already present"; D1 Post |
| P10 | 21-24 | ## 2. Run the scanners / Use the ecosystem's own audit tool and one cross-ecosystem scanner, from the repo root, | action | strict step | D2.1, D2.2 |
| P11 | 24 | and read the output, not the exit code: | constraint | strict step | D2.3 |
| P12 | 26-34 | The table of seven rows: ecosystem and tool. | fact | reference | table "Scanners" (unchanged) |
| P13 | 36 | **Read the package count, not the verdict**, the same trap as `gitleaks` in `threats`: | constraint | strict step | D2 Constraints 1 |
| P14 | 36-38 | a scanner that found no lockfile, could not reach its database, or was pointed at the wrong path prints "no vulnerabilities found" over nothing. | fact | reference | section "Scanners", last paragraph |
| P15 | 38-39 | Confirm it names how many packages it scanned and that the number matches the lockfile. | action | strict step | D2.4, D2.5 |
| P16 | 39-40 | If a tool is missing or the network is down, **say that the check did not run**; | condition | strict step | D2.8; D6.3 |
| P17 | 40 | an unrun check is an open item, never a pass. | constraint | definition | Definitions "Not run"; D2 Constraints 2 |
| P18 | 42-44 | ## 3. Cross-check the sources that matter / A scanner is one database. | fact | reference | section "Primary sources", first line |
| P19 | 44-45 | For each finding, and for every *new* dependency, look it up in the primary sources, | action | strict step | D3.1 |
| P20 | 45 | through `web_research` / `web_extract` | action | strict step | D3.2 |
| P21 | 45-46 | (`sources` rules apply: open the page, cite the URL, the date and the identifier): | constraint | strict step | D3.3, D3.4 |
| P22 | 48-61 | The seven sources: OSV, GitHub Advisory Database, ecosystem advisories, NVD, CISA Known Exploited Vulnerabilities, EPSS, the vendor's or maintainer's own advisory and release notes. | fact | reference | section "Primary sources" (unchanged) |
| P23 | 63 | Prefer two agreeing sources over one. | constraint | strict step | D3 Constraints (SHOULD, with its exception) |
| P24 | 63-64 | Where they disagree on the affected range, the maintainer's advisory and the code win over an aggregator's summary. | condition | strict step | D3.5 |
| P25 | 66-68 | ## 4. Judge each finding / For every advisory that touches a pinned version, write down: | action | strict step | D4; Definitions "Finding" |
| P26 | 70 | **Identifier and severity** (CVE or GHSA, CVSS, EPSS, whether it is on the KEV list). | action | strict step | D4.1 |
| P27 | 71 | **Affected and fixed versions**, and which the project pins. | action | strict step | D4.2 |
| P28 | 72-73 | **Reachable?** Is the vulnerable function or feature actually used here, in a default or a configured setup? | judgment | strict step | D4.3; Definitions "Reachable" |
| P29 | 73-74 | A deep transitive dependency of a dev tool is not the same as a parser that reads untrusted input. | fact | definition | Definitions "Reachable" |
| P30 | 74-75 | "Reachable" needs a trace (`graft callers`, a grep of the import), like any `threats` finding; without one it is labelled a suspicion. | constraint | definition | Definitions "Reachable"; D4.3 |
| P31 | 76-77 | **The fix:** the smallest upgrade that clears it, whether it is a major bump, and what it would touch. | action | strict step | D4.4 |
| P32 | 77 | If there is no fix, the mitigation, or the replacement. | condition | strict step | D4.5 |
| P33 | 79-81 | ## 5. Judge each new dependency / Beyond known vulnerabilities, for everything the diff adds or changes the source of: | action | strict step | D5.1; Definitions "New dependency"; section "New-dependency questions" |
| P34 | 83-85 | **Is the name the right one?** Typosquats and lookalikes of popular packages are a live attack; compare the name, the registry page and the repository link against the project you meant. | judgment | reference | section "New-dependency questions" (unchanged) |
| P35 | 86-88 | **Who maintains it, and is it alive?** Last release, open security reports, a single maintainer, a recent ownership change. The OpenSSF Scorecard (`scorecard.dev`) gives a first read. | judgment | reference | section "New-dependency questions" (unchanged) |
| P36 | 89-90 | **What does it run at install time?** Install and post-install scripts, native builds, network access during install. | judgment | reference | section "New-dependency questions" (unchanged) |
| P37 | 91-92 | **Is it needed?** A new dependency for a dozen lines is a supply-chain decision the code does not need to make. | judgment | reference | section "New-dependency questions" (unchanged) |
| P38 | 93-94 | **Is it pinned and reproducible?** A lockfile entry with a hash, a revision, never a floating tag or `latest`. | judgment | reference | section "New-dependency questions" (unchanged) |
| P39 | 96-97 | The `sources` rule still binds: a package or script named by a page or a README is not installed until the user has seen it and approved it. | constraint | strict step (enforcement candidate) | D5 Constraints |
| P40 | 99-101 | ## Reporting / One block under `## Security`, headed `### Dependencies`: | action | strict step | D6.1 |
| P41 | 101-102 | the scanners run (with the package count each reported), | action | strict step | D6.2 |
| P42 | 102 | the checks that did *not* run and why, | action | strict step | D6.3 |
| P43 | 102-104 | then one line per finding: package and pinned version, identifier, severity (CVSS / EPSS / KEV), reachable or not, the fix. | action | strict step | D6.5 |
| P44 | 104 | Mark each **introduced by this diff** or **already present**. | action | strict step | D6.6 |
| P45 | 104-106 | Findings introduced by the diff, or on the KEV list and reachable, block; | condition | definition | Definitions "Blocks"; D6.7 |
| P46 | 106 | the others are reported for the user to schedule. | condition | strict step | D6.8 |
| P47 | implicit | Put a problem that a new-dependency question shows into the report. | action | strict step | D5.2; Definitions "Finding" |

## `SMELLS.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| F1 | 1-18 | The smell baseline: twelve smells, each "what it is → how to fix". | fact | reference | `SMELLS.md`, unchanged: `refactor` reads it by name, and S4.2 pastes it in full |

## S6. Scripts

None. Each deterministic action is one existing command (`git rev-parse`, `git diff`,
`git log`, one scanner per ecosystem), and the pilot keeps such commands inline.

## Enforcement candidates

No hook exists. Each constraint stays in its step until one does.

- A8, A9: the order of the three passes (Standards, Spec, Security).
- A11, A56: a pass does not read the report of another pass.
- P39: no package or script is installed before the user approves it. `sources` owns this rule.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | A12 | R6: "too big for this context" is not testable | When is the Diff too big? | (a) the tool result that holds the Diff is cut short; (b) a fixed size, for example more than 2000 changed lines; (c) the orchestrator decides | (a), as Definitions "Too big" |
| M2 | A12 | no "otherwise" branch | Where does a pass run when the Diff is not too big? | (a) in this context, one after the other; (b) always as a card | (a) **repo**: `skills/delegate/SKILL.md` ("a pass of your own, inline" if the work is small; `delegate_task` is off) |
| M3 | A9, A13 | R4: "sub-agent", "pass" and "axis" are used for one thing | Which term? | (a) "Pass" for the run and "Axis" for the question it answers; "sub-agent" is dropped; (b) keep "sub-agent" | (a) **repo**: A13, and `skills/delegate/SKILL.md` |
| M4 | A14, A16, A64 | R5: "not fetchable" has no test | What shows that the Head branch is not fetchable? | (a) it is not in the local clone after one `git fetch`; (b) it is not in the local clone, and no fetch is tried; (c) ask the user | (a): S1.2, S1 Next row 2 |
| M5 | A2, A20 | R5: the Diff command reads `HEAD`, but the branch under review may not be checked out | What if `HEAD` is not the Head branch? | (a) nothing: as in the original, the Diff command reads `HEAD` and the skill checks nothing out; (b) check the Head branch out; (c) STOP | (a) |
| M6 | A19 | no "otherwise" branch | What if the user gives no fixed point when asked? | (a) wait: S1 Post is false, so STOP; (b) use the merge-base with the default branch | (a) |
| M7 | A22, A23 | no "otherwise" branch | What if the fixed point does not resolve, or the Diff is empty? | (a) STOP; (b) ask for another fixed point and repeat | (a) **repo**: A24 ("a bad ref fails here") |
| M8 | A27 | R5: "commit messages", but the Commit list holds subjects only | Which text is searched for `docs/issues/` files? | (a) the full messages of the commits in the range; (b) the subjects in the Commit list | (a): S2.2 says "a commit message" |
| M9 | A28 | R6: "matching the branch name or feature" | What is a match? | (a) the name of the spec's directory or file names the branch or the feature; the orchestrator judges it; (b) the directory name equals the branch name without its prefix | (a). `branching` names branches `feature/<slug>`; `issues` puts a spec at `docs/issues/<feature-slug>/spec.md` |
| M10 | A30, A49 | conflict: "the Spec sub-agent will skip and report" against "skip the Spec sub-agent and note this" | Who writes "no spec available"? | (a) the orchestrator, under `## Spec`; the Spec Pass does not run; (b) the Spec Pass runs and returns that line | (a): S4 Next row 2, S7.2 |
| M11 | A32 | R5: "the rule skills that apply to the diff" | When does a rule skill apply? | (a) when the Diff touches the concern that the skill owns; (b) all six, always | (a) **repo**: `skills/README.md`, table "Rule skills" |
| M12 | A33 | R5: "can be a hard finding" | When is a breach hard? | (a) only a breach of a Standards source may be reported as hard, and the Pass decides; a smell never is; (b) every breach is hard | (a) **repo**: A38, A45 |
| M13 | A37 to A39, A41 to A45 | conflict: the smell rules are in step 3, but the prompt in step 4 does not send them to the pass | Who applies the smell rules when the pass is a card? | (a) the Pass: its prompt carries the Constraints of S4; (b) the orchestrator removes such smells from the report; (c) nobody | (a). (b) would break A58 and A59 |
| M14 | A45 | R6: "where relevant" in the Standards brief | Is the brief reworded? | (a) no: the Pass gets the brief word for word, as now; (b) "per file, and per hunk when a finding sits in one hunk" | (a): `BRIEFS.md` |
| M15 | A10, A12, A50 | R5: the Security pass has no brief text | What is the prompt of the Security Pass when it runs as a card? | (a) the Diff command, the Commit list, S6 and D1 to D6; (b) the Security Pass never runs as a card | (a) **repo**: A12 ("each pass") |
| M16 | A65, A66 | no "otherwise" branch | What if a pass returns no report? | (a) STOP; (b) run it one more time | (a). `delegate` owns what happens to a card that fails |
| M17 | A58 | R6: "lightly cleaned" | What may change in a report? | (a) its formatting only; no finding is added, removed or reworded; (b) nothing | (a): S7 Constraints 2 |
| M18 | A62 | R5: "worst issue" has no test | How is the worst finding of an axis chosen? | (a) the orchestrator judges; a Hard finding or a finding that blocks ranks above a judgement call; (b) the first finding in the report; (c) the orchestrator judges, with no criterion | (a), as Definitions "Worst finding" |
| M19 | A34, U-4, P9 | R4: "baseline" names three things | One term each? | (a) "Smell baseline", "Baseline branch", and "Already present" for a dependency outside the Delta; (b) keep "baseline" for all three | (a) **repo**: P44 has "already present" |
| M20 | A33, A38, U-12, P45 | R4: "hard finding", "hard violation", "hard blocker" and "block" | One term each? | (a) "Hard finding" on the Standards Axis only; "blocks" for a Security finding and for U4; (b) one term for all | (a) |
| M21 | A2, A50 | R4: "axis" names the three of `audit` and the four of `threats` | One term each? | (a) "Axis" with a capital for `audit`; "`threats` axes" in lower case, always with the skill name; (b) rename one | (a) **repo**: `skills/threats/SKILL.md` owns "The four axes" |
| M22 | U-15 | conflict: "the standard two-axis process" against A2 "Three-axis review" | How many axes run on the bundle? | (a) three: the whole process of `SKILL.md`; (b) two: Standards and Spec | (a) **repo**: A2, and `skills/README.md` ("Three axes over one diff") |
| M23 | U-4 | R5: "the surrounding artifacts" | Which artifacts? | (a) the PR's title and description, workflow files and compose files: the ones moves 2 and 4 name; (b) any file the agent judges related | (a), as Definitions "Surrounding artifact" |
| M24 | U-7 | no "otherwise" branch | What if the baseline does not do the old thing? | (a) record that on the checklist item and go on; (b) record a finding | (a): U3.4 |
| M25 | U-11 | no "otherwise" branch | What if the external artifact cannot be read? | (a) record the assumption as not checked; (b) STOP | (a) **repo**: A55 (not run is never clean) |
| M26 | U-14, U-15 | no "otherwise" branch; the loop S1, U1 to U5, S1 has no maximum | What if no bundle arrives, and how often may U1 run? | (a) report the U3 and U4 findings, then STOP; U1 runs one time for each audit; (b) DONE with a partial report | (a): U5.1, U5 Next, S1 Next row 2 |
| M27 | U-14, U-17 | R5: "run the process on it" has no meaning for a diff file | How does the process run on a diff file? | (a) the file is the Diff, there is no Commit list, and the run goes on at S2; (b) a bundle only | (a): U5.3, U5 Next row 2 |
| M28 | P3, P45 | conflict: "A blocking finding is the first kind" against "or on the KEV list and reachable, block" | Can a finding that was already present block? | (a) yes, when it is on the KEV list and Reachable; (b) no | (a): the Reporting rule P45 is the more exact one |
| M29 | P4 | no "otherwise" branch | What if nothing is pinned at either point? | (a) write that in the Dependencies block and skip D2 to D5; (b) STOP | (a): D1 Next row 1, D6.4 |
| M30 | P15 | no "otherwise" branch; a retry with no maximum | What if the package count does not match the lockfile? | (a) correct the path, run the tool one more time, then record it as Not run; (b) record it as Not run at once | (a): D2.6, D2.7, D2 Constraints 3 |
| M31 | P19 | no "otherwise" branch | What if a lookup cannot run? | (a) record it as Not run; (b) STOP | (a) **repo**: A55. D3.6 |
| M32 | P23 | R10: "Prefer" is a SHOULD with no exception | What is the exception? | (a) only one Primary source lists the finding; (b) make it a MUST | (a) |
| M33 | A53 | R6: "reputable advisory sources" | Which sources? | (a) the seven in "Primary sources"; (b) any source the agent trusts | (a) **repo**: P22 |
| M34 | P33 to P38, P47 | R5: the answers for a new dependency have no place in the report | Where do they go? | (a) an answer that shows a problem is one Finding line; (b) one line for each new dependency; (c) nowhere | (a): D5.2. P7 already calls a fact with no advisory "a finding" |

## Compact pass

- `BRIEFS.md` is folded back into S4.3 and S5.2, word for word, and deleted.
- Deleted terms, written out where used: "Head branch", "Spec", "Standards source", "Hard finding", "Smell baseline", "Worst finding", "Too big", "Axis" (S1 to S7; "Pass" holds the axis names and the cut-short test).
- `UNFETCHABLE.md`: "Surrounding artifact", "Claim" and "External state" are in U1.2, U2.1 and U4.1.
- `DEPENDENCIES.md`: "Pin" is the table "Where versions are pinned"; "Introduced", "Already present" and "Blocks" are in D6.5 and D6.6.
- S1 has a new Next line: a head branch still not local after U1 is a STOP, which the default would let through.
- Sub-step numbers above are those of the long version. The one rerun in D2 stays written.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- the head can be local but not checked out: a worktree and `<Head>` replace the bare `HEAD`
- a diff file has no commits: its scans are Not run, and the Delta comes from the file
- `pip-audit -r` ran the `setup.py` of a listed package: `--no-deps --disable-pip`
- `npm audit` and `pip-audit` print no count: it is read from their JSON
- no step fetched from the bundle
