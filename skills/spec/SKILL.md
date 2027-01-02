---
name: spec
description: "Use when turning the conversation into a spec in docs/issues/: no interview, just synthesis of what was discussed."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Spec

This skill takes the current conversation context and codebase understanding and produces a spec. Do NOT interview the user; just synthesize what you already know.

Issues live as markdown files in `docs/issues/` at the repo root (create it if missing). The spec goes to `docs/issues/<feature-slug>/spec.md`.

## Process

1. Explore the repo to understand the current state of the codebase, if you haven't already. Use the project's domain glossary vocabulary throughout the spec, and respect any ADRs in the area you're touching.

2. Sketch out the seams at which you're going to test the feature. Existing seams should be preferred to new ones. Use the highest seam possible. If new seams are needed, propose them at the highest point you can. The fewer seams across the codebase, the better - the ideal number is one.

Check with the user that these seams match their expectations.

3. Write the spec using the template below and save it to `docs/issues/<feature-slug>/spec.md`. Put a `Status: ready-for-agent` line under the title - no need for additional triage.

<spec-template>

# <Feature title>

Status: ready-for-agent

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A LONG, numbered list of user stories. Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

This list of user stories should be extremely extensive and cover all aspects of the feature.

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Two contract rules bind the API-contract part of this section:

- **An external interface is a contract, with examples.** Anything a caller
  outside the change will touch (an endpoint, a CLI flag, a public function,
  a file format) is written down as a contract: the shape, the values, and one
  concrete request/response (or call/return) example. Prose that says "returns
  the balance" is not a contract; a request with the fields and a response
  with the numbers is.
- **A breaking change is a named decision.** If the change alters anything an
  existing caller depends on — a removed field, a renamed flag, a changed
  default, a stricter validation — it is listed as its own decision with what
  breaks and what replaces it, so the implementer and the reviewer see the
  break at the spec gate instead of in the diff.

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## Security and Data

Load the `security` skill (`skill_view`) and answer, in a few lines: the assets worth taking, the actors and trust boundaries, the data classes touched (secret, personal, internal, public), the top threats, and the control for each. Personal data adds a purpose, a lawful basis and a retention period per field. Write "none: <why>" when the feature touches no data and no boundary.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>
