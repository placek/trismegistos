# The spec file

Reached from `spec` step S4, when writing the Spec. The template, the two contract rules,
the rule on paths and snippets, and the content of the Security and Data section.

Copy the title line, the `Status:` line and the eight `##` headings as they are. The text
under each heading is the rule for that section: replace it with the content it asks for.
Conversation, Seam and Spec have the meanings that `SKILL.md` gives them.

<spec-template>

# <Feature title>

Status: ready-for-agent

## Problem Statement

The problem that the user has, from the point of view of the user.

## Solution

The solution to the problem, from the point of view of the user.

## User Stories

A numbered list of user stories. Each user story has this format:

1. As an <actor>, I want a <feature>, so that <benefit>

Cover each aspect of the feature: write one user story for each behaviour of the feature
that the Conversation names, for each actor that uses it. Do not put two behaviours in one
user story.

## Implementation Decisions

A list of the implementation decisions that were made. The list MAY include:

- The modules that will be built or modified
- The interfaces of those modules that will be modified
- Technical clarifications from the user
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Two contract rules bind the API-contract part of this section:

- **An external interface is a contract, with examples.** An external interface is
  anything that a caller outside the change will touch: an endpoint, a CLI flag, a public
  function, a file format. Write each one as a contract: the shape, the values, and one
  concrete request/response (or call/return) example.
- **A breaking change is a named decision.** A breaking change alters something that an
  existing caller depends on: a removed field, a renamed flag, a changed default, a
  stricter validation. List each one as its own decision, with what breaks and what
  replaces it. Then the implementer and the reviewer see the break at the spec gate, not
  in the diff.

Do not write file paths or code snippets in this section. They go out of date quickly. The
example of a contract is not a code snippet.

Exception: a snippet from a prototype that states a decision more precisely than prose can
(a state machine, a reducer, a schema, a type shape). Put the snippet inside the decision
it belongs to. Say in one sentence that it came from a prototype. Keep only the lines that
state the decision. Remove the lines that only make the demo run.

## Security and Data

Step S4 loads the `security` skill before this section. Write one line for each item:

- the assets worth taking
- the actors and the trust boundaries
- the data classes touched (secret, personal, internal, public)
- each top threat, with the control for it

For personal data, add for each field: a purpose, a lawful basis and a retention period.
If the feature touches no data and no boundary, write `none: <why>` (not `None.`).

## Testing Decisions

A list of the testing decisions that were made. Include:

- The Seams from S2
- A description of what makes a good test: it tests external behaviour only, not
  implementation details
- Which modules will be tested
- Prior art for the tests: tests of a similar type that are in the codebase, or `none`

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>
