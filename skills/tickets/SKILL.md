---
name: tickets
description: "Use when breaking a spec or conversation into tracer-bullet tickets with blocking edges in docs/issues/."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Tickets

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `reference` (optional, default none): path of a file that describes the work, e.g. `docs/issues/<feature-slug>/spec.md`.
- `feature-slug` (optional, default: the folder of `reference`; without one, a kebab-case name of the feature): Tickets live in `docs/issues/<feature-slug>/`, next to `spec.md` when there is one.
- `status` (optional, default `ready-for-agent`): a `Status:` value of the `issues` skill. Set it only when the user names one.

## Definitions
- "Ticket": one unit of work from a plan, spec or conversation, in one markdown file. A Ticket is a contract, not a note to self.
- "Executor": whoever picks a Ticket up: `claudius`, `heavy`, Claude Code, or you in three weeks. The Executor has none of this conversation, and the code can move before the work starts.
- "Slice": a tracer-bullet Ticket. It cuts a narrow, complete, vertical path through each layer its behaviour touches (schema, API, UI, tests). One layer alone is not a Slice.
- "Blocker": a Ticket that must be `Status: done` before another Ticket can start. A Ticket with no Blocker can start at once.
- "Prefactor": a Ticket that changes the code first so that a Slice is easier to build. "Make the change easy, then make the easy change."
- "Wide refactor": one mechanical change (rename a column, retype a shared symbol) that breaks call sites across the whole codebase in a single edit, so no Slice can land green.
- "Breakdown": the list of Tickets in dependency order (each after all its Blockers), numbered from `01`.
- "Explored": in this session you read the code of each existing module that the work changes.
- "Frontier": the Tickets whose Blockers are all `Status: done` (`issues`).

## Steps

### S1. Gather context
- Pre: The user asked for Tickets.
- Do:
  1. If `reference` is set, read the whole file, including its `## Comments`.
  2. Take the rest of the work's description from the conversation.
- Post: You can state in one sentence what the finished work delivers.
- Next: Post is true → S2. Anything else → STOP.

### S2. Explore the codebase
- Pre: S1 Post is true.
- Do:
  1. If the code is not Explored, read each existing module that the work changes.
  2. If the project has a domain glossary (`CONTEXT.md`), read it.
  3. If the project has ADRs for those modules, read them.
  4. List each Prefactor that makes the work easier to build.
- Post: The code is Explored.
- Next: Post is true → S3. Anything else → STOP.

### S3. Draft the Breakdown
- Pre: S2 Post is true, or S4 sent you here.
- Do (loose step):
  - Goal: cut the work into Tickets and give each Ticket its Blockers.
  - Criteria:
    1. Each Ticket is a Slice, a Prefactor or a part of a Wide refactor sequence.
    2. A finished Slice is demoable or verifiable on its own.
    3. Each Ticket fits one fresh context window of an Executor.
    4. Each Prefactor is a Blocker of the Slices that it eases.
    5. A Wide refactor is not a Slice. Sequence it as [`WIDE-REFACTOR.md`](WIDE-REFACTOR.md) says.
    6. Titles and descriptions SHOULD use the domain glossary's terms and respect the ADRs. Exception: the project has none.
    7. Each change the user asked for in S4 is applied.
  - Output: the Breakdown.
- Post: Each Ticket in the Breakdown comes after all its Blockers, and criteria 1 to 5 hold.
- Next: Post is true → S4. Anything else → STOP.

### S4. Quiz the user
- Pre: S3 Post is true.
- Do:
  1. Present the Breakdown as a numbered list.
  2. For each Ticket show three fields:
     - **Title**: a short descriptive name.
     - **Blocked by**: the Ticket's Blockers, or none.
     - **What it delivers**: the end-to-end behaviour that this Ticket makes work.
  3. Ask: does the granularity feel right (too coarse / too fine)?
  4. Ask: is each Blocker correct: does each Ticket wait only for Tickets that gate it?
  5. Ask: should any Tickets be merged or split further?
  6. Wait for the user's answer.
- Constraints: You MUST NOT write a Ticket file before the user approves.
- Post: The user's last message approves the Breakdown.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S5 |
  | The user asked for a change, and S4 has run fewer than 5 times | S3 |
  | Anything else | STOP |

### S5. Write the Ticket files
- Pre: S4 Post is true.
- Do:
  1. Read the `issues` skill (`skill_view`): it owns the layout, the fields and the `Status:` values.
  2. Read `triage/AGENT-BRIEF.md` (`skill_view`).
  3. List `docs/issues/<feature-slug>/`.
  4. If sub-step 3 listed no `<NN>-*.md` file, write each approved Ticket to `<NN>-<slug>.md` there. `NN` is its Breakdown number.
  5. Fill each file from [`TEMPLATE.md`](TEMPLATE.md), by its rules on the conditional sections, `Out of scope`, paths and snippets.
  6. Set each `Blocked by:` line to the numbers of the Ticket's Blockers, or `none`.
  7. Set each `Status:` line to `status`.
- Constraints:
  - You MUST write one Ticket per file, never a single combined file.
  - You MUST NOT change the spec, a parent issue file or any other file that sub-step 3 listed.
  - Each Ticket MUST meet the `triage/AGENT-BRIEF.md` standard: durable over precise, behavioural over procedural, independently checkable acceptance criteria, stated scope boundaries.
- Post: The folder holds one `<NN>-<slug>.md` file per approved Ticket, each with a `Status:` and a `Blocked by:` line. No file that sub-step 3 listed changed.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | DONE |
  | Sub-step 3 listed a `<NN>-*.md` file | STOP |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach. Write no more Ticket files.
3. Wait for the user.

## DONE
Report: the folder, each file with its `Blocked by:` value, and the Frontier. Work starts at the Frontier: for a purely linear chain, top to bottom.
