---
name: triage
description: "Use when moving issues through the triage state machine: categorise, verify, grill if needed, write briefs."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Triage

Numbered steps; `method` holds the defaults. An issue is a markdown file under `docs/issues/`,
outside `out-of-scope/`. `request` is the maintainer's words after `/triage`.

- "Triage state": `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human` or `wontfix`.
- "Outcome": the Triage state, and the `Type:` (`bug` or `enhancement`) if any, that the maintainer last approved or named.
- "New comment": a comment below the last `### Triage Notes` comment.
- "Unusual transition": the `Status:` before the change is not: none, `needs-triage`, or `needs-info` with a New comment.

### S1. Route the request
1. Load `issues` with `skill_view`.
2. If `request` names an issue, run `grep -c '^Status:' <file>`.
- Post: sub-step 2 printed a number, or `request` names no issue.
- Next: the number is above 1 → STOP.
- Next: `request` names a `Status:` value that is not a Triage state → STOP.
- Next: Post is true, and `request` names an issue and a Triage state → S8.
- Next: Post is true, and `request` names an issue → S3.

### S2. Show what needs attention
1. Run `grep -rL '^Status:' docs/issues` and `grep -rl '^Status: needs-' docs/issues`.
2. Bucket the issues: no status, `needs-triage`, `needs-info` with a New comment. Skip the rest.
3. Sort each bucket oldest first: first-commit date, else file modification time.
4. Show each bucket's count and one line per issue.
5. Ask the maintainer to pick one issue.
- Post: the maintainer picked an issue, or none.
- Next: an issue → S1, with the pick as `request`. S2 runs at most 2 times.
- Next: none → DONE.

### S3. Gather context
1. Read the whole issue file, and run `git log --follow -- <file>`.
2. Mark each question in prior Triage Notes as answered or open.
3. Explore the code the issue touches, using the project's glossary and the ADRs of that area.
4. Search the code for the behaviour the issue asks for, by domain concept, not only by its words.
5. Record each place searched, and whether an implementation exists.
6. Record each `docs/issues/out-of-scope/` file that matches the issue by concept.
- Post: your notes hold what sub-steps 2, 5 and 6 found.
- Next: an out-of-scope file matches → OS1 in [OUT-OF-SCOPE.md](OUT-OF-SCOPE.md).

### S4. Recommend
1. Tell the maintainer the `Type:` and the Triage state you recommend, with reasons.
2. Summarise that code, where you searched, and whether the issue is already implemented.
3. If prior Triage Notes exist, show which open questions the reporter answered.
4. If the change is an Unusual transition, say so.
5. Wait for the maintainer's direction.
- Post: an Outcome exists.

### S5. Verify the claim
1. For a `bug`, run the reporter's steps.
2. For an `enhancement`, compare the current behaviour the issue states with the code.
3. Report one result: "confirmed" with the code path, "failed", or "insufficient detail", which points to `needs-info`.
- Post: the report holds exactly one result.
- Next: the Outcome is `ready-for-agent` or `ready-for-human`, and the maintainer approved it before a "failed" or "insufficient detail" → S4.

### S6. Grill the issue
1. Go to S7, unless the Outcome is `ready-for-agent` or `ready-for-human` and a section of the brief template ([AGENT-BRIEF.md](AGENT-BRIEF.md)) has no content yet.
2. Load `grill` and `domain` with `skill_view`.
3. Run `grill` on the issue. `grill` owns the rounds and their limit.
4. As each decision lands, update `CONTEXT.md` and the ADRs as `domain` states.
- MUST NOT ask a question that Triage Notes or a comment already answers.
- Post: each section of the brief template has content.

### S7. Apply the Outcome
1. Find the Outcome's row. A `wontfix` needs its reason and the type (the Outcome's, else the issue's `Type:` line).
2. If the row names OS2, go there before any edit.
3. Set `Status:` to the Triage state, and `Type:` if the Outcome names one.
4. Append the row's comment under `## Comments`, below the newest one.

| Outcome | Comment |
|---|---|
| `ready-for-agent` | An agent brief ([AGENT-BRIEF.md](AGENT-BRIEF.md)). After S8, only if the maintainer asked for one. |
| `ready-for-human` | The same structure, plus why it cannot be delegated (judgment calls, external access, design decisions, manual testing). |
| `needs-info` | Triage Notes, from the template below. |
| `wontfix`, already implemented | Where the implementation lives. MUST NOT write to `out-of-scope/`. |
| `wontfix`, rejected `bug` | The reason, in at most three sentences. |
| `wontfix`, rejected `enhancement` | None here: OS2 in [OUT-OF-SCOPE.md](OUT-OF-SCOPE.md) writes everything. |
| `needs-triage` | Optional: what this run established. |

- MUST NOT set `in-progress` or `done`.
- Post: `grep -c '^Status:' <file>` prints 1; that line holds the Triage state; the row's comment, if any, is last.
- Next: no row matches → STOP.
- Next: Post is true → DONE.

```markdown
### Triage Notes

**What we've established so far:**

- <each point the grilling resolved>

**What we still need from you:**

- <a question that asks for one fact the reporter can supply>
```

### S8. Confirm a quick override
1. If the Outcome is `ready-for-agent` and no grilling ran in this session, ask whether to write an agent brief.
2. If the Outcome is `wontfix`, ask for the reason if `request` gives none, and for the type if the issue has no `Type:`.
3. State the `Status:` change, the comment you will write, and whether it is an Unusual transition.
4. Wait for the maintainer's yes.
- MUST NOT load `grill`.
- Post: the maintainer said yes to the stated change.
- Next: Post is true → S7.

## STOP
Also report the question for the maintainer. Change no file.

## DONE
Report: the issue, its `Status:` before and after, the comment written, the S5 result, each out-of-scope file changed. After S2 with no pick: the bucket counts.
