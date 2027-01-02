---
name: handover
description: "Use when compacting a conversation into a handoff document for another agent to pick up."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Handover

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `focus` (optional, default: none): the arguments the user passed. They describe what the next session will focus on.

## Definitions
- "Document": the handoff text, in markdown, that summarises the current conversation.
- "Next agent": the fresh agent that continues the work. It has the Document and not the conversation.
- "Artifact": a spec, plan, ADR, issue, commit or diff that already holds content of the work.
- "Scratch root": the root directory of this session, as `scratch` defines it ("The root").
- "Workspace": every path inside a git checkout or inside the session's working directory.
- "Secret", "Personal data": the classes that `security` defines ("Classify first").
- "Slug": two to four lowercase words that name the work, joined by hyphens.

## Steps

### S1. Prepare the Scratch root
- Pre: The user asked for a Document.
- Do:
  1. Load `scratch` with `skill_view`.
  2. Run `mkdir -p "<Scratch root>"`.
- Post: `test -d "<Scratch root>" && test -w "<Scratch root>"` exits 0.
- Next: Post is true → S2. Anything else → STOP.

### S2. Draft the Document (loose step)
- Pre: S1 Post is true.
- Do: Write the Document.
  - Goal: The Next agent can continue the work from the Document and the Artifacts it references.
  - Criteria:
    1. It states where the work stands and the next action.
    2. If `focus` is set, it states `focus` first, and the content that `focus` needs comes before all other content.
    3. It references each Artifact by path, URL or commit hash, and copies none of its content.
    4. It has a `## Suggested skills` section. The section names each skill the Next agent must load with `skill_view`, or says "none".
  - Output format: markdown text, not saved to a file.
- Post: Each of the four criteria is true.
- Next: Post is true → S3. Anything else → STOP.

### S3. Redact the Document
- Pre: S2 Post is true.
- Do:
  1. Load `security` with `skill_view`.
  2. Apply its Redact rule to the Document.
- Constraints: You MUST NOT save the Document before S3 Post is true.
- Post: The Document holds no Secret and no Personal data.
- Next:
  | Result | Go to |
  |---|---|
  | The redacted Document does not meet the S2 Goal | STOP |
  | Post is true | S4 |
  | Anything else | STOP |

### S4. Save the Document
- Pre: S3 Post is true.
- Do:
  1. Choose a file name `handover-<Slug>.md` that does not exist in the Scratch root.
  2. Write the Document to that file in the Scratch root.
- Constraints: You MUST NOT write the Document into the Workspace.
- Post: `test -s "<absolute path of the file>"` exits 0, and the path begins with the Scratch root.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach. Do not write the Document into the Workspace.
3. Wait for the user.

## DONE
Report the absolute path of the saved Document, for the Next agent.
