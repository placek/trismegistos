# The two modes: Chart and Work

Reached from `wayfinder` step S1, with one mode selected. These steps use the Parameters,
Definitions, Templates, STOP and DONE of `SKILL.md`. The Constraints of S1 bind every step
here.

The user MAY run unblocked Tickets in parallel, so other sessions edit `docs/issues/` at the
same time.

## Chart mode

The user gave `idea`. Chart mode resolves no Ticket by hand: only `research` Tickets
resolve here.

### C1. Name the Destination
- Pre: S1 selected Chart mode.
- Do:
  1. Load `grill` with `skill_view`.
  2. Load `domain` with `skill_view`.
  3. Grill the user about what the Epic is finding its way to: a spec, a decision or a change.
  4. Write the Destination in one or two lines.
- Constraints: You MUST NOT start C2 before the Destination is settled. It fixes the scope and shapes every Ticket.
- Post: The user agreed to the written Destination in this session.
- Next: Post is true → C2. Anything else → STOP.

### C2. Chart the Frontier
- Pre: C1 Post is true.
- Do:
  1. Grill again, breadth-first: cover the whole space before you go deep on one thread.
  2. List each open decision.
  3. Mark each decision that can be taken now: it waits on no other decision.
  4. If a decision is beyond the Destination, mark it "Out of scope".
  5. If you can state the question of another decision precisely now, mark it "Ticket".
  6. Mark each remaining decision "Fog of war" ([`SCOPE.md`](SCOPE.md)).
- Post: A list of open decisions exists, and each one has exactly one of the three marks.
- Next:
  | Result | Go to |
  |---|---|
  | The list holds no "Ticket" and no "Fog of war" mark, or the whole way to the Destination fits one 100K-token session: no Epic is required | STOP, and ask the user how they want to proceed |
  | Post is true | C3 |
  | Anything else | STOP |

### C3. Create the Epic
- Pre: C2 sent you here.
- Do:
  1. Choose an `<effort-slug>` that `docs/issues/` does not hold.
  2. Create `docs/issues/<effort-slug>/epic.md` from the Epic template.
  3. Write the Destination from C1 under Destination.
  4. Write under Notes: the domain, the skills every session loads, the standing preferences for this effort.
  5. Write each Fog of war decision from C2 as one item under Not yet specified.
  6. Write each Out of scope decision from C2 as one line under Out of scope: the gist and the reason.
- Constraints: You MUST NOT write a line under Decisions so far in this step.
- Post: `grep -c '^## ' docs/issues/<effort-slug>/epic.md` prints 5. Destination and Notes hold text. Decisions so far holds no line.
- Next: Post is true → C4. Anything else → STOP.

### C4. Create the Tickets
- Pre: C3 Post is true.
- Do:
  1. For each decision marked "Ticket" in C2, create a file from the Ticket template, numbered from `01`.
  2. Set its `Kind:` by [`TICKET-TYPES.md`](TICKET-TYPES.md).
  3. Set its `Blocked by:` to the numbers of the Tickets it waits on, or to `none`.
- Constraints: You MUST NOT create a Ticket for a Fog of war item. It stays under Not yet specified.
- Post: Each decision marked "Ticket" is one file with a `Kind:` line, `Status: ready-for-agent` and a `Blocked by:` line.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and a `research` Ticket is on the Frontier | C5 |
  | Post is true, and no `research` Ticket is on the Frontier | DONE |
  | Anything else | STOP |

### C5. Resolve the research Tickets
- Pre: C4 sent you here.
- Do:
  1. Load `research` with `skill_view`.
  2. Select the lowest-numbered `research` Ticket from C4 that is on the Frontier.
  3. Claim it: set `Status: in-progress` and save the file.
  4. Run `research` on its Question: inline when small, a card through `delegate` when big. `research` states which.
  5. Append `## Answer` to the Ticket, with a link to the findings file in `docs/findings/`.
  6. Set the Ticket's `Status: done`.
  7. Append the Ticket's line under Decisions so far, in the form the Epic template shows.
  8. If another `research` Ticket from C4 is on the Frontier, go back to sub-step 2.
- Constraints:
  - You MUST NOT run sub-steps 2 to 7 more times than C4 created `research` Tickets.
  - You MUST NOT resolve a Ticket of another Kind: charting hand-resolves nothing.
- Post: No `research` Ticket from C4 is on the Frontier. Each one that left it is Recorded and links a findings file.
- Next: Post is true → DONE. Anything else → STOP.

## Work mode

The user gave `epic`. `ticket` is optional.

### W1. Load the Epic
- Pre: S1 selected Work mode.
- Do:
  1. Read the `epic.md` that `epic` names.
  2. Run `grep -H -E '^(Kind|Status|Blocked by):' docs/issues/<effort-slug>/[0-9]*.md`.
  3. State the Destination in one sentence.
