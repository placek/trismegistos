# The two modes: chart, and work through

Reached from `wayfinder`'s Invocation section. Charting is one session's work and
hand-resolves nothing; working through resolves one ticket, claims it first, and records
the answer. Never more than one ticket per session, research excepted.

### Chart the epic

User invokes with a loose idea.

1. **Name the destination.** Load two skills with `skill_view` (`grill` and `domain`) to pin down what this epic is finding its way to: the spec, decision, or change. The destination fixes the scope, so it's settled first.
2. **Chart the frontier.** Grill again, **breadth-first** this time: fan out across the whole space rather than deep on any one thread, surfacing the open decisions and the first steps takeable now. **If this surfaces no fog** (the way to the destination is already clear, the whole journey small enough for one session), you don't need an epic. Stop and ask the user how they'd like to proceed.
3. **Create the epic** (`docs/issues/<effort-slug>/epic.md`): Destination and Notes filled in, Decisions-so-far empty, the fog sketched into **Not yet specified**.
4. **Create the tickets you can specify now** as numbered files beside the epic, each with its `Blocked by:` line. Blocking sorts them into the frontier and the blocked; everything you can't yet specify stays in the fog: the **Not yet specified** section.
5. **Fire the research subagents.** For each `research` ticket you just created, resolve it by loading the `research` skill, inline when small and as a card through `delegate` when big, its findings land in `docs/findings/` (the `research` skill) and the ticket links them.
6. Stop: charting is one session's work; it hand-resolves nothing.

### Work through the epic

User invokes with an epic (the effort's directory or its `epic.md`). A ticket is **optional**: without one, you pick the next decision, not the user.

1. Load the **epic**: the low-res view, not every ticket body.
2. Choose the ticket. If the user named one, use it. Otherwise take the first frontier ticket in order. **Claim it**: set `Status: in-progress` before any work.
3. Resolve it. **Zoom as needed**: read the full body of any related or done ticket on demand; load whichever skills the `## Notes` block names (`skill_view`). If in doubt, load `grill` and `domain`.
4. Record the resolution: append the answer under an **`## Answer`** heading, set **`Status: done`**, and **append a context pointer** to the epic's Decisions-so-far. If the answer passes the three-part test in `domain/ADR-FORMAT.md`, ask the user once whether to record it as an ADR (`docs`): the ADR links the ticket, and the ticket stays the detail.
5. Add newly-surfaced tickets (next free number, with `Blocked by:`); graduate any fog the answer has made specifiable, clearing each graduated patch from **Not yet specified** so it lives only as its new ticket. If the answer reveals that a ticket (this one or another) sits beyond the destination, **rule it out of scope** rather than resolving it on the route. If the decision invalidates other parts of the epic, update or delete those tickets.

The user may run unblocked tickets in parallel, so expect other sessions to be editing `docs/issues/` concurrently.
