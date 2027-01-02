# delegate: inventory

Source: `SKILL.md`, `HANDOFF.md` and `RULES.md` at `pre-migration`. Types: action,
condition, constraint, fact, judgment, noise. Mechanisms (S5): delete, script, enforce,
strict step, loose step, reference, definition. No statement was deleted, and no script was
needed: every deterministic action here is one existing command or one tool call.

New files: `FACTS.md` (facts moved out of `SKILL.md`). `HANDOFF.md` is rewritten as steps
H1 to H4. `RULES.md` keeps its rules; each now names the step it binds.

## S3 and S5. Statements of `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | You keep the plan and the gates; someone else types the code. | fact | reference | `RULES.md` head |
| I3 | 12-13 | Everything you hand over is a card | constraint | definition | Definitions "Card" |
| I4 | 13 | there are exactly two receivers | fact | definition | Definitions "Receiver" |
| I5 | 17 | `claudius`: `claude -p` on Paweł's subscription, in a checkout, with its own tools and subagents | fact | definition, reference | Definitions "`claudius`"; `FACTS.md` Definitions |
| I6 | 17 | `claudius`: first, for work in a repository: it reads the tree, edits, runs the checks, commits | condition | strict step | S2.3; `FACTS.md` Definitions |
| I7 | 18 | `heavy`: Hermes on `claude-sonnet-5` through the Anthropic API, with the `coding` tools and the operator's signing key | fact | definition, reference | Definitions "`heavy`"; `FACTS.md` Definitions |
| I8 | 18 | `heavy`: when `claudius` failed or is locked out of the subscription | condition | strict step | S2.1 |
| I9 | 18 | `heavy`: and for thinking over text (a design, a review) | condition | strict step | S2.2, Definitions "Text work" |
| I10 | 20-21 | `claudius` spends subscription hours, `heavy` spends metered tokens, so claudius goes first and heavy is the fallback. | fact | definition | Definitions "`claudius`", "`heavy`" |
| I11 | 21-22 | Pure reasoning over text, with nothing to run, can go straight to `heavy`. | condition | strict step | S2.2, Definitions "Text work" |
| I12 | 24 | `delegate_task` is off in this profile (`agent.disabled_toolsets`). | fact | definition, reference | Definitions "Child"; `FACTS.md` Definitions |
| I13 | 24-26 | Where older notes mention a child or a sub-agent, read "a card" if the work is big and "a pass of your own, inline" if it is small | fact | definition | Definitions "Child" |
| I14 | 26 | nothing runs in parallel on the one model slot. | fact | definition | Definitions "Child" |
| I15 | 28 | Mechanical work — commits, moving files, surgical edits — is yours. | fact | definition | Definitions "Mechanical work" |
| I16 | 28 | Do it; don't delegate it. | constraint | strict step | S0.1, S0 Next |
| I17 | 29-30 | Spawning a card for a typo is as much a failure as grinding a task that does not fit and producing a half-change. | fact | definition | Definitions "Mechanical work" |
| I18 | 32 | 1. The artefact is a brief | fact | strict step | S1 heading |
| I19 | 34 | A card body is read cold. | fact | definition | Definitions "Brief" |
| I20 | 34 | Same standard as a ticket | constraint | definition | Definitions "Brief" |
| I21 | 34-35 | for work that already has a `docs/issues/` ticket, name it rather than inline it | condition | strict step | S1.3 |
| I22 | 37-44 | The six-line brief: Goal, Where, Branch, Acceptance, Constraints, Context. | fact | definition | Definitions "Brief" (block unchanged), S1.2 |
| I23 | 46 | No acceptance command means it is not ready to delegate. | constraint | strict step | S1 Post, S1 Next |
| I24 | 46-47 | Write the failing test first (`/tdd`), then hand over making it pass. | action | strict step | S1.1 |
| I25 | 49 | Nothing of Paweł's own data goes in a brief. | constraint | strict step (enforcement candidate) | S1 Constraints, S1 Post |
| I26 | 49-50 | `heavy` and `claudius` are the only things here that are not local. | fact | definition, reference | Definitions "Own data"; `FACTS.md` Definitions |
| I27 | 50-51 | A brief names a file and a question; it never carries a quoted mail, an agenda or a day from the journal. | constraint | strict step | S1 Constraints, Definitions "Own data" |
| I28 | 51 | If the work genuinely needs that content, the work is yours. | condition | strict step | S0.2, S0 Next |
| I29 | 53-59 | 2. Hand it over. For work in a repository: `claude_card(brief=<the brief>, workdir=<the checkout>)` | action | strict step | S2.5 |
| I30 | 61 | It asks the user first | fact | strict step | S2 Constraints |
| I31 | 61-62 | that approval is carried to the run as a one-time token, so you cannot give it yourself | constraint | strict step, reference | S2 Constraints; `FACTS.md` S2 |
| I32 | 62-63 | and a card you write by hand with `kanban_create` will be refused by the worker. | constraint | strict step | S2 Constraints; `FACTS.md` S2 |
| I33 | 63 | The call returns a card id. | fact | strict step | S2 Post |
| I34 | 65-66 | For `heavy`, `heavy_card(brief=<the brief>, workdir=<the checkout>)` (omit `workdir` for work over text). | action | strict step | S2.6 |
| I35 | 66 | It asks the user first as well: it spends metered money. | fact | strict step, reference | S2 Constraints; `FACTS.md` S2 |
| I36 | 66-67 | It is a plugin tool, not `kanban_create`, because that tool is not in the toolsets every surface keeps. | fact | reference | `FACTS.md` S2 |
| I37 | 67-68 | Say in the brief what `claudius` tried, if it did. | action | strict step | S2.4 |
| I38 | 68 | Those two assignees are the only ones the board has. | fact | definition | Definitions "Receiver" |
| I39 | 70-74 | 3. Wait for it, and say that you are waiting. `kanban_await(task=<id>)`, blocks up to 300 s, 380 s maximum | action | strict step | S3.2 |
| I40 | 76-77 | Hermes abandons any tool call at 420 s, so a long run comes back `done: false` with the same id. | fact | reference | `FACTS.md` S3 |
| I41 | 77 | That is not a failure: tell the user it is still going and call again. | action | strict step | S3.3, S3 Constraints |
| I42 | 79 | Say it out loud before you block. | action | strict step | S3.1 |
| I43 | 79 | A silent turn that lasts five minutes reads as a hang. | fact | reference | `FACTS.md` S3 |
| I44 | 80-81 | A card you stop waiting for is marked, and the robot reads its summary out loud when it closes. | fact | reference | `FACTS.md` S3 |
| I45 | 81 | So abandoning a wait is a choice with a consequence, not a loss. | fact | reference | `FACTS.md` S3 |
| I46 | 83-86 | The answer comes back in one of two shapes: In the card — `summary` is one or two sentences. This is what mail-sized results use, and what the robot reads aloud. | fact | reference | `FACTS.md` S3; S4.3 reads `summary` |
| I47 | 87-88 | In a file — `report` names `RAPORT.md` in the card's workspace when the receiver wrote one. | fact | strict step, reference | S3.4; `FACTS.md` S3 |
| I48 | 88 | Read it before you summarise it; a report you have not opened is not evidence. | action | strict step | S3.4; `FACTS.md` S3 |
| I49 | 90 | 4. Verify — every card, without exception | constraint | strict step (enforcement candidate) | S4 heading; every S3 exit but STOP goes to S4 |
| I50 | 92 | Run the acceptance command yourself. Read the output. | action | strict step | S4.1 |
| I51 | 92-93 | The receiver's "done" is a claim; `/verify` applies in full, and a stronger model's claim is still a claim. | constraint | strict step | S4.1, S4 Constraints; `FACTS.md` S4 |
| I52 | 94 | Read `git status` and `git diff --stat` in the checkout. | action | strict step | S4.2 |
| I53 | 94-95 | Changes outside the brief's scope are a failure even when the acceptance command passes. | constraint | definition | Definitions "Failure" |
| I54 | 96-97 | Both receivers cut the branch the brief names and commit their own work there, in atomic commits (`branching`). | fact | reference | `FACTS.md` S4; the `Branch:` line of the Brief |
| I55 | 97-98 | Reconcile what the summary says against the branch's log and the tree, item by item | action | strict step | S4.3 |
| I56 | 98 | and finish the remainder inline, on that same branch. | action | strict step | S4.4 |
| I57 | 99-100 | Record the attempt's outcome with `record_outcome` (`receiver='claude'` for claudius, `'heavy'` for heavy). | action | strict step | S4.5, S4 Post |
| I58 | 100 | An unrecorded attempt is itself a finding. | fact | reference | `FACTS.md` S4 |
| I59 | 102-104 | 5. On a failed check. Park it rather than building on it. | constraint | strict step | S5 heading, S5 Constraints |
| I60 | 104-105 | Work the receiver left uncommitted: `git stash push -m "card <id>"`. | action | strict step | S5.1 |
| I61 | 105-106 | Work it committed: leave its branch unmerged and switch back to where you were | action | strict step | S5.2 |
| I62 | 106 | the branch is the record of the attempt. | fact | reference | `FACTS.md` S5 |
| I63 | 107 | Decide between three moves, and say which one you took | judgment | loose step | S5.3, S5 Post |
| I64 | 108 | retry with a tighter brief or a smaller slice | condition | strict step | S5 Next → S1 |
| I65 | 109 | if it was `claudius`, hand the same brief to `heavy` | condition | strict step | S5 Next → S2 |
| I66 | 110 | do the work inline. | condition | strict step | S5 Next → DONE |
| I67 | 112 | Do not loop | constraint | strict step (enforcement candidate) | S5 Constraints (3 Cards); `FACTS.md` S5 |
| I68 | 112 | and do not hand-patch a result into passing. | constraint | strict step | S5 Constraints |
| I69 | 114-117 | The bare handle: `claude_task(brief, workdir)` is the same Claude Code run without a card, for when the user asks for it directly and nobody is going to wait on a board: `HANDOFF.md`. | condition | strict step | S1 Next → H1; `HANDOFF.md` head |
| I70 | 119-121 | Rules: the standing rules for any delegation: `RULES.md`. | fact | reference | pointer under the title |
| I71 | implicit | Decide whether the work is handed over at all, before a brief is written. | action | strict step | S0 |
| I72 | implicit | Choose the receiver before the tool call. | action | strict step | S2.1 to S2.3 |
| I73 | implicit | The checks on the tree need a checkout. | condition | strict step | S4.2, S4.3 |
| I74 | implicit | Report the outcome of the delegation to the user. | action | strict step | DONE |

