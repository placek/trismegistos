---
name: implement
description: "Use when implementing a piece of work from a spec or set of tickets."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Implement

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `work` (required): the path of the spec or tickets that the user named. It is usually `docs/issues/<feature-slug>/`: a `spec.md` plus numbered ticket files.

## Definitions
- "Ticket": a numbered ticket file in `work`. If `work` has none, the spec or the file that `work` names is the one Ticket.
- "Frontier ticket": the lowest-numbered Ticket with `Status: ready-for-agent` whose `Blocked by:` Tickets are all `Status: done` (`issues`).
- "Surgical edit": work that `delegate` says is yours and not a card's.
- "Handed back": work that `delegate` tells you to do inline.
- "Done": the definition of done in `method`. A Ticket with every criterion ticked is not Done by that alone.
- "Check": the project's `check` target (`setup`).
- "Under `ship`": `ship` loaded this skill in this session.

## Steps

### S1. Prepare the run
- Pre: The user named `work`.
- Do:
  1. Read the spec and each Ticket in `work`.
  2. Load `branching` (`skill_view`).
  3. Follow `branching` to pin the base and reach the feature branch.
  4. Load `tdd` (`skill_view`).
- Post: `work` has at least one Ticket, and `git branch --show-current` prints a feature branch, not the base branch.
- Next: Post is true → S2. Anything else → STOP.

### S2. Take the Frontier ticket
- Pre: S1 or S5 sent you here.
- Do:
  1. Run `grep -rl '^Status: ready-for-agent' <work>`.
  2. Read the `Blocked by:` line of each Ticket in the output.
  3. If there is a Frontier ticket, set its `Status:` line to `in-progress`.
- Constraints: You MUST NOT run S2 more times than `work` has Tickets.
- Post: This step set one Ticket to `in-progress`, or every Ticket is `Status: done`.
- Next:
  | Result | Go to |
  |---|---|
  | The Ticket you took is bigger than a Surgical edit | S3 |
  | The Ticket you took is a Surgical edit | S4 |
  | Every Ticket is `Status: done` | S6 |
  | A Ticket is not `Status: done` and there is no Frontier ticket | STOP |
  | Anything else | STOP |

### S3. Hand the Ticket to `delegate`
- Pre: S2 sent you here.
- Do:
  1. Load `delegate` (`skill_view`).
  2. Follow `delegate` to hand over the Ticket on one card.
  3. Verify what comes back as `delegate` says.
  4. Commit what comes back as `delegate` says.
- Constraints: You MUST NOT put two Tickets on one card.
- Post: The verification that `delegate` prescribes passed, or work is Handed back.
- Next:
  | Result | Go to |
  |---|---|
  | The verification passed and no work is Handed back | S5 |
  | Work is Handed back | S4 |
  | Anything else | STOP |

### S4. Make the change yourself
- Pre: S2, S3 or S5 sent you here.
- Do:
  1. If the Ticket changes behaviour, follow `tdd` at its pre-agreed seams.
  2. Make the change, one logical change at a time.
  3. If the project has a typecheck command (`setup`), run it before each commit.
  4. Run each test file that the change touches before each commit.
  5. If a run fails, correct the code.
  6. After a correction, repeat the run that failed.
  7. Commit each logical change on the feature branch as `branching` says.
- Constraints:
  - You MUST NOT do sub-step 5 more than 3 times for one commit.
  - You MUST NOT run the Check in this step.
- Post: The last typecheck and the last test-file runs exited 0, and `git status` shows no uncommitted code of this Ticket.
- Next: Post is true → S5. Anything else → STOP.

### S5. Close the Ticket
- Pre: S3 or S4 sent you here.
- Do:
  1. Tick each acceptance criterion that a command run in this session shows as passed (`verify`).
  2. If every criterion is ticked, set the Ticket's `Status:` line to `done`.
  3. Commit the Ticket file on the feature branch as `branching` says.
- Post: The Ticket is `Status: done`, every criterion is ticked, and the Ticket file is committed.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true and a Ticket is not `Status: done` | S2 |
  | Post is true and every Ticket is `Status: done` | S6 |
  | A criterion is not ticked, and S4 has run fewer than 3 times for this Ticket | S4 |
  | Anything else | STOP |

### S6. Run the Check
- Pre: Every Ticket is `Status: done`.
- Do:
  1. Run the Check.
  2. If the Check fails, correct the failure.
  3. Commit each correction as `branching` says.
  4. After a correction, run the Check again.
- Constraints: You MUST NOT do sub-step 2 more than 3 times.
- Post: The Check exits 0.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true and the run is Under `ship` | DONE |
  | Post is true and the run is not Under `ship` | S7 |
  | Anything else | STOP |

### S7. Hand the work to `audit`
- Pre: S6 sent you here.
- Do:
  1. Load `audit` (`skill_view`).
  2. Follow `audit` to review the work of this run.
- Post: `audit` gave its findings.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach. Leave each Ticket's `Status:` line as it is.
3. Wait for the user.

## DONE
Report: each Ticket and its `Status:`, the commit hashes, the Check command and its exit code, the `audit` findings or that `ship` reviews the work, and each item of Done as met or not met. Claim Done only if every item is met.
