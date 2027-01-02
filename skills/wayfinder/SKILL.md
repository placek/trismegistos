---
name: wayfinder
description: "Use when planning work too big for one session: an epic of decision tickets in docs/issues/, resolved one at a time."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Wayfinder

Numbered steps; `method` holds the defaults.

- `idea` (optional): a loose idea, too big for one agent session. It starts chart mode.
- `epic` (optional): an effort's directory or its `epic.md`. It starts work mode.
- `ticket` (optional): the ticket that work mode resolves.
- "epic": `docs/issues/<effort-slug>/epic.md`. It is an index: a decision lives in its ticket only, and the epic holds one line of gist and the link.
- "ticket": `<NN>-<slug>.md` beside the epic, numbered from `01`; its number is its identity. It asks one question whose resolution is a decision, sized to one 100K-token agent session.
- "kind": the ticket's `Kind:` line: `research`, `prototype`, `grill` (the default) or `task` (manual work that unblocks a decision). [`TICKET-TYPES.md`](TICKET-TYPES.md) says which to pick and how each is resolved.
- "HITL": worked with a human who speaks for themselves in this session. "AFK": worked by the agent alone.
- "fog of war": a decision that is coming but whose question you cannot state precisely now. The test is stating the question, not answering it. It is one item under Not yet specified.
- "out of scope": work beyond the destination. It and fog of war in full: [`SCOPE.md`](SCOPE.md).
- "clear": every ticket is `done` or `wontfix`, and Not yet specified is empty. A clear epic is done.

Fields, `Status:` values, claiming, `Blocked by:` and the frontier follow `issues`. An unclaimed ticket is `ready-for-agent`, whatever its kind.

## Templates

The epic, loaded once per session. Open tickets are not listed in it: W1 finds them in the directory.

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

A ticket. Its `## Answer` is appended when it is resolved.

```markdown
# <NN>: <Ticket title>

Kind: grill
Status: ready-for-agent
Blocked by: none

## Question

<the decision or investigation this ticket resolves>
```

### S1. Select the mode
1. Load `issues` (`skill_view`).
2. If `epic` names an `epic.md` or its directory, select work mode.
3. If there is an `idea` and no `epic`, select chart mode.
4. Read [`MODES.md`](MODES.md): it holds the steps of both modes.
- Post: one mode is selected.
- Next: chart mode → C1.
- Next: work mode → W1.

In every step of both modes:
- MUST NOT produce the deliverable: produce decisions. If only doing the work remains, STOP. Exceptions: a `task` ticket, and an epic whose Notes carry execution into it.
- MUST NOT resolve more than one ticket per session. `research` tickets do not count.
- In text the human reads, MUST name an epic or ticket by its title, as the text of its link (`[Pick the queue](./03-pick-the-queue.md)`), never by a bare number or slug.

## STOP
Report also each ticket this session left `in-progress`.

## DONE
Report: the mode, the epic, the destination, each ticket created, resolved or set to `wontfix` with its gist, each fog of war item added or removed, the ADR if one was written, the branch and the commit, and whether the epic is clear. A clear epic is ready to merge: say so.