## Statements of `HANDOFF.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| F1 | 1-4 | The hand-off the user asks for. `claude_task(brief, workdir, ticket?, max_turns?)` — Claude Code on the Max subscription, running natively on this machine, in the background. | fact | definition | `HANDOFF.md` Definitions "Run" |
| F2 | 4-5 | Started by the user's ask, not by a failed check. | constraint | strict step | H1 Pre |
| F3 | 7-10 | The receiver has none of this conversation and may have no ticket, so the brief carries what a ticket would: what must be true afterwards, where, and the exact command that proves it. | fact | reference | `HANDOFF.md` Facts |
| F4 | 11 | The shape in `SKILL.md` §1 applies. | constraint | strict step | H1 Pre ("S1 Post is true") |
| F5 | 11-12 | Pass `ticket` as well when one exists — it is named for the receiver to read from its own cwd, never inlined | condition | strict step | H1.2; `HANDOFF.md` Facts |
| F6 | 12-13 | and keep the user's own words rather than paraphrasing them into your own. | constraint | strict step | H1.1 |
| F7 | 15-16 | The gate prompt shows the opening of the brief, the directory and the uncommitted-change count. | fact | reference | `HANDOFF.md` Facts |
| F8 | 16-17 | That is what the user is consenting to, so a brief that hides the real work behind "do the thing" makes their yes meaningless. | constraint | strict step | H1 Constraints |
| F9 | 19-21 | It must be under `escalate.workdir_roots`, and a guessed path only burns a refusal. | constraint | strict step | H1 Constraints, Definitions "Workdir roots" |
| F10 | 21-23 | When the list is not already in context, read it from the plugin's `settings.py`, or from an `escalate.yaml` beside the profile config if one exists. | condition | strict step | H1.3, H1.5; `HANDOFF.md` Facts |
| F11 | 25-26 | From the sandbox that file is not on disk. Your terminal is a container; the plugin and its settings live on the host. | fact | reference | `HANDOFF.md` Facts |
| F12 | 26-28 | What you can see is the mount: a checkout under a host-partition mount (`mount` shows `/srv/data/projects` as rw ext4) has the same path on both sides, so it is a valid workdir as-is. | fact | reference | `HANDOFF.md` Facts |
| F13 | 28 | Check the mount rather than guessing the path. | action | strict step | H1.4, H1 Constraints |
| F14 | 30 | A bare checkout is a fine workdir even when the task is read-only and carries no ticket. | fact | reference | `HANDOFF.md` Facts |
| F15 | 32-35 | `claude_status(run)` gives turns taken, the tool it is in, and how long it has been going; once the run is over, the same call collects the outcome and reports it. | fact | reference | `HANDOFF.md` Facts; H2 Post |
| F16 | 35-36 | Poll it when the user next writes or asks — not in a loop, and not as a way of waiting. | action | strict step | H2.1, H2 Constraints |
| F17 | 38 | Nothing else may write to that checkout meanwhile. | constraint | strict step (enforcement candidate) | H2 Constraints |
| F18 | 38-39 | Two writers in one tree turn a half-applied change into an unreadable one. | fact | reference | `HANDOFF.md` Facts |
| F19 | 41-45 | `in_flight`: a run is already going, in this session or another. Wait for it or say what is running | condition | strict step | H3.3, H3 Next, H3 table |
| F20 | 46 | `uncollected`: a previous run finished and nobody read its outcome. `claude_status` first, report it, then hand this one over | condition | strict step | H3.1, H3 Next, H3 table |
| F21 | 47 | `locked_out`: Claude Code is rate-limited. The reply carries the reset time; tell the user and continue locally | condition | strict step | H3.2, H3 Next, H3 table |
| F22 | 48 | `refused`: the user said no at the gate, or the gate could not reach a human. Nothing launched, no quota spent. Take the work inline or hand it back — do not ask twice | condition | strict step | H3 Constraints, H3 Next, H3 table |
| F23 | 49 | `off`: the plugin is disabled in `escalate.yaml` | condition | strict step | H3 Next, H3 table |
| F24 | 51-53 | `claude_stop(run)` kills the run and its children, and only when the user asks for it. | constraint | strict step (enforcement candidate) | H4 Pre, H4.1, H4 Constraints |
| F25 | 54-55 | Whatever it had already changed stays in the tree uncommitted: read `git status` and `git diff` there before anything else, and tell the user what state it was left in. | action | strict step | H4.2 to H4.4; `HANDOFF.md` Facts |
| F26 | 57-58 | A run past `background_timeout_s` (two hours by default) is killed by the next `claude_status` instead, and reported with `subtype: timeout`. Nothing else is watching it. | fact | reference | `HANDOFF.md` Facts; H2 Next |
| F27 | 60-62 | Afterwards: as for any other receiver (`SKILL.md` §4). | action | strict step | H2 Next → S4 |
| F28 | 62 | Anything the run left uncommitted you commit by name. | action | strict step | H2 Next (in S4.4) |

