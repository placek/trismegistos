---
name: wayfinder
description: "Use when planning work too big for one session: an epic of decision tickets in docs/issues/, resolved one at a time."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Wayfinder

A loose idea has arrived, too big for one agent session, and wrapped in fog: the way from here to the **destination** isn't visible yet. Wayfinding is about finding that way, not charging at the destination. This skill charts the way as a **shared epic** in the repo's `docs/issues/` directory, then works its **decision tickets** (questions whose resolution is a decision, not slices of a build to execute) one at a time until the route is clear.

The destination varies per effort, and naming it is the first act of charting: it shapes every ticket. It might be a spec to hand off and iterate on, a decision to lock before planning starts, or a change made in place like a data-structure migration. The epic is domain-agnostic: engineering work, course content, whatever fits the shape.

## Plan, don't do

Wayfinder is **planning** by default: each ticket resolves a decision, and the epic is done when the way is clear, with nothing left to decide before someone goes and does the thing. The pull to just do the work is usually the signal you've reached the edge of the epic and it's time to hand off. An effort can override this in its **Notes**, carrying execution into the epic itself, but absent that, produce decisions, not deliverables.

## Refer by name

Every epic and ticket is a markdown file with a title, so it has a **name**. In everything the human reads (narration, the epic's Decisions-so-far), refer to it by that name, never by a bare number or slug. A wall of `03, 04, 05` is illegible; names read at a glance. The number and path don't vanish; a name wraps its link (`[Pick the queue](./03-pick-the-queue.md)`), but they ride _inside_ the name, never stand in for it.

## The Epic

The epic is a single file, `docs/issues/<effort-slug>/epic.md`, the canonical artifact. Its tickets are numbered files beside it: `docs/issues/<effort-slug>/<NN>-<slug>.md`, numbered from `01`.

The epic is an **index**, not a store. It lists the decisions made and points at the tickets that hold their detail; a decision lives in exactly one place, its ticket, so the epic never restates it, only gists it and links.

### The epic body

The whole epic at low resolution, loaded once per session. Open tickets are **not** listed: they are the ticket files not yet `done`, found by scanning the directory.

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

### Tickets

Each ticket is a file beside the epic; its number is its identity. Its body is the question, sized to one 100K token agent session:

```markdown
# <NN>: <Ticket title>

Kind: grill
Status: ready-for-agent
Blocked by: none

## Question

<the decision or investigation this ticket resolves>
```

Each ticket carries a `Kind:` line, one of `research`, `prototype`, `grill`, `task` (see [Ticket Types](#ticket-types)). Fields, `Status:` values and claiming follow the `issues` skill (`skill_view`); an epic ticket is `ready-for-agent` when it is unclaimed, whichever kind it is.

A session **claims** a ticket by setting `Status: in-progress` and saving the file, **first**, before any work, so concurrent sessions skip it. That line _is_ the claim: a `Status: ready-for-agent` ticket is unclaimed.

Blocking is a `Blocked by:` line listing ticket numbers (`Blocked by: 01, 03`, or `none`). A ticket is **unblocked** when every ticket it lists is `Status: done`; the **frontier** is the `Status: ready-for-agent`, unblocked tickets, the edge of the known. Take them in number order.

The answer isn't part of the question; it's appended on resolution under an `## Answer` heading (see [Work through the epic](#work-through-the-epic)). Assets created while resolving a ticket are linked from the ticket, not pasted in.

## Ticket Types

Four kinds, carried on the ticket's `Kind:` line: **research** (AFK, a fact a decision
waits on, resolved by a subagent loading `research`), **prototype** (HITL, a cheap
artefact to react to, `prototype`), **grilling** (HITL, the default: conversation, `grill`
plus `domain`), **task** (manual work that unblocks a decision). Which to pick, and what
HITL forbids the agent from standing in for: [`TICKET-TYPES.md`](TICKET-TYPES.md).

## Fog of war, and out of scope

The epic is _deliberately_ incomplete. Beyond the live tickets lies the **fog of war**: the
decisions you can tell are coming but cannot yet phrase sharply; they live in **Not yet
specified** and graduate into tickets as the frontier clears them. The test is whether you
can state the question precisely *now*, not whether you can answer it. Work past the
destination is **out of scope** instead: `Status: wontfix`, one line in that section, and it
never graduates. Both in full: [`SCOPE.md`](SCOPE.md).

## Invocation

Two modes. Either way, **never resolve more than one ticket per session**, with the exception of research tickets.

The steps for both modes — naming the destination, charting breadth-first, creating the
epic and its first tickets, firing the research subagents; then claiming a ticket,
resolving it, recording the answer and graduating the fog it cleared:
[`MODES.md`](MODES.md).