- Constraints: You MUST NOT read every Ticket body. The Epic is the low-resolution view.
- Post: The Destination is stated, and sub-step 2 printed a `Status:` line for each Ticket file.
- Next: Post is true → W2. Anything else → STOP.

### W2. Claim the Ticket
- Pre: W1 Post is true.
- Do:
  1. If `ticket` is given and its Status is `ready-for-agent`, select it.
  2. If `ticket` is not given, select the lowest-numbered Ticket on the Frontier.
  3. If a Ticket is selected, set its `Status: in-progress` and save the file.
- Constraints:
  - You MUST NOT do any work on the Ticket before sub-step 3.
  - If `ticket` is not given, you MUST NOT ask the user which Ticket to take. You pick the next decision.
- Post: The selected Ticket's file holds `Status: in-progress`.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | W3 |
  | `ticket` is not given, and the Epic is Clear | DONE |
  | Anything else | STOP |

### W3. Resolve the Ticket
- Pre: W2 Post is true.
- Do:
  1. Read the full body of the Ticket.
  2. Read the full body of each Ticket that its Question or its `Blocked by:` line names.
  3. If the Question depends on a decision under Decisions so far, read the full body of that decision's Ticket.
  4. Load each skill that the Epic's Notes names, with `skill_view`.
  5. Do the entry of the Ticket's Kind in [`TICKET-TYPES.md`](TICKET-TYPES.md).
  6. If the Ticket has no valid `Kind:` line, do the `grill` entry: load `grill` and `domain`.
  7. Draft the Answer: what the entry of the Kind says the Answer records.
- Constraints: For a HITL Kind, you MUST NOT answer for the human. The decision comes from the user in this session.
- Post: The Answer is drafted. For a HITL Kind, the user gave or confirmed its decision in this session. For a `task`, the work is done.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | W4 |
  | The Ticket is Out of scope | W6 |
  | Anything else | STOP |

### W4. Record the Answer
- Pre: W3 Post is true.
- Do:
  1. Read the Ticket file and `epic.md` again.
  2. Append the Answer to the Ticket under `## Answer`.
  3. Link from the Answer each asset that W3 created.
  4. Set the Ticket's `Status: done`.
  5. Append to Decisions so far: `- [<Name>](./NN-slug.md): <one-line gist of the answer>`.
- Constraints:
  - You MUST NOT paste an asset into the Ticket.
  - You MUST NOT restate the decision in the Epic: one line of gist, and the link.
  - You MUST NOT change any other line of `epic.md` in this step.
- Post: The Ticket is Recorded.
- Next: Post is true → W5. Anything else → STOP.

### W5. Offer an ADR
- Pre: W4 Post is true.
- Do:
  1. Apply the three-part test in `domain/ADR-FORMAT.md` to the Answer.
  2. If the Answer passes all three parts, ask the user once whether to record it as an ADR.
  3. If the user says yes, write the ADR: follow `domain/ADR-FORMAT.md` and the `docs` skill.
  4. If you wrote an ADR, link the Ticket from it.
- Constraints:
  - You MUST NOT ask a second time.
  - You MUST NOT move the detail out of the Ticket. The Ticket stays the detail.
- Post: The test result is stated. An ADR that links the Ticket exists only if the Answer passed and the user said yes.
- Next: Post is true → W6. Anything else → STOP.

### W6. Update the Epic
- Pre: W5 Post is true, or W3 sent you here.
- Do:
  1. Read `epic.md` and the list of Ticket files again.
  2. For each new decision the Answer surfaced that you can state precisely now, create a Ticket.
  3. Write each other new decision as one item under Not yet specified.
  4. For each Fog of war item the Answer made precise, create its Tickets.
  5. Delete each such item from Not yet specified: it lives only as its Tickets.
  6. For each Ticket that is Out of scope, this one included, set `Status: wontfix`.
  7. For each such Ticket, add one line under Out of scope: the gist, the reason, the link.
  8. For each other Ticket that the decision invalidates, correct its Question and its `Blocked by:` line.
  9. If an invalidated Ticket has no question left, set its `Status: wontfix`.
- Constraints:
  - You MUST give each new Ticket the next free number, a `Kind:` line ([`TICKET-TYPES.md`](TICKET-TYPES.md)) and a `Blocked by:` line.
  - You MUST NOT resolve an Out of scope Ticket, and you MUST NOT add it to Decisions so far ([`SCOPE.md`](SCOPE.md)).
  - You MUST NOT delete a Ticket file: `issues` keeps a file's path for life.
- Post: Each new Ticket has `Kind:`, `Status:` and `Blocked by:` lines. No item under Not yet specified is also a Ticket. Each Out of scope Ticket holds `Status: wontfix` and has one line under Out of scope.
- Next: Post is true → DONE. Anything else → STOP.