## Statements of `RULES.md`

`RULES.md` holds no steps. Each rule stays there and now names the step it binds.

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| R1 | 1-3 | Never run `claude` from the terminal. | constraint | reference (enforcement candidate) | `RULES.md` [S2, H1] |
| R2 | 3-6 | `claude_card` and `claude_task` are the only paths: they strip the ten environment variables that would put the run on metered API billing, scope the shell, record the limit lockout, allow one run at a time and log the decision. A hand-rolled `claude` call does none of that. | fact | reference | `RULES.md` [S2, H1] |
| R3 | 7-8 | A limit looks like a failure until you read it. A `claudius` run that hit the subscription limit stops part-done and says so. | fact | reference | `RULES.md` [S5] |
| R4 | 8-9 | That is the case for handing the brief to `heavy`, not for retrying `claudius` before the reset. | condition | reference | `RULES.md` [S5]; S2.1 |
| R5 | 10 | `claude_status()` says where a run stands, and whether the subscription is locked out. | fact | reference | `RULES.md` [S2, H2]; S2.1 |
| R6 | 11-13 | When the work mixes mechanical changes (renames, index entries, placeholder masking) with meaning-level ones (rewriting a claim, choosing between alternatives), scope the brief to the mechanical half and put the meaning-level findings in Out of scope as *report, not apply*. | condition | reference | `RULES.md` [S1] |
| R7 | 14-15 | The receiver has no owner to ask, so it must not guess intent: the findings come back as a report and you decide, or the user does. | constraint | reference | `RULES.md` [S1] |
| R8 | 16-17 | Never delegate `/ship`, an unscoped "make it work", or the decision that something is done. | constraint | reference | `RULES.md` [S0] |
| R9 | 17 | Delegation does not transfer responsibility, for either receiver. | fact | reference | `RULES.md` [S0] |
| R10 | 18-20 | On a turn started by a delegation result, the approval policy can block `execute_code` and heredoc scripts. Put the acceptance check in a file and run it; do not retry the inline form. | condition | reference | `RULES.md` [S4] |
| R11 | 21-22 | One Claude Code run at a time: a second `claude_card` or `claude_task` while one is in flight is refused (`in_flight`). Wait for it, or send the second brief to `heavy`. | condition | reference | `RULES.md` [S2, H1] |

