# Fog of war, and Out of scope

Reached from `wayfinder` steps C2, C4 and W6, to decide whether a decision becomes a
Ticket, stays Fog of war, or is Out of scope.

## Fog of war

Do not chart what you cannot see yet. Fog of war is the dim view of decisions that you can
tell are coming but cannot state precisely, because they hang on questions still open. Each
Ticket that resolves makes part of it precise. That part graduates into new Tickets, until
the Epic is Clear.

The Epic's Not yet specified section is where Fog of war is written down, one item for each
suspected question or area to visit again later. It is the undiscovered Frontier toward the
Destination: every item there is in scope, and not yet precise enough for a Ticket.

**Fog of war or Ticket?** The test is whether you can state the question precisely now, not
whether you can answer it now.

- **Ticket when** the question is precise already, even if it is blocked and you cannot act on it yet.
- **Not yet specified when** you cannot yet state it that precisely.
- Do not slice Fog of war into Ticket-sized pieces. An item is coarser than a Ticket: one item can graduate into several Tickets, or none, when the Frontier reaches it.

Not yet specified MUST NOT hold a decision already made (Decisions so far), a live Ticket,
or Out of scope work.

## Out of scope

Fog of war gathers only toward the Destination. The Destination fixes the scope, so work
beyond it is Out of scope. It is not Fog of war, and it does not go under Not yet specified.
It goes in the Epic's Out of scope section: work that you have consciously ruled out of this
effort. Scope puts it there, not a lack of precision.

Out of scope work never graduates. It returns only if the Destination is redrawn, and then
as a new effort.

Ruling work Out of scope is a scoping act, not a step on the way. So an Out of scope Ticket
stays out of Decisions so far, which records the way that was walked.

An existing Ticket can be beyond the Destination: scoped in by mistake while charting, or
exposed by a resolution. Step W6 sets it to `Status: wontfix`, which takes it off the
Frontier, and adds one line under Out of scope: the gist, why it is Out of scope, and the
link to the Ticket.
