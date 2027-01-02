# Ticket types

Reached from `wayfinder` steps C4 and W6, to choose the Kind of a new Ticket, and from
step W3, to resolve a Ticket by its Kind.

## HITL and AFK

Every Ticket is HITL or AFK (Definitions in `SKILL.md`). A HITL Ticket resolves only through
the live exchange with the human. The agent MUST NOT stand in for the human's side of it: a
grilling agent that answers its own questions has broken this rule.

## The four Kinds

### `research` (AFK)
- Pick it when: a decision waits on a fact that is found by reading documentation, third-party APIs, or local resources like knowledge bases.
- Resolve it by: a pass that loads the `research` skill, as a card through `delegate` when it is big. `research` states which.
- The Answer records: the link to the findings file in `docs/findings/`.

### `prototype` (HITL)
- Pick it when: "how should it look" or "how should it behave" is the key question.
- Resolve it by: loading the `prototype` skill. Make a cheap, rough, concrete artifact for the human to react to: an outline, a rough take, a stub, or UI or logic code. It raises the fidelity of the discussion.
- The Answer records: the decision, and the link to the prototype as an asset.

### `grill` (HITL)
- Pick it when: the decision is made in conversation. This is the default Kind.
- Resolve it by: loading two skills with `skill_view`, `grill` and `domain`. Always load both.
- The Answer records: the decision.

### `task` (HITL or AFK)
- Pick it when: manual work must happen before a decision can be made. There is nothing to decide, prototype or research, but the discussion is blocked until the work is done. Examples: signing up for a service so its API can be judged, provisioning access, moving data so its shape can be seen.
- Resolve it by: doing the work. If the agent's tools and access can do every action, the agent does it alone (AFK). Otherwise the agent hands the human a checklist with one action per item (HITL). The Ticket is resolved when the work is done.
- The Answer records: what was done, and each resulting fact that later Tickets depend on (credentials location, new URLs, row counts).

A `task` is the one Kind that does the work and decides nothing. It earns its place by
unblocking a decision, not by delivering the Destination.
