---
name: spec
description: "Use when turning the conversation into a spec in docs/issues/: no interview, just synthesis of what was discussed."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Spec

Numbered steps; `method` holds the defaults. The spec is `docs/issues/<feature-slug>/spec.md`;
`feature-slug` defaults to the feature title in lower case, words joined by hyphens.

- "Seam": a public interface where a test observes the behaviour of the feature.

Synthesise; do not interview. The conversation and the files read in this session are the
only source. MUST NOT ask the user anything but the two questions in S2 and S3.

### S1. Explore the repository
1. Read the code of each module that the feature changes, unless you already did in this session.
2. Read the domain glossary (`CONTEXT.md`), if there is one.
3. Read each ADR in `docs/decisions/` about that code.
- Post: you have read that code, and can state the problem and the solution from the conversation.
- Next: a decision of the conversation contradicts an ADR → STOP.

### S2. Agree the Seams
1. List each Seam for the tests: its name, existing or new, the behaviour it observes.
2. Ask the user if the list matches their expectations. If they name different Seams, use theirs.
- MUST use the Seam nearest the external caller that can observe the behaviour, existing or new.
- SHOULD use an existing Seam. Exception: none can observe the behaviour.
- SHOULD list one Seam. Exception: one cannot observe each behaviour of the feature.
- Post: the user accepted the list, or named the Seams.

### S3. Prepare the folder
1. Run `mkdir -p docs/issues/<feature-slug>` at the repository root.
2. If the spec exists, ask the user to confirm that you overwrite it.
- Post: the spec does not exist, or the user confirmed the overwrite.

### S4. Write the spec
1. Load the `security` skill with `skill_view`.
2. Copy the title, `Status:` and `##` lines of the template. Replace each rule below them with its content.
3. If the conversation holds nothing for a section, write `None.` under its heading.
   Security and Data is never `None.`: analyse it, or write its `none: <why>`.
- MUST use the glossary's term for each concept it names.
- MUST NOT write a decision that contradicts an ADR.
- Post: `sed -n 3p` on the spec prints `Status: ready-for-agent`, and all eight `##` headings are there, in order.

<spec-template>

# <Feature title>

Status: ready-for-agent

## Problem Statement

The user's problem, from the user's point of view.

## Solution

The solution, from the user's point of view.

## User Stories

A numbered list, one story for each behaviour the conversation names and each actor that uses it:

1. As an <actor>, I want a <feature>, so that <benefit>

## Implementation Decisions

The decisions that were made: modules built or modified and their interfaces, technical
clarifications from the user, architecture, schema changes, API contracts, specific interactions.

- **An external interface is a contract, with examples.** For anything a caller outside the
  change will touch (an endpoint, a CLI flag, a public function, a file format), write the
  shape, the values, and one concrete request/response (or call/return) example.
- **A breaking change is a named decision.** A removed field, a renamed flag, a changed
  default, a stricter validation: list each as its own decision, with what breaks and what
  replaces it, so the break is seen at the spec gate and not in the diff.

No file paths or code snippets: they go out of date. A contract example is not a snippet.
Exception: a prototype snippet that
states a decision more precisely than prose can (a state machine, a reducer, a schema, a
type shape). Put it in its decision, say it came from a prototype, and keep only the lines
that state the decision.

## Security and Data

One line each: the assets worth taking; the actors and trust boundaries; the data classes
touched (secret, personal, internal, public); each top threat, with its control. For each
personal field: a purpose, a lawful basis, a retention period. If the feature touches no
data and no boundary, write `none: <why>`.

## Testing Decisions

- The Seams from S2
- What makes a good test: it tests external behaviour only, not implementation details
- Which modules will be tested
- Prior art: similar tests in the codebase, or `none`

## Out of Scope

What is out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>

## STOP
Report the reason. Do not interview the user.

## DONE
Report: the path of the spec, the Seams from S2, and each section that holds `None.`.
