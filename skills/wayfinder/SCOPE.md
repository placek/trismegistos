# Fog of war, and out of scope

Reached from `wayfinder` steps C2, C4 and W6, to decide whether a decision becomes a
ticket, stays fog of war, or is out of scope.

## Fog of war

Do not chart what you cannot see yet. Fog of war is the dim view of decisions that you can
tell are coming but cannot state precisely, because they hang on questions still open. Each
ticket that resolves makes part of it precise. That part graduates into new tickets, until
the epic is clear.

The epic's Not yet specified section is where fog of war is written down, one item for each
suspected question or area to visit again later. It is the undiscovered frontier toward the
destination: every item there is in scope, and not yet precise enough for a ticket.

**Fog of war or ticket?** The test is whether you can state the question precisely now, not
whether you can answer it now.

- **Ticket when** the question is precise already, even if it is blocked and you cannot act on it yet.
- **Not yet specified when** you cannot yet state it that precisely.
- Do not slice fog of war into ticket-sized pieces. An item is coarser than a ticket: one item can graduate into several tickets, or none, when the frontier reaches it.

Not yet specified MUST NOT hold a decision already made (Decisions so far), a live ticket,
or work that is out of scope.

## Out of scope

Fog of war gathers only toward the destination. The destination fixes the scope, so work
beyond it is out of scope. It is not fog of war, and it does not go under Not yet specified.
It goes in the epic's Out of scope section: work that you have consciously ruled out of this
effort. Scope puts it there, not a lack of precision.

Out of scope work never graduates. It returns only if the destination is redrawn, and then
as a new effort.

Ruling work out of scope is a scoping act, not a step on the way. So such a ticket
stays out of Decisions so far, which records the way that was walked.

An existing ticket can be beyond the destination: scoped in by mistake while charting, or
exposed by a resolution. Step W6 sets it to `Status: wontfix`, which takes it off the
frontier, and adds one line under Out of scope: the gist, why it is out of scope, and the
link to the ticket.
