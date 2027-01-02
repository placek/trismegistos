# wayfinder: inventory

Source: the four files of the skill at `pre-migration`. The Line column names the file
(SKILL, MODES, TYPES for `TICKET-TYPES.md`, SCOPE) and the line. A markdown link in a
statement is shown as its file name only. Types: action, condition, constraint, fact,
judgment, noise. Mechanisms (S5): delete, script, enforce, strict step, loose step,
reference, definition.

Step IDs: S1 is in `SKILL.md`. C1 to C5 (Chart mode) and W1 to W6 (Work mode) are in
`MODES.md`, where the original steps were.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | SKILL 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | SKILL 12 | A loose idea has arrived, too big for one agent session, and wrapped in fog: the way from here to the **destination** isn't visible yet. | fact | definition | Parameters `idea`, Definitions "Destination" |
| I3 | SKILL 12 | Wayfinding is about finding that way, not charging at the destination. | constraint | strict step | S1 Constraints 1 |
| I4 | SKILL 12 | This skill charts the way as a **shared epic** in the repo's `docs/issues/` directory, | fact | definition | Definitions "Epic", "Chart mode"; S1 Pre |
| I5 | SKILL 12 | then works its **decision tickets** (questions whose resolution is a decision, not slices of a build to execute) one at a time until the route is clear. | fact | definition | Definitions "Ticket", "Work mode", "Clear" |
| I6 | SKILL 14 | Naming the destination is the first act of charting: it shapes every ticket. | constraint | strict step | C1, C1 Constraints |
| I7 | SKILL 14 | It might be a spec to hand off, a decision to lock before planning starts, or a change made in place like a data-structure migration. | fact | definition | Definitions "Destination" |
| I8 | SKILL 18 | Wayfinder is **planning** by default: each ticket resolves a decision, | constraint | strict step | S1 Constraints 1 |
| I9 | SKILL 18 | and the epic is done when the way is clear, with nothing left to decide before someone goes and does the thing. | fact | definition | Definitions "Clear"; W2 Next |
| I10 | SKILL 18 | The pull to just do the work signals the edge of the epic: hand off. | condition | strict step | S1 Constraints 1, STOP |
| I11 | SKILL 18 | An effort can override this in its **Notes**, carrying execution into the epic itself, | condition | strict step | S1 Constraints 1 (exception) |
| I12 | SKILL 18 | but absent that, produce decisions, not deliverables. | constraint | strict step | S1 Constraints 1 |
| I13 | SKILL 22 | Every epic and ticket is a markdown file with a title, so it has a **name**. | fact | definition | Definitions "Name" |
| I14 | SKILL 22 | In everything the human reads (narration, the epic's Decisions-so-far), refer to it by that name, never by a bare number or slug; | constraint | strict step | S1 Constraints 3; W4.5; DONE |
| I15 | SKILL 22 | the name wraps its link (`[Pick the queue](./03-pick-the-queue.md)`). | fact | definition | Definitions "Name" |
| I16 | SKILL 26 | The epic is a single file, `docs/issues/<effort-slug>/epic.md`, the canonical artifact. | fact | definition | Definitions "Epic" |
| I17 | SKILL 26 | Its tickets are numbered files beside it: `docs/issues/<effort-slug>/<NN>-<slug>.md`, numbered from `01`. | fact | definition | Definitions "Ticket" |
| I18 | SKILL 28 | The epic is an **index**, not a store. | fact | definition | Definitions "Epic" |
| I19 | SKILL 28 | It lists the decisions made and points at the tickets that hold their detail; | fact | definition | Definitions "Epic" |
| I20 | SKILL 28 | a decision lives in exactly one place, its ticket, so the epic never restates it, only gists it and links. | constraint | strict step | Definitions "Epic"; W4 Constraints 2 |
| I21 | SKILL 32 | The whole epic at low resolution, loaded once per session. | fact | strict step | Templates; W1.1, W1 Constraints |
| I22 | SKILL 32 | Open tickets are **not** listed: they are the ticket files not yet `done`, found by scanning the directory. | fact | strict step | Templates; W1.2 |
| I23 | SKILL 34-58 | The epic template: title, Destination, Notes, Decisions so far, Not yet specified, Out of scope. | fact | definition | Templates (verbatim) |
| I24 | SKILL 39 | One or two lines; every session orients to it before choosing a ticket. | action | strict step | Templates; C1.4; W1.3 |
| I25 | SKILL 47-49 | the index: one line per done ticket, enough to judge relevance, then zoom the link for the detail the ticket holds | fact | strict step | Templates; W3.3; W4.5 |
| I26 | SKILL 62 | Each ticket is a file beside the epic; its number is its identity. | fact | definition | Definitions "Ticket" |
| I27 | SKILL 62 | Its body is the question, sized to one 100K token agent session: | fact | definition | Definitions "Ticket" |
| I28 | SKILL 64-74 | The ticket template: title, `Kind:`, `Status:`, `Blocked by:`, Question. | fact | definition | Templates (verbatim) |
| I29 | SKILL 76 | Each ticket carries a `Kind:` line, one of `research`, `prototype`, `grill`, `task` (see Ticket Types). | fact | definition | Definitions "Kind"; C4.2; W6 Constraints 1 |
| I30 | SKILL 76 | Fields, `Status:` values, claiming, `Blocked by:` and the frontier follow the `issues` skill (`skill_view`); | action | strict step | S1.1; Definitions "Frontier" |
| I31 | SKILL 76 | an epic ticket is `ready-for-agent` when unclaimed, whatever its kind. | fact | definition | Definitions "Frontier"; C4 Post |
| I32 | SKILL 76 | Take frontier tickets in number order. | constraint | strict step | Parameters `ticket`; W2.2; C5.2 |
| I33 | SKILL 78 | The answer is appended on resolution under `## Answer` (see Work through the epic). | action | strict step | W4.2; C5.5; Definitions "Recorded" |
| I34 | SKILL 78 | Assets created while resolving a ticket are linked from it, not pasted in. | constraint | strict step | W4.3, W4 Constraints 1 |
| I35 | SKILL 82 | Four kinds, on the ticket's `Kind:` line: `research` (AFK), `prototype` (HITL), `grill` (HITL, the default), `task` (manual work that unblocks a decision). | fact | definition | Definitions "Kind", "HITL" |
| I36 | SKILL 82 | Which to pick, and what HITL forbids the agent from standing in for: `TICKET-TYPES.md`. | fact | reference | Definitions "Kind"; C4.2, W3.5 |
| I37 | SKILL 86 | The epic is _deliberately_ incomplete. | fact | delete | none: I91 says the same and stays in `SCOPE.md` |
| I38 | SKILL 86 | Decisions you can tell are coming but cannot yet phrase sharply are **fog of war**: they live in **Not yet specified** and graduate into tickets as the frontier clears them. | fact | definition | Definitions "Fog of war"; W6.4, W6.5 |
| I39 | SKILL 86 | The test is whether you can state the question precisely *now*, not whether you can answer it. | judgment | definition | Definitions "Fog of war"; C2.5 |
| I40 | SKILL 86 | Work past the destination is **out of scope**: `Status: wontfix`, one line in that section, never graduates. | fact | definition | Definitions "Out of scope"; Templates; W6.6, W6.7 |
| I41 | SKILL 86 | Both in full: `SCOPE.md`. | fact | reference | Definitions "Out of scope" |
| I42 | SKILL 90 | Two modes, chart and work through: `MODES.md`. | action | strict step | S1.2 to S1.4, S1 Next |
| I43 | SKILL 90 | Either way, **never resolve more than one ticket per session**, with the exception of research tickets. | constraint | strict step (enforcement candidate) | S1 Constraints 2; W6 Next; C5 Constraints |
| I44 | SKILL 16-88 | Section headings (lines 16, 20, 24, 30, 60, 80, 84, 88). | noise | delete | none: the skeleton's sections replace them |
| I45 | MODES 1-3 | The two modes: chart, and work through. Reached from `wayfinder`'s Invocation section. | fact | reference | `MODES.md` header |
| I46 | MODES 5-7 | Chart the epic. User invokes with a loose idea. | condition | strict step | Parameters `idea`; S1.3 |
| I47 | MODES 9 | **Name the destination.** Load two skills with `skill_view` (`grill` and `domain`) to pin down what this epic is finding its way to: the spec, decision, or change. | action | strict step | C1.1 to C1.4 |
| I48 | MODES 9 | The destination fixes the scope, so it's settled first. | constraint | strict step | C1 Constraints |
| I49 | MODES 10 | **Chart the frontier.** Grill again, **breadth-first** this time: fan out across the whole space rather than deep on any one thread, surfacing the open decisions and the first steps takeable now. | action | strict step | C2.1 to C2.3, C2 Post |
| I50 | MODES 10 | **If this surfaces no fog** (the way to the destination is already clear, the whole journey small enough for one session), you don't need an epic. Stop and ask the user how they'd like to proceed. | condition | strict step | C2 Next |
| I51 | MODES 11 | **Create the epic** (`docs/issues/<effort-slug>/epic.md`): Destination and Notes filled in, Decisions-so-far empty, the fog sketched into **Not yet specified**. | action | strict step | C3.2 to C3.5, C3 Constraints |
| I52 | MODES 12 | **Create the tickets you can specify now** as numbered files beside the epic, each with its `Blocked by:` line. | action | strict step | C4.1, C4.3 |
| I53 | MODES 12 | Everything you can't yet specify stays in **Not yet specified**. | constraint | strict step | C4 Constraints |
| I54 | MODES 13 | **Fire the research subagents.** For each `research` ticket you just created, resolve it by loading the `research` skill, | action | strict step | C5.1, C5.2, C5.8 |
| I55 | MODES 13 | inline when small and as a card through `delegate` when big, | condition | strict step | C5.4 |
| I56 | MODES 13 | its findings land in `docs/findings/` (the `research` skill) and the ticket links them. | action | strict step | C5.5 |
| I57 | MODES 14 | Stop: charting hand-resolves nothing. | constraint | strict step (enforcement candidate) | C5 Constraints 2; C4 Next, C5 Next |
| I58 | MODES 16-18 | Work through the epic. User invokes with an epic (the effort's directory or its `epic.md`). | condition | strict step | Parameters `epic`; S1.2 |
| I59 | MODES 18 | A ticket is **optional**: without one, you pick the next decision, not the user. | condition | strict step | Parameters `ticket`; W2 Constraints 2 |
| I60 | MODES 20 | Load the **epic**: the low-res view, not every ticket body. | action | strict step | W1.1, W1 Constraints |
| I61 | MODES 21 | Choose the ticket. If the user named one, use it. | condition | strict step | W2.1 |
| I62 | MODES 21 | Otherwise take the first frontier ticket in order. | condition | strict step | W2.2 |
| I63 | MODES 21 | **Claim it**: set `Status: in-progress` before any work. | action | strict step (enforcement candidate) | W2.3, W2 Constraints 1 |
| I64 | MODES 22 | Resolve it. | action | strict step | W3.5, W3.7 |
| I65 | MODES 22 | **Zoom as needed**: read the full body of any related or done ticket on demand; | action | strict step | W3.1 to W3.3 |
| I66 | MODES 22 | load whichever skills the `## Notes` block names (`skill_view`). | action | strict step | W3.4 |
| I67 | MODES 22 | If in doubt, load `grill` and `domain`. | condition | strict step | W3.6 |
| I68 | MODES 23 | Record the resolution: append the answer under an **`## Answer`** heading, set **`Status: done`**, and **append a context pointer** to the epic's Decisions-so-far. | action | strict step | W4.2, W4.4, W4.5 |
| I69 | MODES 23 | If the answer passes the three-part test in `domain/ADR-FORMAT.md`, ask the user once whether to record it as an ADR (`docs`): | condition | strict step | W5.1 to W5.3, W5 Constraints 1 |
| I70 | MODES 23 | the ADR links the ticket, and the ticket stays the detail. | constraint | strict step | W5.4, W5 Constraints 2 |
| I71 | MODES 24 | Add newly-surfaced tickets (next free number, with `Blocked by:`); | action | strict step | W6.2, W6 Constraints 1 |
| I72 | MODES 24 | graduate any fog the answer has made specifiable, clearing each graduated patch from **Not yet specified** so it lives only as its new ticket. | action | strict step | W6.4, W6.5 |
| I73 | MODES 24 | If the answer reveals that a ticket (this one or another) sits beyond the destination, **rule it out of scope** rather than resolving it on the route. | condition | strict step | W3 Next; W6.6, W6.7, W6 Constraints 2 |
| I74 | MODES 24 | If the decision invalidates other parts of the epic, update or delete those tickets. | condition | strict step | W6.8, W6.9, W6 Constraints 3 |
| I75 | MODES 26 | The user may run unblocked tickets in parallel, so expect other sessions to be editing `docs/issues/` concurrently. | fact | reference | `MODES.md` header; W4.1, W6.1 |
| I76 | TYPES 1-6 | Ticket types. Reached from `wayfinder` when a ticket is created or claimed: which of the four kinds it is, whether a human has to be in the loop, and which skill resolves it. | fact | reference | `TICKET-TYPES.md` header |
| I77 | TYPES 8 | Every ticket is either **HITL** (human in the loop, worked _with_ a human who speaks for themselves) or **AFK**, driven by the agent alone. | fact | definition | Definitions "HITL" |
| I78 | TYPES 8 | A HITL ticket only resolves through that live exchange; the agent never stands in for the human's side of it (a grilling agent that answers its own questions has broken this). | constraint | strict step (enforcement candidate) | W3 Constraints, W3 Post; `TICKET-TYPES.md` "HITL and AFK" |
| I79 | TYPES 10 | **Research** (AFK): Reading documentation, third-party APIs, or local resources like knowledge bases to surface a fact a decision waits on. | fact | reference | `TICKET-TYPES.md` `research` |
| I80 | TYPES 10 | Resolved by a pass that loads the `research` skill (a card through `delegate` when it is big). | action | reference | `TICKET-TYPES.md` `research`; Definitions "Kind" |
| I81 | TYPES 11 | **Prototype** (HITL): Raise the fidelity of the discussion by making a cheap, rough, concrete artifact to react to (an outline, a rough take, a stub, or UI/logic code) by loading the `prototype` skill. | action | reference | `TICKET-TYPES.md` `prototype`; Definitions "Kind" |
| I82 | TYPES 11 | Links the prototype as an asset. | action | reference | `TICKET-TYPES.md` `prototype`; W4.3 |
| I83 | TYPES 11 | Use when "how should it look" or "how should it behave" is the key question. | fact | reference | `TICKET-TYPES.md` `prototype` |
| I84 | TYPES 12 | **Grill** (HITL): Conversation. The default case. Always load two skills with `skill_view`: `grill` and `domain`. | action | reference | `TICKET-TYPES.md` `grill`; Definitions "Kind"; W3.6 |
| I85 | TYPES 13 | **Task** (HITL or AFK): Manual work that must happen before a _decision_ can be made: nothing to decide, prototype, or research, but the discussion is blocked until it's done. | fact | reference | `TICKET-TYPES.md` `task`; Definitions "Kind" |
| I86 | TYPES 13 | Signing up for a service so its API can be judged, provisioning access, moving data so its shape can be seen. | fact | reference | `TICKET-TYPES.md` `task` |
| I87 | TYPES 13 | This is the one type that _does_ rather than decides, and it earns its place by unblocking a decision, not by delivering the destination. | constraint | reference | `TICKET-TYPES.md` last paragraph; S1 Constraints 1 (exception) |
| I88 | TYPES 13 | The agent drives it alone where it can (AFK); otherwise it hands the human a precise checklist (HITL). | condition | reference | `TICKET-TYPES.md` `task` |
| I89 | TYPES 13 | Resolved when the work is done; the answer records what was done and any resulting facts (credentials location, new URLs, row counts) later tickets depend on. | action | reference | `TICKET-TYPES.md` `task`; W3 Post |
| I90 | SCOPE 1-6 | Fog of war, and out of scope. Reached from `wayfinder` when deciding whether something becomes a ticket, stays in the fog, or falls outside the destination altogether. | fact | reference | `SCOPE.md` header |
| I91 | SCOPE 8 | Don't chart what you can't yet see. | constraint | reference | `SCOPE.md` "Fog of war" |
| I92 | SCOPE 8 | The **fog of war** is the dim view of decisions you can tell are coming but can't pin down, because they hang on questions still open. | fact | reference | `SCOPE.md` "Fog of war"; Definitions "Fog of war" |
| I93 | SCOPE 8 | Resolving a ticket graduates whatever's now specifiable into fresh tickets, until the way to the destination is clear. | fact | reference | `SCOPE.md` "Fog of war"; W6.4 |
| I94 | SCOPE 10 | The epic's **Not yet specified** section is where that dim view is written down: the suspected question, the area to revisit later. | fact | reference | `SCOPE.md` "Fog of war"; C3.5 |
| I95 | SCOPE 10 | It's the undiscovered frontier _toward_ the destination: everything here is in scope, just not sharp enough to ticket. | fact | reference | `SCOPE.md` "Fog of war" |
| I96 | SCOPE 12 | **Fog or ticket?** The test is whether you can state the question precisely now, _not_ whether you can answer it now. | judgment | reference | `SCOPE.md` "Fog of war"; Definitions "Fog of war" |
| I97 | SCOPE 14 | **Ticket when** the question is already sharp, even if it's blocked and you can't act on it yet. | judgment | reference | `SCOPE.md` "Fog of war"; C2.5 |
| I98 | SCOPE 15 | **Not yet specified when** you can't yet phrase it that sharply. | judgment | reference | `SCOPE.md` "Fog of war"; C2.6 |
| I99 | SCOPE 15 | Don't pre-slice the fog into ticket-sized pieces: it's coarser than a ticket, and one patch may graduate into several tickets, or none, once the frontier reaches it. | constraint | reference | `SCOPE.md` "Fog of war" |
| I100 | SCOPE 17 | **Not yet specified** excludes what's already decided (Decisions so far), what's already a live ticket, and what's out of scope (the next section). | constraint | reference | `SCOPE.md` "Fog of war"; W6 Post |
| I101 | SCOPE 19-21 | Out of scope. Fog only ever gathers _toward_ the destination. The destination fixes the scope, so work beyond it is **out of scope**: it isn't fog, and it doesn't belong in **Not yet specified**. | fact | reference | `SCOPE.md` "Out of scope"; Definitions "Out of scope" |
| I102 | SCOPE 21 | It gets its own **Out of scope** section on the epic: work you've consciously ruled out of _this_ effort. Scope, not sharpness, lands it here. | fact | reference | `SCOPE.md` "Out of scope" |
| I103 | SCOPE 23 | Out-of-scope work never graduates; it returns only if the destination is redrawn, and then as a fresh effort. | fact | reference | `SCOPE.md` "Out of scope"; Templates |
| I104 | SCOPE 25 | Ruling something out of scope is a scoping act, not a step on the route. | fact | reference | `SCOPE.md` "Out of scope" |
| I105 | SCOPE 25 | When a ticket that already exists turns out to sit past the destination (mis-scoped in while charting, or exposed by a resolution), **set it to `Status: wontfix`** (unambiguously off the frontier) and leave one line in the **Out of scope** section: the gist plus why it's out of scope, linking the ticket. | action | strict step | W6.6, W6.7; `SCOPE.md` "Out of scope" |
| I106 | SCOPE 25 | It stays out of **Decisions so far**, which records the route actually walked; a scope boundary isn't a step on it. | constraint | strict step | W6 Constraints 2; `SCOPE.md` "Out of scope" |
| I107 | implicit | Choose an effort slug that `docs/issues/` does not hold yet, so that C3 overwrites no epic. | action | strict step | C3.1 |
| I108 | implicit | Read a file of `docs/issues/` again before you edit it (follows from I75). | action | strict step | W4.1, W6.1 |
| I109 | implicit | While charting, write work beyond the destination under Out of scope (follows from I90, I102). | action | strict step | C2.4, C3.6 |
| I110 | implicit | Write a newly surfaced decision that is not precise under Not yet specified (follows from I94, I98). | action | strict step | W6.3 |
| I111 | implicit | A `research` ticket resolved while charting gets the record of any resolved ticket: claim, `## Answer`, `Status: done`, its line under Decisions so far (follows from I30, I33, I25). | action | strict step | C5.3, C5.5 to C5.7 |
| I112 | implicit | Report what the run changed when it ends. | action | strict step | DONE |

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I43 (one Ticket per session), I57 (Chart mode resolves only `research` Tickets), I63 (claim
before any work), I78 (the agent never answers for the human), and the ban on deleting a
Ticket file (M18).

Scripts (S6): none. Each deterministic action is one command and stays inline (W1.2, C3 Post).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository or by another
statement of this skill.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I5, I9 | R5: "the way is clear" has no test | When is the epic done? | (a) every Ticket is `done` or `wontfix`, and Not yet specified is empty; (b) when the user says so | (a), as the term "Clear" |
| M2 | I10 | R5: "hand off" names no receiver | What does the agent do when only doing the work remains? | (a) STOP and report to the user; (b) load `handover`; (c) write a `task` Ticket | (a) |
| M3 | I43 | the exception for research tickets has no path in the work-through steps | Does Work mode take a second Ticket after a `research` Ticket? | (a) no: Work mode ends after one Ticket, as the original steps do; the exception covers C5, and `research` Tickets do not count toward the limit; (b) yes: go back to W2, at most 3 Tickets in one session | (a) |
| M4 | I47 | R6: "pin down" | What shows that the destination is named? | (a) one or two written lines that the user agreed to; (b) the agent's own text | (a) |
| M5 | I2, I50 | R4: "fog" means the unclear way in I50 and a Not yet specified item in I38 | What does "surfaces no fog" test? | (a) no open decision is left, or the whole way fits one session; (b) no Fog of war item exists | (a) **repo**: the parenthesis of I50 |
| M6 | I50 | R5: "small enough for one session" has no size | Which size? | (a) the 100K-token session of I27; (b) the agent's judgment | (a) **repo**: I27 |
| M7 | I54 | R4: "subagents" | Who runs the research? | (a) a pass that loads `research`, a card through `delegate` when big; (b) a sub-agent | (a) **repo**: I80, and `skills/delegate/SKILL.md` (`delegate_task` is off) |
| M8 | I55 | R5: "small" and "big" have no threshold | Who decides inline or card? | (a) the `research` skill; (b) a threshold written here | (a) **repo**: `skills/research/SKILL.md` |
| M9 | I54 | "each `research` ticket you just created" includes blocked ones | Which `research` Tickets does charting resolve? | (a) those on the Frontier, in number order; (b) all of them | (a) **repo**: I32, `skills/issues/SKILL.md` |
| M10 | I54 | R9: the loop has no maximum | What bounds the loop? | (a) one pass for each `research` Ticket that C4 created; (b) a fixed number | (a) |
| M11 | I54 | "resolve it" states no record while charting | What does charting write for a resolved `research` Ticket? | (a) the record of I111: claim, Answer, `done`, Decisions so far line; (b) only the link to the findings | (a) **repo**: I30, I33, I25 |
| M12 | I46, I58 | no "otherwise" branch | What if the user gives both an idea and an epic, or neither? | (a) an epic selects Work mode; an idea alone selects Chart mode; neither goes to STOP; (b) ask the user each time | (a) |
| M13 | I61 | no "otherwise" branch | What if the named ticket is claimed, `done` or `wontfix`? | (a) STOP; (b) take the next Frontier Ticket | (a) **repo**: `skills/issues/SKILL.md` (a claimed ticket is skipped). A named Ticket that is `ready-for-agent` but blocked is taken: the user named it |
| M14 | I62 | no "otherwise" branch | What if no Ticket is on the Frontier? | (a) DONE when the Epic is Clear, else STOP; (b) always STOP | (a) |
| M15 | I65 | R6: "as needed", "on demand", "related" | Which Ticket bodies does the agent read? | (a) those that the Question or `Blocked by:` names, and those whose Decisions so far line the Question depends on; (b) every done Ticket | (a) **repo**: I25 |
| M16 | I67 | R6: "if in doubt" | When do `grill` and `domain` load by default? | (a) when the Ticket has no valid `Kind:` line; (b) whenever Notes names no skill | (a) **repo**: I35 and I84 (`grill` is the default) |
| M17 | I68 | R4: "context pointer" and "one line per done ticket" name one thing | What is appended to Decisions so far? | (a) the line of the Epic template; (b) free text | (a) **repo**: I25 |
| M18 | I74 | conflict with `issues` ("A file keeps its path for life"); a deletion is destructive | What happens to a Ticket that the decision invalidates? | (a) delete the file after the user confirms; (b) never delete: correct its Question and `Blocked by:`, or set `Status: wontfix` when no question is left; (c) STOP and ask | (b) **repo**: `skills/issues/SKILL.md` |
| M19 | I69 | no "otherwise" branch | What if the answer fails the test, or the user does not say yes? | (a) write no ADR and go on; (b) STOP | (a) |
| M20 | I73 | the branch "this one" has no path | Where does a claimed Ticket go when it is Out of scope? | (a) W3 sends it to W6, which sets `wontfix`; W4 and W5 do not run; (b) STOP | (a) |
| M21 | I75 | a fact with no action | What does the agent do about the other sessions? | (a) read a file again before editing it, and change only the lines its step names; (b) nothing | (a) |
| M22 | I88 | R6: "where it can" | When does the agent do a `task` alone? | (a) when its tools and access can do every action; (b) it always tries first | (a) |
| M23 | I88 | R6: "precise checklist" | What makes the checklist precise? | (a) one action per item; (b) no test | (a) |
| M24 | I38, I72, I93 to I99 | R4: "sharp", "precisely", "specify", "specifiable" name one concept; "patch", "dim view" and "fog" name one entry; "way" and "route" name one thing | Which terms stay? | (a) "precise", "item", "way"; (b) "sharp", "patch", "route" | (a): I39 already says "precisely" |
| M25 | I3, I8, I12, I87 | conflict: "produce decisions, not deliverables" and a `task` that "does rather than decides" | Is a `task` an exception to the planning rule? | (a) yes, named beside the Notes exception; (b) no | (a) **repo**: I87 |
| M26 | I63 | STOP after the claim leaves the Ticket `in-progress` | What does STOP do with a claimed Ticket? | (a) leave the Status and name the Ticket in the report; (b) set it back to `ready-for-agent` | (a) |
| M27 | I52 | no "otherwise" branch | What if charting finds no decision precise enough for a Ticket? | (a) DONE: the Epic holds only Fog of war; (b) STOP | (a) |

## Compact pass

- Deleted terms: "Destination" (I2, I7) → C1.2 and the epic template; "Recorded" → W4 Post; "Chart mode", "Work mode" → parameters `idea`, `epic`; "Frontier" (I30, I31) → the line under the definitions.
- "Name" (I13 to I15) → the third rule after S1. "Kind" now leaves HITL, AFK and the skill of each kind to `TICKET-TYPES.md`.
- S1 Constraints → the rules after S1 Next. S1 Pre is gone: the paths say it.
- C5.3, C5.5 to C5.7 (I111) → C5.2 and C5.4, which cites W4. The loop bound of C5 → C5.5.
- C2.4 to C2.6 → C2.3. W2 Constraints → W2.2, W2.3. W4 Constraints → W4.2, W4.4. W6 Constraints → W6.3, W6.6, W6.7.
- `SCOPE.md` and `TICKET-TYPES.md`: needless capitals undone, rules unchanged.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- a resumed run did not find its `in-progress` ticket
- a ticket blocked by a `wontfix` one never reached the frontier
- no step said whether and where to commit the epic. Owner's decision, 2027-01-02: at the end of each session, on its own branch `epic/<effort-slug>` (C3, W1, E1)
