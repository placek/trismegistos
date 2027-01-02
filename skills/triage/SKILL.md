---
name: triage
description: "Use when moving issues through the triage state machine: categorise, verify, grill if needed, write briefs."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Triage

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `request` (required): the maintainer's words after `/triage`.

## Definitions
- "Issue": a markdown file under `docs/issues/`, outside `out-of-scope/`.
- "Triage state": `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human` or `wontfix`.
- "Outcome": the Triage state, and the `Type:` (`bug` or `enhancement`) if any, that the maintainer last approved or named.
- "New comment": a comment below the last Triage Notes (the `### Triage Notes` comment).
- "Unusual transition": the `Status:` before the change is not: none, `needs-triage`, or `needs-info` with a New comment.
- "Underspecified": the Outcome is `ready-for-agent` or `ready-for-human`, and a section of the agent brief template ([AGENT-BRIEF.md](AGENT-BRIEF.md)) has no content yet.

## Steps

### S1. Route the request
- Pre: The maintainer invoked `/triage`.
- Do:
  1. Load `issues` with `skill_view`.
  2. If `request` names an Issue, run `grep -c '^Status:' <file>`.
- Post: Sub-step 2 printed a number, or `request` names no Issue.
- Next:
  | `request` names | Go to |
  |---|---|
  | An Issue where the number is above 1 | STOP |
  | A `Status:` value that is not a Triage state | STOP |
  | An Issue and a Triage state | S8 |
  | An Issue | S3 |
  | No Issue | S2 |
  | Anything else | STOP |

### S2. Show what needs attention
- Pre: S1 sent you here.
- Do:
  1. Run `grep -rL '^Status:' docs/issues`.
  2. Run `grep -rl '^Status: needs-' docs/issues`.
  3. Bucket each Issue as no status, `needs-triage`, or `needs-info` with a New comment; skip the rest.
  4. Sort each bucket oldest first: first-commit date, else file modification time.
  5. Show each bucket's count and one line per Issue.
  6. Ask the maintainer to pick one Issue.
- Constraints: S2 MUST NOT run more than 2 times.
- Post: The reply shows three buckets with counts.
- Next:
  | The maintainer picked | Go to |
  |---|---|
  | An Issue | S1, with the pick as `request` |
  | None | DONE |
  | Anything else | STOP |

### S3. Gather context
- Pre: S1 sent you here.
- Do:
  1. Read the whole Issue file.
  2. Run `git log --follow -- <file>`.
  3. Mark each question in prior Triage Notes as answered or open.
  4. Explore the code the Issue touches, using the project's glossary and the ADRs of that area.
  5. Search the code for the behaviour the Issue asks for, by domain concept, not only by its words.
  6. Record each place searched, and whether an implementation exists.
  7. Record each `docs/issues/out-of-scope/` file that matches the Issue by concept.
- Post: Your notes hold what sub-steps 3, 6 and 7 found.
- Next:
  | Result | Go to |
  |---|---|
  | An out-of-scope file matches | OS1 in [OUT-OF-SCOPE.md](OUT-OF-SCOPE.md) |
  | Post is true | S4 |
  | Anything else | STOP |

### S4. Recommend
- Pre: S3 Post is true.
- Do:
  1. Tell the maintainer the `Type:` and the Triage state you recommend, with reasons.
  2. Summarise that code, and whether the Issue is already implemented.
  3. If prior Triage Notes exist, show which open questions the reporter answered.
  4. If the change is an Unusual transition, say so.
  5. Wait for the maintainer's direction.
- Post: An Outcome exists.
- Next: Post is true → S5. Anything else → STOP.

### S5. Verify the claim
- Pre: S4 Post is true.
- Do:
  1. If the Issue is a `bug`, run the reporter's steps.
  2. If it is an `enhancement`, compare the current behaviour the Issue states with the code.
  3. Report one result: "confirmed" with the code path, "failed", or "insufficient detail", which points to `needs-info`.
- Post: The report holds exactly one result.
- Next: Post is true → S6. Anything else → STOP.

### S6. Grill the Issue
- Pre: S5 reported a result.
- Do:
  1. If the Issue is not Underspecified, do no more sub-steps.
  2. Load `grill` and `domain` with `skill_view`.
  3. Run `grill` on the Issue. `grill` owns the rounds and their limit.
  4. As each decision lands, update `CONTEXT.md` and the ADRs as `domain` states.
- Constraints: You MUST NOT ask a question that Triage Notes or a comment already answers.
- Post: The Issue is not Underspecified.
- Next: Post is true → S7. Anything else → STOP.

### S7. Apply the Outcome
- Pre: An Outcome exists.
- Do:
  1. Find the Outcome's row in [OUTCOMES.md](OUTCOMES.md).
  2. If the row is "rejected enhancement", do no more sub-steps.
  3. Set the `Status:` line to the Outcome's Triage state.
  4. If the Outcome names a type, set the `Type:` line to it.
  5. Append the row's comment under `## Comments`, below the newest one.
- Constraints: You MUST NOT set `in-progress` or `done`.
- Post: `grep -c '^Status:' <file>` prints 1; that line holds the Outcome's Triage state; the row's comment, if any, is last.
- Next:
  | Result | Go to |
  |---|---|
  | The row is "rejected enhancement" | OS2 in [OUT-OF-SCOPE.md](OUT-OF-SCOPE.md) |
  | Post is true | DONE |
  | Anything else | STOP |

### S8. Confirm a quick override
- Pre: S1 sent you here.
- Do:
  1. If the Outcome is `ready-for-agent` and no grilling ran in this session, ask whether to write an agent brief.
  2. If the Outcome is `wontfix` and `request` gives no reason, ask for the reason.
  3. State the `Status:` change, the comment you will write, and whether the change is an Unusual transition.
  4. Wait for the maintainer's yes.
- Constraints: You MUST NOT load `grill`.
- Post: The maintainer said yes to the stated change.
- Next: Post is true → S7. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output, and the question for the maintainer.
2. Do not try another approach. Change no file.
3. Wait for the maintainer.

## DONE
Report: the Issue, its `Status:` before and after, the comment written, the S5 result, each out-of-scope file changed. After S2 with no pick: the bucket counts.