## Enforcement candidates

No hook exists for these; each constraint stays in its step until one does.

| ID | Constraint | What could enforce it |
|---|---|---|
| I25 | No Own data in a Brief | a filter on the `brief` argument of `claude_card`, `heavy_card` and `claude_task` |
| I49 | Every Card is verified | a session-end check: a closed Card with no `record_outcome` row |
| I67 | At most 3 Cards for one piece of work | a counter in the escalate plugin |
| R1 | `claude` is never run from the terminal | a terminal command filter |
| F17 | Nothing else writes to the checkout while a Run goes | a write lock on the checkout |
| F24 | `claude_stop` only on the user's ask | an approval gate on `claude_stop` |

Already enforced outside the prompt (`plugins/trismegistos/escalate/`): the user's approval
and its one-time token (I30 to I32), the workdir roots (F9), one run at a time (R11), and
the 380 s ceiling of `kanban_await` (I39).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I23, I9, I11 | conflict: every brief needs an acceptance command, but Text work has nothing to run | What is the Acceptance command of Text work? | (a) the rule holds for every Card: no command, no Card; (b) Text work may state a yes/no question in `Acceptance:`; (c) Text work with no command stays inline | (a), the rule as written |
| M2 | I24 | no "otherwise" branch | What if no failing test can be written? | (a) STOP and report; (b) do the work inline | (a) |
| M3 | I15 | R5: "surgical edit" has no test | What is a surgical edit? | (a) keep the term, with the original's example (a typo); (b) add the counter-examples of `profile/SOUL.md` (a large feature, a wide refactor, a long debugging trace); (c) a size threshold | (a); the cap leaves no room for (b) |
| M4 | I16, I28 | implicit step | Where is "the work is yours" decided? | (a) a step before the brief; (b) a precondition of the brief | (a), as S0 |
| M5 | description | R5: the start of the skill is not stated | When does S0 start? | (a) implementation work, or a skill sends work here; (b) any work | (a) **repo**: `profile/config.yaml` ("IMPLEMENTATION GOES THROUGH /delegate") |
| M6 | I25, I27 | R5: "own data" is a list of examples | What is Own data? | (a) the original's examples: a quoted mail, an agenda, a day from the journal; (b) a pointer to `private-data`, which owns the rule in `skills/README.md` | (a); the original names no owner, so no pointer was added |
| M7 | I8 | R5: "locked out" has no test | How is a lockout known? | (a) `claude_status()` reports it; (b) only a failed Card shows it | (a) **repo**: `RULES.md` line 10 |
| M8 | I8 | R4: "failed" | When has `claudius` failed? | (a) a Failure at S4; (b) any error reply | (a) |
| M9 | I11 | a MAY with no criterion | When does Text work go to `heavy`? | (a) the agent MAY choose it; (b) always; (c) only with no checkout | (a), the original's "can" |
| M10 | I6, I9 | no "otherwise" branch | Which Receiver takes work that is not in a repository and is not Text work? | (a) `claudius` is the default, and a call with no valid `workdir` ends at STOP; (b) `heavy` | (a) |
| M11 | I29 to I35 | no "otherwise" branch | What if the user says no, or the tool replies `off` or an error? | (a) STOP, and do not ask again; (b) do the work inline | (a) **repo**: `plugins/trismegistos/escalate/card.py` ("Do not ask again in this turn") |
| M12 | I41 | R9: the wait loop has no maximum | How many `kanban_await` calls? | (a) 24, two hours, the default of `background_timeout_s`; (b) 12; (c) 4 | (a) |
| M13 | I41, I45 | no "otherwise" branch | What happens when the wait ends with no `done: true`? | (a) STOP: the Card stays marked and the robot reads its summary; (b) treat it as a Failure | (a) |
| M14 | I52, I55 | no "otherwise" branch | What does the tree check do for a Card with no `workdir`? | (a) sub-steps 2 and 3 are skipped; (b) STOP | (a) |
| M15 | I53 | R5: "the brief's scope" | What is the scope? | (a) the Brief's `Constraints:` field; (b) its paths only | (a) |
| M16 | I56, I68 | conflict: "finish the remainder inline" against "do not hand-patch a result into passing" | When may you finish inline? | (a) only when there is no Failure; (b) always | (a) |
| M17 | I63 | a judgment with no criteria | How is the move chosen? | (a) the agent chooses one of the three, bound by `RULES.md` [S5]; (b) a fixed order: tighter brief, then `heavy`, then inline | (a) |
| M18 | I67 | R9: "do not loop" has no count | How many Cards for one piece of work? | (a) 3; (b) 2; (c) one for each Receiver | (a) |
| M19 | I66 | no end state | Where does "do the work inline" end? | (a) DONE of this skill: `verify` then binds the inline work; (b) S4 runs on the inline work | (a) |
| M20 | I61 | R6: "where you were" | Which branch? | (a) the branch you were on before the Card; (b) the base branch | (a), as "your branch" |
| M21 | I13 | R6: "big" and "small" | What is big work? | (a) keep the two words: S0 decides; (b) define a threshold | (a) |
| M22 | I17, R3 | R4: "failure" has three meanings | Which is the term? | (a) "Failure" is the S4 result; a Card for a typo is a "mistake"; `done: false` is "not an error"; (b) keep one word | (a) |
| M23 | R6 | R4: "mechanical changes" is near "Mechanical work"; "Out of scope" is no field of the Brief | Which words, and which field? | (a) "changes that need no judgment" and "changes of meaning", in `Constraints:`; (b) a seventh field `Out of scope:` | (a) |
| M24 | F16 | R9: the status loop has no count | What bounds H2? | (a) one call for each user message, until `background_timeout_s`; (b) a fixed count | (a) **repo**: `HANDOFF.md` lines 35-36 and 57-58 |
| M25 | F19 | two answers | What follows `in_flight`? | (a) tell the user and STOP; (b) send the Brief to `heavy` | (a): the user asked for Claude Code |
| M26 | F20 | R9 | How often may `uncollected` return to H1? | (a) once; (b) 3 times | (a) |
| M27 | F22 | two answers | What follows `refused`? | (a) both stay open: inline or hand back; (b) STOP only | (a), the original's two answers |
| M28 | F23 | no action | What follows `off`? | (a) STOP; (b) do the work inline | (a) |
| M29 | F26, F27 | no "otherwise" branch | What follows a timeout? | (a) S4, as for any finished run; (b) read the tree and STOP | (a) |
| M30 | F28, I60 | conflict: "commit by name" against "stash on a failed check" | When is the uncommitted work committed? | (a) in S4.4, when there is no Failure; (b) always | (a) |
| M31 | F25 | no end state | What follows a stop? | (a) DONE, with the state of the tree as the report; (b) STOP | (a) |
| M32 | F27, I57 | R5: receiver value of a Run | Which `receiver` does a Run record? | (a) `'claude'`; (b) a new value | (a) **repo**: `profile/config.yaml` (the `record_outcome` rule) |

