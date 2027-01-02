---
name: audit
description: "Use when auditing a branch, PR, or a review-since-X ask: the diff on standards, spec, security."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Audit

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `fixed_point` (required): a SHA, branch, tag or relative ref such as `HEAD~5`.
- `spec_path` (optional, default: found in S2): the path of the Spec.

## Definitions
- "Head branch": the branch under review. The Diff command reads it as `HEAD`.
- "Diff command": `git diff <fixed_point>...HEAD` (three-dot: against the merge-base). "Diff": its output.
- "Commit list": the output of `git log <fixed_point>..HEAD --oneline`.
- "Spec": the issue or spec that the Diff must implement.
- "Standards source": a repo file that documents how code is written, or a rule skill that S3 adds.
- "Hard finding": a finding reported as a violation, not as a judgement call. Only a breach of a Standards source can be one.
- "Smell baseline": the twelve code smells in [`SMELLS.md`](SMELLS.md). It applies even when the repo documents nothing.
- "Worst finding": your judgement. A Hard finding or a finding that blocks ranks above a judgement call.
- "Too big": the tool result that holds the Diff is cut short.
- "Axis": Standards (does the code conform to this repo's documented standards?), Spec (does the code implement the Spec?) or Security (does the Diff add an attack surface, and are the dependencies it ships safe?).
- "Pass": the review of one Axis from its own prompt. A Pass runs in this context. If the Diff is Too big, it runs as a card through `delegate`.

## Steps

### S1. Pin the fixed point
- Pre: The checkout is a git repository.
- Do:
  1. If the user gave no `fixed_point`, ask for one and wait for the answer.
  2. If the Head branch is not in the local clone, run `git fetch` for it once.
  3. Run `git rev-parse <fixed_point>`.
  4. Run the Diff command.
  5. Record the Commit list.
- Constraints: You MUST NOT guess at the contents of a Head branch that is not in the local clone.
- Post: `git rev-parse` exited 0, and the Diff has at least one line.
- Next:
  | Result | Go to |
  |---|---|
  | The Head branch is in the local clone, and Post is true | S2 |
  | The Head branch is not in the local clone, and U1 has not run | U1 in [`UNFETCHABLE.md`](UNFETCHABLE.md) |
  | Anything else | STOP |

### S2. Find the Spec
- Pre: S1 Post is true, or U5 sent you here.
- Do:
  1. If the user gave `spec_path`, use it.
  2. If not, find `docs/issues/` files that a commit message names or the Diff touches (`spec.md`, its numbered tickets).
  3. If none, find a spec under `docs/issues/<feature-slug>/`, `docs/` or `specs/` whose name matches the branch or the feature.
  4. If none, ask the user where the Spec is.
- Post: A Spec path is recorded, or the user said that there is no Spec.
- Next: Post is true → S3. Anything else → STOP.

### S3. List the Standards sources
- Pre: S2 Post is true.
- Do:
  1. List each repo file that documents how code is written, such as `CODING_STANDARDS.md` or `CONTRIBUTING.md`.
  2. Add each rule skill whose concern the Diff touches: `branching` (commit shape, staging), `docs`, `issues`, `setup`, `security`, `sources`.
  3. Read the Smell baseline.
- Post: The list is written, and `SMELLS.md` was read in this session.
- Next: Post is true → S4. Anything else → STOP.

### S4. Run the Standards Pass
- Pre: S3 Post is true.
- Do:
  1. Put the Diff command, the Commit list and the list of Standards sources in the prompt of the Pass.
  2. Paste the Smell baseline in full into the prompt.
  3. Add the Standards brief from [`BRIEFS.md`](BRIEFS.md) and the Constraints of this step.
  4. Run the Pass.
- Constraints:
  - A smell MUST be reported as a labelled heuristic ("possible Feature Envy"), never as a Hard finding.
  - If a Standards source endorses what a smell flags, the smell MUST NOT be reported.
  - What tooling enforces MUST NOT be reported.
- Post: The Pass returned a Standards report.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and a Spec path is recorded | S5 |
  | Post is true, and there is no Spec | S6 |
  | Anything else | STOP |

### S5. Run the Spec Pass
- Pre: S4 sent you here.
- Do:
  1. Put the Diff command, the Commit list, and the Spec path or contents in the prompt of the Pass.
  2. Add the Spec brief from [`BRIEFS.md`](BRIEFS.md).
  3. Run the Pass.
- Constraints: The Pass MUST NOT read the Standards report.
- Post: The Pass returned a Spec report.
- Next: Post is true → S6. Anything else → STOP.

### S6. Run the Security Pass
- Pre: S4 or S5 sent you here.
- Do:
  1. Load `threats` with `skill_view`.
  2. Walk the first three of its four axes over the Diff.
- Constraints:
  - The Pass MUST NOT read the Standards report or the Spec report.
  - The report MUST keep what the Diff introduces apart from what was already there.
  - A scanner or lookup that did not run MUST be reported as not run, never as clean.
- Post: The Security report has one entry for each of those three `threats` axes.
- Next: Post is true → D1 in [`DEPENDENCIES.md`](DEPENDENCIES.md), the fourth axis. Anything else → STOP.

### S7. Aggregate
- Pre: D6 sent you here.
- Do:
  1. Write the three reports under the headings `## Standards`, `## Spec` and `## Security`.
  2. If S5 did not run, write "no spec available" under `## Spec`.
  3. End with one summary line: for each Axis, the finding count and the Worst finding, if any.
- Constraints:
  - You MUST NOT merge or rerank findings.
  - You MAY change the formatting of a report. You MUST NOT change its findings.
  - You MUST NOT name one Worst finding across Axes.
- Post: The output has the three headings and ends with the summary line.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report: `fixed_point`, the Spec path or "no spec available", the three reports, the summary line.
