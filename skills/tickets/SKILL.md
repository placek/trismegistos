---
name: tickets
description: "Use when breaking a spec or conversation into tracer-bullet tickets with blocking edges in docs/issues/."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Tickets

Numbered steps; `method` holds the defaults.

- `reference` (optional): path of a file that describes the work, e.g. `docs/issues/<feature-slug>/spec.md`.
- `feature-slug` (default: `<feature>` of a `reference` that is `docs/issues/<feature>/spec.md`; otherwise a kebab-case name of the feature): tickets live in `docs/issues/<feature-slug>/`, next to `spec.md` when there is one.
- `status` (default `ready-for-agent`): set another `Status:` value only when the user names one.
- "Slice": a tracer-bullet ticket. It cuts a narrow, complete, vertical path through each layer its behaviour touches (schema, API, UI, tests). One layer alone is not a Slice.
- "Blocker": a ticket that must be `Status: done` before another can start. A ticket with no Blocker can start at once.
- "Prefactor": a ticket that changes the code first so that a Slice is easier to build. "Make the change easy, then make the easy change."
- "Breakdown": the list of tickets in dependency order (each after all its Blockers), numbered from `01`.

A ticket is a contract, not a note to self. Whoever picks it up (`claudius`, `heavy`, Claude
Code, or you in three weeks) has none of this conversation, and the code can move first.

### S1. Gather context
1. If `reference` is set, read the whole file, including its `## Comments`.
2. Take the rest of the work's description from the conversation.
- Post: you can state in one sentence what the finished work delivers.

### S2. Explore the codebase
1. Read each existing module that the work changes, unless you already did in this session.
2. Read the domain glossary (`CONTEXT.md`) and the ADRs for those modules, where the project has them.
3. List each Prefactor that makes the work easier to build.
- Post: you have read the code of each module that the work changes.

### S3. Draft the Breakdown
Cut the work into tickets and give each one its Blockers. Criteria:
1. Each ticket is a Slice, a Prefactor or a part of a wide-refactor sequence.
2. A finished Slice is demoable or verifiable on its own.
3. Each ticket fits one fresh context window.
4. Each Prefactor is a Blocker of the Slices that it eases.
5. A wide refactor is one mechanical change (rename a column, retype a shared symbol) that breaks call sites across the whole codebase, so no Slice can land green. Sequence it as [`WIDE-REFACTOR.md`](WIDE-REFACTOR.md) says.
6. Titles and descriptions use the glossary's terms and respect the ADRs, where the project has them.
7. Each change the user asked for in S4 is applied.
- Post: each ticket comes after all its Blockers, and the criteria hold.

### S4. Quiz the user
1. Present the Breakdown as a numbered list, with three fields for each ticket:
   - **Title**: a short descriptive name.
   - **Blocked by**: its Blockers, or none.
   - **What it delivers**: the end-to-end behaviour that this ticket makes work.
2. Ask: does the granularity feel right (too coarse / too fine)?
3. Ask: does each ticket wait only for tickets that gate it?
4. Ask: should any tickets be merged or split further?
5. Wait for the user's answer.
- MUST NOT write a ticket file before the user approves.
- Post: the user's last message approves the Breakdown.
- Next: the user asked for a change, and S4 has run fewer than 5 times → S3.

### S5. Write the ticket files
1. Read the `issues` skill (`skill_view`): it owns the layout, the fields and the `Status:` values.
2. Read `triage/AGENT-BRIEF.md` (`skill_view`). Each ticket MUST meet its standard: durable over precise, behavioural over procedural, independently checkable acceptance criteria, stated scope boundaries.
3. List `docs/issues/<feature-slug>/`. If it holds a `<NN>-*.md` file, go to STOP.
4. Write each approved ticket to `<NN>-<slug>.md` there, from [`TEMPLATE.md`](TEMPLATE.md). `NN` is its Breakdown number.
5. Set each `Blocked by:` line to the numbers of the ticket's Blockers, or `none`.
6. Set each `Status:` line to `status`.
- MUST write one ticket per file, never a single combined file.
- MUST NOT change the spec, a parent issue file or any other file that sub-step 3 listed.
- Post: the folder holds one file per approved ticket, each with a `Status:` and a `Blocked by:` line. No file that sub-step 3 listed changed.

## STOP
Write no more ticket files.

## DONE
Report: the folder, each file with its `Blocked by:` value, and the frontier: the tickets
whose Blockers are all `Status: done`. Work starts there; a purely linear chain runs top to bottom.
