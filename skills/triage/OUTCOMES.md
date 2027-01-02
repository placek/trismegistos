# Outcomes: the comment each one gets

Reached from `triage` step S7 ([SKILL.md](SKILL.md)): S7 finds the Outcome's row here and
appends the row's comment under `## Comments`. Terms in capitals, STOP and DONE are defined
in `SKILL.md`.

## Rows

| Row | Outcome | Comment |
|---|---|---|
| ready for agent | `ready-for-agent` | An agent brief ([AGENT-BRIEF.md](AGENT-BRIEF.md)). After S8: only if the maintainer asked for one there; without one, no comment. |
| ready for human | `ready-for-human` | The same structure as an agent brief, plus a note that states why the work cannot be delegated (judgment calls, external access, design decisions, manual testing). |
| needs info | `needs-info` | Triage Notes, from the template below. |
| already implemented | `wontfix`, because the change already exists in the codebase | A comment that points to where the implementation lives. Do **not** write to `docs/issues/out-of-scope/`: that knowledge base is for *rejected* requests, not built ones. |
| rejected bug | `wontfix`, because the maintainer rejected a `bug` | The reason for the rejection, in at most three sentences. |
| rejected enhancement | `wontfix`, because the maintainer rejected an `enhancement` | None from S7. OS2 in [OUT-OF-SCOPE.md](OUT-OF-SCOPE.md) writes the out-of-scope file, the comment that links to it, and the `Status:` line. |
| needs triage | `needs-triage` | None. You MAY append a comment that lists what this run established, if it established something. |

To pick one of the three `wontfix` rows you need the reason and the type. The type is the
Outcome's type; without one, the Issue's `Type:` line. If either is unknown, no row matches,
and S7 ends at STOP.

## Needs-info template

```markdown
### Triage Notes

**What we've established so far:**

- point 1
- point 2

**What we still need from you:**

- question 1
- question 2
```

- Put everything that the grilling in S6 resolved under "What we've established so far".
- Each question under "What we still need from you" asks for one fact that the reporter can
  supply.
