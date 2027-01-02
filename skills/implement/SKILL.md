---
name: implement
description: "Use when implementing a piece of work from a spec or set of tickets."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Implement

Numbered steps; `method` holds the defaults.

- `work` (required): the spec or tickets the user named, usually `docs/issues/<feature-slug>/`: a `spec.md` plus numbered ticket files. With no ticket file, the spec is the one ticket and its user stories are the criteria.
- "Check": the project's `check` target (`setup`).

### S1. Prepare the run
1. Read the spec and each ticket in `work`.
2. Load `branching` and `tdd` (`skill_view`).
3. Pin the base and reach the feature branch (`branching`).
- Post: `work` has a ticket, and `git branch --show-current` prints a feature branch.

### S2. Take a ticket
1. If a ticket is `in-progress` from an earlier run, ask the user whether to continue it (in a `ship` run, continue it). On a yes, take it.
2. Otherwise run `grep -rl '^Status: ready-for-agent' <work>`, and take the lowest-numbered one whose `Blocked by:` tickets are all `Status: done`.
3. Set its `Status:` line to `in-progress`.
- Post: one ticket is taken, and it is `in-progress`.
- Next: every ticket is `done` → S6.
- Next: you took a ticket that is a surgical edit (`delegate`) → S4.

### S3. Hand the ticket to `delegate`
1. Load `delegate` (`skill_view`) and hand the ticket over, one ticket per card.
2. Verify and commit what comes back, as `delegate` says.
- Post: that verification passed.
- Next: `delegate` hands work back to you → S4.
- Next: S5.

### S4. Make the change yourself
1. If the ticket changes behaviour, work by `tdd` at its pre-agreed seams.
2. Before each commit, run the typecheck, if there is one, and each test file the change touches.
3. Correct a failure and repeat that run.
4. Commit each logical change on the feature branch (`branching`).
- MUST NOT run the Check in this step.
- Post: the last runs exited 0, and no code of this ticket is uncommitted.

### S5. Close the ticket
1. Tick each acceptance criterion that a command run in this session proves (`verify`).
2. If every criterion is ticked, set the ticket's `Status:` line to `done`.
3. Commit the ticket file on the feature branch (`branching`).
- Post: the ticket is `done`, with every criterion ticked, and its file is committed.
- Next: a criterion is not ticked → S4, at most 3 runs of S4 per ticket.
- Next: Post is true and another ticket is not `done` → S2, at most one run of S2 per ticket.

### S6. Run the Check
1. Run the Check.
2. Correct a failure, commit the correction (`branching`) and run the Check again.
- Post: the Check exits 0.
- Next: Post is true and `ship` loaded this skill → DONE: its verify stage does the review.

### S7. Review
1. Load `audit` (`skill_view`) and review the work of this run.
- Post: `audit` gave its findings.

## STOP
Leave each ticket's `Status:` line as it is.

## DONE
Report: each ticket and its `Status:`, the commits, the Check and its exit code, the `audit` findings or that `ship` reviews, and each item of the definition of done (`method`) as met or not. Say "done" only if every item is met: ticked tickets are not enough.
