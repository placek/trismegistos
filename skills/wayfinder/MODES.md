# The two modes: chart and work

Reached from `wayfinder` S1. The terms, templates and rules of [`SKILL.md`](SKILL.md) bind every
step. The user may run unblocked tickets in parallel, so expect other sessions to edit
`docs/issues/` at the same time.

## Chart mode

### C1. Name the destination
1. Load `grill` and `domain` (`skill_view`).
2. Grill the user about what the epic is finding its way to.
   It is a spec to hand off, a decision to lock before planning starts, or a change made in place.
3. Write the destination in one or two lines. It fixes the scope and shapes every ticket.
- Post: the user agreed to the written destination.

### C2. Chart the frontier
1. Grill again, breadth-first: the whole space before any one thread.
2. List each open decision, and note which can be taken now.
3. Mark each one "out of scope", "ticket" (you can state its question precisely now) or "fog of war" ([`SCOPE.md`](SCOPE.md)).
- Post: each decision has exactly one mark.
- Next: none is marked "ticket" or "fog of war", or the whole way fits one 100K-token session → STOP: no epic is needed. Ask the user how to proceed.

### C3. Create the epic
1. Choose an `<effort-slug>` that `docs/issues/` does not hold.
2. Load `branching` (`skill_view`) and cut `epic/<effort-slug>` from the base.
3. Create `docs/issues/<effort-slug>/epic.md` from the template.
4. Write the destination, and under Notes: the domain, the skills every session loads, the standing preferences.
5. Write each "fog of war" decision as one item under Not yet specified.
6. Write each "out of scope" decision as one line under Out of scope: the gist and the reason.
- Post: `epic.md` has its five sections, with text under Destination and Notes and no line under Decisions so far.

### C4. Create the tickets
1. For each decision marked "ticket", and no other, create a file from the template, numbered from `01`.
2. Set its `Kind:` by [`TICKET-TYPES.md`](TICKET-TYPES.md).
3. Set its `Blocked by:` to the tickets it waits on, or `none`.
- Post: each of those decisions is one file with `Kind:`, `Status: ready-for-agent` and `Blocked by:` lines.
- Next: Post is true, and no `research` ticket is on the frontier → E1.

### C5. Resolve the research tickets
1. Load `research` (`skill_view`).
2. Claim the lowest-numbered `research` ticket on the frontier.
3. Run `research` on its question: inline when small, a card through `delegate` when big, as `research` states.
4. Record it as W4 does. The answer links the findings file in `docs/findings/`.
5. Repeat from 2 while a `research` ticket is on the frontier, at most once per `research` ticket.
- MUST NOT resolve a ticket of another kind: charting hand-resolves nothing.
- Post: no `research` ticket is on the frontier, and each one that left it is recorded.
- Next: E1.

## Work mode

### W1. Load the epic
1. Load `branching` (`skill_view`) and check out `epic/<effort-slug>`. If it does not exist, cut it from the base.
2. Read `epic.md`. MUST NOT read every ticket body.
3. Run `grep -H -E '^(Kind|Status|Blocked by):' docs/issues/<effort-slug>/[0-9]*.md`.
4. State the destination in one sentence.
- Post: `git branch --show-current` prints `epic/<effort-slug>`, the destination is stated, and each ticket file printed a `Status:` line.

### W2. Claim the ticket
1. If `ticket` is given and is `ready-for-agent`, take it.
   If it is `in-progress`, ask the user whether its session ended; take it on a yes.
2. If `ticket` is not given, take the lowest-numbered one on the frontier. Do not ask the user which.
3. Claim it before any work: set `Status: in-progress` and save the file.
- Post: one ticket is taken, and it is `in-progress`.
- Next: `ticket` is not given, and the epic is clear → DONE.

### W3. Resolve the ticket
1. Read its full body, and that of each ticket its question or `Blocked by:` names.
2. Read the full body of each ticket under Decisions so far that the question depends on.
3. Load each skill that the epic's Notes names (`skill_view`).
4. Resolve it by the entry of its kind in [`TICKET-TYPES.md`](TICKET-TYPES.md). Without a valid `Kind:`, use `grill`.
5. Draft the answer that the entry asks for.
- For HITL, MUST NOT answer for the human: the decision comes from the user in this session.
- Post: the answer is drafted. For HITL, the user gave or confirmed the decision. For a `task`, the work is done.
- Next: the ticket is out of scope → W6.

### W4. Record the answer
1. Read the ticket and `epic.md` again.
2. Append the answer to the ticket under `## Answer`. Link each asset; do not paste it in.
3. Set `Status: done`.
4. Append to Decisions so far, and change nothing else there: `- [<title>](./NN-slug.md): <one-line gist of the answer>`.
- Post: the ticket is `done`, with an `## Answer` and one line under Decisions so far.

### W5. Offer an ADR
1. Apply the three-part test in `domain/ADR-FORMAT.md` to the answer.
2. If it passes, ask the user once whether to record it as an ADR.
3. On a yes, write the ADR (`docs`) with a link to the ticket. The ticket stays the detail.
- Post: the test result is stated, and an ADR exists only if the user said yes.

### W6. Update the epic
1. Read `epic.md` and the list of ticket files again.
2. Create a ticket for each new decision, and each fog of war item, whose question is now precise.
3. Give it the next free number, a `Kind:` ([`TICKET-TYPES.md`](TICKET-TYPES.md)) and a `Blocked by:` line.
4. Delete each item that became a ticket from Not yet specified.
5. Write each other new decision as an item there.
6. Set each ticket that is out of scope, this one included, to `Status: wontfix`. Do not resolve it.
7. Add one line for it under Out of scope, never under Decisions so far: the gist, the reason, the link.
   Remove its number from each `Blocked by:` line: a `wontfix` ticket never becomes `done`.
8. For each other ticket the decision invalidates, correct its question and `Blocked by:`. With no question left, set `wontfix`.
- MUST NOT delete a ticket file (`issues`).
- Post: no item under Not yet specified is also a ticket, and each ticket that is out of scope is `wontfix` with its line.

## Both modes

### E1. Commit the session
1. Stage by name each file this session wrote: `epic.md`, tickets, findings, ADRs, the glossary.
2. Commit them on `epic/<effort-slug>`; the subject names the decision (`branching`).
- MUST NOT stage a ticket that another session has `in-progress`.
- MUST NOT merge the branch before the user asks for it.
- Post: `git status --short` names none of those files.
