---
name: spec
description: "Use when turning the conversation into a spec in docs/issues/: no interview, just synthesis of what was discussed."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Spec

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `feature-slug` (optional, default: the feature title in lower case, words joined by hyphens): the folder of the Spec under `docs/issues/`.

## Definitions
- "Conversation": the current conversation and the files read in this session. It is the only source of the Spec.
- "Spec": the file `docs/issues/<feature-slug>/spec.md`. Issues are markdown files in `docs/issues/` at the repository root. The Spec needs no triage.
- "Template": [`TEMPLATE.md`](TEMPLATE.md). It holds the headings of the Spec and the rule for each section.
- "Glossary": the project's domain glossary, a `CONTEXT.md` file.
- "ADR": a decision record in `docs/decisions/`.
- "Explored": in this session you read the code of each module that the feature changes.
- "Seam": a public interface where a test observes the behaviour of the feature.
- "Highest": of the Seams that can observe one behaviour, the Seam nearest the external caller.
- "Interview": to ask the user a question other than the Seam question (S2) and the overwrite question (S3).

## Steps

### S1. Explore the repository
- Pre: The Conversation discusses a feature.
- Do:
  1. If the repository is not Explored, read the code that the feature changes.
  2. If a Glossary exists, read it.
  3. If `docs/decisions/` exists, read each ADR about the code that the feature changes.
- Constraints: You MUST NOT Interview the user, in this step or in a later step.
- Post: You can state the problem and the solution from the Conversation, and the repository is Explored.
- Next:
  | Result | Go to |
  |---|---|
  | A decision of the Conversation contradicts an ADR | STOP |
  | Post is true | S2 |
  | Anything else | STOP |

### S2. Agree the Seams
- Pre: S1 Post is true.
- Do:
  1. List each Seam for the tests of the feature: its name, existing or new, the behaviour it observes.
  2. Ask the user if the list matches their expectations.
  3. If the user names different Seams, replace the list with the Seams of the user.
- Constraints:
  - You SHOULD use an existing Seam. Exception: no existing Seam can observe the behaviour.
  - You MUST use the Highest Seam, for an existing Seam and for a new Seam.
  - You SHOULD list one Seam. Exception: one Seam cannot observe each behaviour of the feature.
- Post: The user accepted the list, or named the Seams.
- Next: Post is true → S3. Anything else → STOP.

### S3. Prepare the folder
- Pre: S2 Post is true.
- Do:
  1. Run `mkdir -p docs/issues/<feature-slug>` at the repository root.
  2. If the Spec exists, ask the user to confirm that you overwrite it.
- Post: The folder exists. The Spec does not exist, or the user confirmed the overwrite.
- Next: Post is true → S4. Anything else → STOP.

### S4. Write the Spec
- Pre: S3 Post is true.
- Do:
  1. Read the Template.
  2. Load the `security` skill with `skill_view`.
  3. Write the Spec: each section of the Template, in order, by the rule under its heading.
  4. Put `Status: ready-for-agent` on line 3, under the title.
  5. Write the Seams from S2 in Testing Decisions.
  6. If the Conversation holds nothing for a section, write `None.` under its heading.
- Constraints:
  - You MUST NOT Interview the user. Write only what the Conversation and the repository state.
  - You MUST use the term of the Glossary for each concept that the Glossary names.
  - You MUST NOT write a decision that contradicts an ADR.
  - You MUST NOT put file paths or code snippets in Implementation Decisions. The Template states the one exception.
  - You MUST apply the two contract rules of the Template to each external interface and each breaking change.
- Post: `sed -n 3p` on the Spec prints `Status: ready-for-agent`, and `grep -cxE '## (Problem Statement|Solution|User Stories|Implementation Decisions|Security and Data|Testing Decisions|Out of Scope|Further Notes)'` on the Spec prints 8.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the reason, the last command and its output.
2. Do not try another approach. Do not Interview the user.
3. Wait for the user.

## DONE
Report: the path of the Spec, the Seams from S2, and each section that holds `None.`.
