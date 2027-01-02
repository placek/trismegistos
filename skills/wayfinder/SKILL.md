---
name: wayfinder
description: "Use when planning work too big for one session: an epic of decision tickets in docs/issues/, resolved one at a time."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Wayfinder

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `idea` (optional): a loose idea, too big for one agent session. It starts Chart mode.
- `epic` (optional): an effort's directory or its `epic.md`. It starts Work mode.
- `ticket` (optional, default: the lowest-numbered Ticket on the Frontier): the Ticket that Work mode resolves.

## Definitions
- "Epic": the file `docs/issues/<effort-slug>/epic.md`. It is an index: a decision lives in its Ticket only, and the Epic holds one line of gist and the link.
- "Ticket": a decision ticket, the file `<NN>-<slug>.md` beside the Epic, numbered from `01`. Its number is its identity. It asks one question whose resolution is a decision, sized to one 100K-token agent session.
- "Destination": what the end of the Epic looks like: a spec to hand off, a decision to lock before planning starts, or a change made in place.
- "HITL": worked with a human who speaks for themselves in this session. "AFK": worked by the agent alone.
- "Kind": the Ticket's `Kind:` line: `research` (AFK; the `research` skill, a card through `delegate` when big), `prototype` (HITL; the `prototype` skill), `grill` (HITL, the default; `grill` with `domain`) or `task` (manual work that unblocks a decision). Each Kind in full: [`TICKET-TYPES.md`](TICKET-TYPES.md).
- "Frontier", claiming, `Status:` values and `Blocked by:`: as the `issues` skill defines them. An unclaimed Ticket is `ready-for-agent`, whatever its Kind.
- "Fog of war": a decision that is coming but that you cannot state precisely now. It is one item under Not yet specified. The test is whether you can state the question now, not whether you can answer it.
- "Out of scope": work beyond the Destination. Fog of war and Out of scope in full: [`SCOPE.md`](SCOPE.md).
- "Name": the title of an Epic or Ticket, written as the text of its link: `[Pick the queue](./03-pick-the-queue.md)`.
- "Recorded": a Ticket with an `## Answer`, `Status: done` and one line under Decisions so far.
- "Clear": every Ticket is `done` or `wontfix`, and Not yet specified is empty. A Clear Epic is done.
- "Chart mode": steps C1 to C5. They name the Destination with `grill` and `domain`, write the Epic and its Tickets, and resolve the `research` Tickets.
- "Work mode": steps W1 to W6. They resolve one Ticket by its Kind, record it, offer an ADR (`domain`, `docs`) and update the Epic.

## Templates

The Epic, loaded once per session. It does not list the open Tickets: they are the Ticket files not yet `done`, and W1 finds them in the directory.

```markdown
# <Effort title>

## Destination

<what reaching the end of this epic looks like: the spec, decision, or change this effort is finding its way to. One or two lines; every session orients to it before choosing a ticket.>

## Notes

<domain; skills every session should consult; standing preferences for this effort>

## Decisions so far

<!-- the index: one line per done ticket, enough to judge relevance, then zoom the link for the detail the ticket holds -->

- [<done ticket title>](./NN-slug.md): <one-line gist of the answer>

## Not yet specified

<!-- see "Fog of war": in-scope fog you can't ticket yet; graduates as the frontier advances -->

## Out of scope

<!-- see "Out of scope": work ruled beyond the destination; wontfix, never graduates -->
```

A Ticket. Its `## Answer` is appended after it is resolved.

```markdown
# <NN>: <Ticket title>

Kind: grill
Status: ready-for-agent
Blocked by: none

## Question

<the decision or investigation this ticket resolves>
```

## Steps

### S1. Select the mode
- Pre: The working directory is the repo whose `docs/issues/` holds, or will hold, the Epic.
- Do:
  1. Load `issues` with `skill_view`.
  2. If `epic` names a directory that holds `epic.md`, or names that file, select Work mode.
  3. If `epic` is not given and `idea` is given, select Chart mode.
  4. Read [`MODES.md`](MODES.md): it holds the steps of both modes.
- Constraints (they bind every step of both modes):
  - You MUST NOT produce the deliverable that a Ticket decides about: produce decisions. If only doing the work remains, go to STOP. Exceptions: a `task` Ticket, and an Epic whose Notes carry execution into the Epic.
  - You MUST NOT resolve more than one Ticket in one session. `research` Tickets do not count.
  - In text the human reads (narration, Decisions so far), you MUST refer to an Epic or Ticket by its Name, never by a bare number or slug.
- Post: One mode is selected, and `MODES.md` is read.
- Next:
  | Result | Go to |
  |---|---|
  | Chart mode | C1 |
  | Work mode | W1 |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last command and its output, and each Ticket this session left `in-progress`.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report, by Name: the mode, the Epic, the Destination, each Ticket created, Recorded or set to `wontfix` with its gist, each Fog of war item added or removed, the ADR if one was written, and whether the Epic is Clear.