## S8. Path walk

| From | Exits |
|---|---|
| S0 | S1, DONE |
| S1 | H1, S2, STOP |
| S2 | S3, STOP |
| S3 | S4, STOP (loop S3.3: 24 calls) |
| S4 | DONE, S5, STOP |
| S5 | S1, S2, DONE, STOP (loop: 3 Cards) |
| H1 | H2, H3, STOP |
| H2 | S4, H4, H2, STOP (loop: one call for each user message, ends at `background_timeout_s`) |
| H3 | H1 (once), DONE, STOP |
| H4 | DONE, STOP |

## Compact pass

- Dropped terms: Receiver, Card, Child (plain words in the opening lines); Mechanical work and Own data (written out in S0); Text work (written out in S2); Acceptance command (plain words).
- S2.1 to S2.3 choose the receiver in S2.1 and S2.2; the tried-by-claudius note is S2.3; both tool calls are S2.4 and S2.5.
- S5 gained a STOP line: after a true Post, no matching move would otherwise fall through to DONE.
- `HANDOFF.md`: Refusal and Workdir roots are written out in H1; the H3 steps, targets and meanings are one table.
- `FACTS.md`: Definitions is now The receivers; the note on the 3-card limit is only in S5.
- The STOP section is carried by the default. The limits of 24 calls and 3 cards stay written.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- a card for work that is already on a feature branch names that branch (`branching` 1.4)
- a design, review or scan card has no acceptance command
- the stash left untracked files and took in other edits
- `locked_out` sent the same case to two places
