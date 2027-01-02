---
name: audit
description: "Use when auditing a branch, PR, or a review-since-X ask: the diff on standards, spec, security."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Audit

Numbered steps; `method` holds the defaults.

- `fixed_point` (required): a SHA, branch, tag or relative ref such as `HEAD~5`.
- `spec_path` (default: found in S2): the issue or spec that the Diff must implement.
- "Head": the SHA of the commit under review. Default: `HEAD`.
- "Diff": the output of `git diff <fixed_point>...<Head>` (three-dot: against the merge-base).
- "Commit list": the output of `git log <fixed_point>..<Head> --oneline`.
- "Pass": the review of one axis (Standards, Spec or Security) from its own prompt. It runs in
  this context, or as a card through `delegate` if the tool result that holds the Diff is cut
  short. It MUST NOT read the report of another Pass.

### S1. Pin the fixed point
1. If the user gave no `fixed_point`, ask for one and wait.
2. If the head branch (the one under review) is not in the local clone, `git fetch` it once.
3. If the Head is not checked out, run `git worktree add --detach <dir> <Head>`, with `<dir>` in the scratch root (`scratch`). Work there until DONE.
4. Run `git rev-parse <fixed_point>`.
5. Run the Diff command.
6. Record the Commit list.
- MUST NOT guess at the contents of a head branch that is not local.
- Post: `git rev-parse` exited 0, `git rev-parse HEAD` prints the Head, and the Diff has at least one line.
- Next: the head branch is not local, and U1 has not run → U1 in [`UNFETCHABLE.md`](UNFETCHABLE.md).
- Next: the head branch is not local, and U1 has run → STOP.

### S2. Find the spec
1. If the user gave `spec_path`, use it.
2. If not, find `docs/issues/` files that a commit message names or the Diff touches (`spec.md`, its tickets).
3. If none, find a spec in `docs/issues/<feature-slug>/`, `docs/` or `specs/` named after the branch or feature.
4. If none, ask the user where it is.
- Post: a spec path is recorded, or the user said that there is no spec.

### S3. List the standards sources
1. List each repo file that documents how code is written, such as `CODING_STANDARDS.md` or `CONTRIBUTING.md`.
2. Add each rule skill whose concern the Diff touches: `branching` (commit shape, staging), `docs`, `issues`, `setup`, `security`, `sources`.
3. Read the smell baseline, [`SMELLS.md`](SMELLS.md). It applies even when the repo documents nothing.
- Post: the list is written, and `SMELLS.md` was read.

### S4. Run the Standards Pass
1. Put the Diff command, the Commit list and the S3 list in its prompt.
2. Paste `SMELLS.md` in full: the Pass has no other access to it.
3. Add the three rules below and this brief, word for word:
   > Report, per file/hunk where relevant, (a) every place the diff violates a documented
   > standard: cite the standard (file + the rule); and (b) any baseline smell you spot: name
   > it and quote the hunk. Documented-standard breaches can be hard; baseline smells are
   > judgement calls. Skip anything tooling enforces. Under 400 words.
4. Run the Pass.
- Only a breach of a source in the S3 list can be a hard finding.
- A smell MUST be a labelled heuristic ("possible Feature Envy"), never a hard finding.
- MUST NOT report a smell that a source in the S3 list endorses.
- Post: the Pass returned a Standards report.
- Next: Post is true, and there is no spec → S6.

### S5. Run the Spec Pass
1. Put the Diff command, the Commit list, and the spec path or contents in its prompt.
2. Add this brief, word for word:
   > Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in
   > the diff that wasn't asked for (scope creep); (c) requirements that look implemented but
   > where the implementation looks wrong. Quote the spec line for each finding. Under 400
   > words.
3. Run the Pass.
- Post: the Pass returned a Spec report.

### S6. Run the Security Pass
1. Load `threats` (`skill_view`).
2. Walk the first three of its four axes over the Diff. With a diff file there are no commits: record its S3 as `scan: not run`.
- MUST keep what the Diff introduces apart from what was already there.
- MUST report a scanner or lookup that did not run as not run, never as clean.
- Post: the Security report has one entry for each of those three axes.
- Next: Post is true → D1 of the dependency audit, [`DEPENDENCIES.md`](DEPENDENCIES.md): the fourth axis.

### S7. Aggregate
1. Write the three reports under the headings `## Standards`, `## Spec` and `## Security`.
2. If there is no spec, write "no spec available" under `## Spec`.
3. End with one summary line: for each axis, the finding count and the worst finding, if any.
- You judge the worst: a hard or blocking finding ranks above a judgement call.
- MUST NOT merge, rerank or change findings. The formatting MAY change.
- MUST NOT name one worst finding across axes.
- Post: the output has the three headings and ends with the summary line.

## DONE
Report: `fixed_point`, the spec path or "no spec available", the three reports, the summary line. If S1 added a worktree, remove it: `git worktree remove <dir>`.
