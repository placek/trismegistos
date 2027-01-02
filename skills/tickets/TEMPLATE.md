# The ticket file

Reached from `tickets` S5, when writing the files. The template, the two conditional
sections, and the rule on paths and snippets.

# <NN>: <Ticket title>

Status: ready-for-agent
Type: <bug or enhancement>
Blocked by: <ticket numbers, e.g. 01, 02, or "none">

## What to build

The end-to-end behaviour this ticket makes work, from the user's perspective, not a layer-by-layer implementation list.

## Acceptance criteria

- [ ] Acceptance criterion 1
- [ ] Acceptance criterion 2

## Out of scope

- <the adjacent thing that must NOT change in this ticket>


Two sections are conditional. Add **Where it stands now** above *What to build* when the ticket changes behaviour that already exists, because "what happens today" is the half a fresh executor cannot infer. Add **Key interfaces** when specific types, function signatures or config shapes have to change — name them, so the executor can find them however the tree looks by then.

`Out of scope` is not optional. An executor with a fresh context and no conversation will otherwise tidy the thing next to the thing, and a diff wider than the ticket fails it even when the acceptance criteria pass.

Avoid specific file paths or code snippets: they go stale fast, and a ticket may be picked up weeks later. Name the module, the type or the seam instead, and let the executor orient with `graft` (`graft ask`, `callers`, `skeleton`) rather than a path that has moved. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

(A brief handed straight to an executor *now* — `delegate`'s Goal/Where/Acceptance/Constraints shape — may name paths, because it is used before they can go stale. A ticket may not. Same information, different shelf life.)
