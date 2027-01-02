# triage: inventory

Sources at `pre-migration`: `SKILL.md` (IDs I), `OUT-OF-SCOPE.md` (IDs O, inventoried because
it holds steps of the process), implicit actions (IDs X). `AGENT-BRIEF.md` holds principles,
a template and an example and no steps: it is not inventoried and not changed.
Types: action, condition, constraint, fact, judgment, noise. Mechanisms (S5): delete, script,
enforce, strict step, loose step, reference, definition.

## S3 and S5. Statements of `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | Move issues in the `docs/issues/` directory through a small state machine of triage roles. | fact | definition | Definitions "Issue", "Triage state" |
| I3 | 14 | An issue is a markdown file under `docs/issues/` (layout, fields, `## Comments`: the `issues` skill, via `skill_view`). | fact | definition | Definitions "Issue"; S1.1 |
| I4 | 14 | Triage notes go under `## Comments`, newest last. | constraint | strict step | S7.5; OS2.4 |
| I5 | 16-19 | Reference docs: AGENT-BRIEF.md: how to write durable agent briefs. OUT-OF-SCOPE.md: how the `docs/issues/out-of-scope/` knowledge base works. | fact | reference | links in Definitions "Underspecified", S3 Next, S7 Next; `OUTCOMES.md` |
| I6 | 23-24 | Triage sets `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human` and `wontfix`. | fact | definition | Definitions "Triage state" |
| I7 | 24-25 | It never sets `in-progress` or `done`, which belong to whoever does the work. | constraint | strict step (enforcement candidate) | S7 Constraints; S1 Next row 2 |
| I8 | 27 | Every triaged issue should carry exactly one category role and one state role. | constraint | strict step | S7.3, S7.4, S7 Post |
| I9 | 27 | If an issue has more than one `Status:` line, flag it and ask the maintainer before doing anything else. | condition | strict step (enforcement candidate) | S1.2, S1 Next row 1, STOP |
| I10 | 29 | An issue with no `Status:` line normally goes to `needs-triage` first. | condition | definition | Definitions "Unusual transition" |
| I11 | 29 | From there it moves to `needs-info`, `ready-for-agent`, `ready-for-human`, or `wontfix`. | fact | definition | Definitions "Unusual transition", "Triage state" |
| I12 | 29 | `needs-info` returns to `needs-triage` once the reporter replies. | condition | definition | Definitions "Unusual transition", "New comment"; S2.3 |
| I13 | 29 | The maintainer can override at any time. | fact | definition | Definitions "Outcome" ("last approved or named"); S8 |
| I14 | 29 | Flag transitions that look unusual and ask before proceeding. | condition | strict step | S4.4, S4.5, S8.3, S8.4 |
| I15 | 31 | The maintainer invokes `/triage` and says in natural language what they want. | fact | parameter | Parameters `request`; S1 |
| I16 | 35 | Scan every markdown file under `docs/issues/` (for example `grep -rL '^Status:' docs/issues` and `grep -rl '^Status: needs-' docs/issues`). | action | strict step (two single commands, inline) | S2.1, S2.2 |
| I17 | 35 | Present three buckets. | action | strict step | S2.3, S2.5 |
| I18 | 35 | Oldest first (by git history, or file modification time). | action | strict step | S2.4 |
| I19 | 37 | **No status**: never triaged. | fact | strict step for the bucket name. The gloss after the colon is noise with no destination: it names no action | S2.3 |
| I20 | 38 | **`needs-triage`**: evaluation in progress. | fact | strict step for the bucket name. The gloss after the colon is noise with no destination: it names no action | S2.3 |
| I21 | 39 | **`needs-info` with new comments since the last triage notes**: needs re-evaluation. | fact | strict step, definition. The gloss after the colon is noise with no destination: it names no action | S2.3; Definitions "New comment" |
| I22 | 41 | Show counts and a one-line summary per item. | action | strict step | S2.5 |
| I23 | 41 | Let the maintainer pick. | action | strict step | S2.6, S2 Next |
| I24 | 45 | Read the full issue file (body, roles, `## Comments`, and its git history). | action | strict step | S3.1, S3.2 |
| I25 | 45 | Parse any prior triage notes so you don't re-ask resolved questions. | action | strict step | S3.3; S6 Constraints |
| I26 | 45 | Explore the codebase using the project's domain glossary, respecting ADRs in the area. | action | strict step | S3.4 |
| I27 | 45 | Run two checks against the codebase: (a) **redundancy**: search for an existing implementation of the requested behavior by domain concept (not just the request's wording). | action | strict step | S3.5 |
| I28 | 45 | And report where you looked. | action | strict step | S3.6, S4.2 |
| I29 | 45 | If found, it's an already-implemented `wontfix` (step 5). | condition | strict step, reference | S3.6, S4.2; `OUTCOMES.md` row "already implemented" |
| I30 | 45 | (b) **prior rejection**: read `docs/issues/out-of-scope/*.md` and surface any that resembles this request. | action | strict step | S3.7, S3 Next; OS1 |
| I31 | 47 | Tell the maintainer your category and state recommendation with reasoning. | action | strict step | S4.1 |
| I32 | 47 | Plus a brief codebase summary relevant to the request (including whether it's already implemented). | action | strict step | S4.2 |
| I33 | 47 | Wait for direction. | action | strict step | S4.5, S4 Post; Definitions "Outcome" |
| I34 | 49 | Before any grilling, check that the claim holds up. | constraint | strict step (order of the steps) | S5 comes before S6; S6 Pre |
| I35 | 49 | For a bug, reproduce it from the reporter's steps. | condition | strict step | S5.1 |
| I36 | 49 | Report what happened: confirmed (with code path), failed, or insufficient detail (a strong `needs-info` signal). | action | strict step | S5.3, S5 Post |
| I37 | 49 | A confirmed verification makes a much stronger agent brief. | noise | delete. It gives the reason for I34 to I36 and names no action | none |
| I38 | 51 | If the request needs fleshing out, load two skills with `skill_view` (`grill` and `domain`). | condition | strict step, definition | S6.1, S6.2; Definitions "Underspecified" |
| I39 | 51 | And grill it into shape a round of questions at a time. | action | strict step (the rounds are `grill`'s) | S6.3 |
| I40 | 51 | Sharpening domain terms and updating `CONTEXT.md`/ADRs inline as decisions land. | action | strict step (the format is `domain`'s) | S6.4 |
| I41 | 53 | **Apply the outcome** by editing the `Status:` and `Type:` lines. | action | strict step | S7.3, S7.4; OS2.5, OS2.6 |
| I42 | 54 | `ready-for-agent`: append an agent brief under `## Comments` (AGENT-BRIEF.md). | condition | reference | `OUTCOMES.md` row "ready for agent"; S7.5 |
| I43 | 55 | `ready-for-human`: same structure as an agent brief, but note why it can't be delegated (judgment calls, external access, design decisions, manual testing). | condition | reference | `OUTCOMES.md` row "ready for human" |
| I44 | 56 | `needs-info`: append triage notes (template below). | condition | reference | `OUTCOMES.md` row "needs info" |
| I45 | 57 | For `wontfix`, the comment depends on *why*. | condition | reference, strict step | `OUTCOMES.md` three `wontfix` rows and the paragraph below the table; S8.2 |
| I46 | 58 | **Already implemented**: the change already exists in the codebase. Point to where it lives. | condition | reference | `OUTCOMES.md` row "already implemented" |
| I47 | 58 | Do **not** write to `docs/issues/out-of-scope/` (that KB is for *rejected* requests, not built ones). | constraint | reference (enforcement candidate) | `OUTCOMES.md` row "already implemented"; OS2 Constraints |
| I48 | 59 | **Rejected (bug)**: append a short explanation. | condition | reference | `OUTCOMES.md` row "rejected bug" |
| I49 | 60 | **Rejected (enhancement)**: write to `docs/issues/out-of-scope/` and link to it from a comment (OUT-OF-SCOPE.md). | condition | strict step | S7.2, S7 Next; OS2 |
| I50 | 61 | `needs-triage`: set the role. | condition | strict step, reference | S7.3; `OUTCOMES.md` row "needs triage" |
| I51 | 61 | Optional comment if there's partial progress. | condition | reference | `OUTCOMES.md` row "needs triage" (MAY) |
| I52 | 65 | If the maintainer says "move login-timeout to ready-for-agent", trust them and set the role directly. | condition | strict step | S1 Next row 3; S8; S7 |
| I53 | 65 | Confirm what you're about to do (role changes, comment), then act. | constraint | strict step (enforcement candidate) | S8.3, S8.4, S8 Post |
| I54 | 65 | Skip grilling. | constraint | strict step | S8 Constraints; S8 Next goes to S7 |
| I55 | 65 | If moving to `ready-for-agent` without a grilling session, ask whether they want to write an agent brief. | condition | strict step, reference | S8.1; `OUTCOMES.md` row "ready for agent" |
| I56 | 67-81 | Needs-info template. | fact | reference | `OUTCOMES.md` "Needs-info template" |
| I57 | 83 | Capture everything resolved during grilling under "established so far". | action | reference | `OUTCOMES.md`, below the template |
| I58 | 83 | Questions must be specific and actionable. | constraint | reference | `OUTCOMES.md`, below the template |
| I59 | 87 | If prior triage notes exist in the issue file, read them. | condition | strict step | S3.1, S3.3 |
| I60 | 87 | Check whether the reporter has answered any outstanding questions. | action | strict step | S3.3 |
| I61 | 87 | And present an updated picture before continuing. | action | strict step | S4.3 |
| I62 | 87 | Don't re-ask resolved questions. | constraint | strict step | S6 Constraints |
| I63 | 16, 21, 33, 43, 63, 67, 85 | Section headings. | noise | delete. The skeleton has its own headings, and a search of the repository finds no file that cites an old one | none |

## S3 and S5. Statements of `OUT-OF-SCOPE.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| O1 | 1-6 | The `docs/issues/out-of-scope/` directory in a repo stores persistent records of rejected feature requests. It serves two purposes: institutional memory, deduplication. | fact | reference | `OUT-OF-SCOPE.md`, unchanged |
| O2 | 8-17 | Directory structure. One file per **concept**, not per issue. Multiple issues requesting the same thing are grouped under one file. | fact | reference | `OUT-OF-SCOPE.md`, unchanged |
| O3 | 19-53 | File format: write it like a short design document, readable by someone meeting it for the first time; the example. | fact | reference | `OUT-OF-SCOPE.md`, unchanged; OS2.3 |
| O4 | 55-57 | A short kebab-case name for the concept, recognisable without opening the file. | fact | reference | `OUT-OF-SCOPE.md`, unchanged |
| O5 | 59-61 | The reason is substantive and durable: project scope, a technical constraint, or a strategic decision. Temporary circumstances ("too busy right now") are deferrals, not rejections. | fact | reference | `OUT-OF-SCOPE.md`, unchanged |
| O6 | 65 | During triage (step 1), read all files in `docs/issues/out-of-scope/` and match the new issue by concept, not keyword ("night theme" matches `dark-mode.md`). | action | strict step | S3.7; OS1 Pre |
| O7 | 65 | On a match, surface it to the maintainer with the reason it was rejected and ask whether they still agree. | action | strict step | OS1.1, OS1.2 |
| O8 | 69 | **Confirm**: the new issue gets added to the existing file's "Prior requests" list, then set to `Status: wontfix`. | condition | strict step | OS1 Next; OS2.2, OS2.5 |
| O9 | 70 | **Reconsider**: the out-of-scope file gets deleted or updated, and the issue proceeds through normal triage. | condition | strict step | OS1 Next; OS3 |
| O10 | 71 | **Disagree**: the issues are related but distinct, proceed with normal triage. | condition | strict step | OS1 Next (to S4) |
| O11 | 75 | Only when an **enhancement** (not a bug) is *rejected* as `wontfix`. | constraint | strict step | OS2 Pre, OS2 Constraints |
| O12 | 77 | Not for a `wontfix` that is **already implemented**: that is a built feature, and recording it would poison the dedup checks. The `wontfix` comment points to where it lives. | constraint | strict step (enforcement candidate) | OS2 Constraints; `OUTCOMES.md` row "already implemented" |
| O13 | 81 | Maintainer decides a feature request is out of scope. | condition | strict step | OS2 Pre |
| O14 | 82 | Check if a matching `docs/issues/out-of-scope/` file already exists. | action | strict step | OS2.1 |
| O15 | 83 | If yes: append the new issue to the "Prior requests" list. | condition | strict step | OS2.2 |
| O16 | 84 | If no: create a new file with the concept name, decision, reason, and first prior request. | condition | strict step | OS2.3 |
| O17 | 85 | Append a comment to the issue file explaining the decision and mentioning the `docs/issues/out-of-scope/` file. | action | strict step | OS2.4 |
| O18 | 86 | Set the issue to `Status: wontfix`. | action | strict step | OS2.5 |
| O19 | 90-92 | If the maintainer changes their mind about a previously rejected concept: delete the `docs/issues/out-of-scope/` file. | condition | strict step (destructive: OS3.1 asks first) | OS3.1, OS3.2 |
| O20 | 93 | The skill does not need to reopen old `wontfix` issues; they're historical records. | constraint | strict step | OS3 Constraints |
| O21 | 94 | The new issue that triggered the reconsideration proceeds through normal triage. | action | strict step | OS3 Next (to S4) |
| O22 | 63, 67, 73, 79, 88 | Section headings and the lead-in lines of the two lists. | noise | delete. The step titles OS1 to OS3 stand in their place, and no file cites the old headings | none |

## Implicit actions

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| X1 | implicit | Decide which of the uses the maintainer asked for: the list, a full triage, a quick override. | action | strict step | S1 |
| X2 | implicit | Count the `Status:` lines of the issue before any other work on it (I9 needs the count). | action | strict step (one command, inline) | S1.2 |
| X3 | implicit | Check after the edit that the file has one `Status:` line with the decided state. | action | strict step | S7 Post; OS2 Post |
| X4 | implicit | Learn why an issue is `wontfix` before choosing its comment (I45 needs the reason). | action | strict step | S8.2; `OUTCOMES.md` |

Scripts (S6): none. Every deterministic action is one existing command (`grep`, `git log`).

Enforcement candidates (no hook exists; each constraint stays in its step until one does):
I7 (never write `in-progress` or `done`), I9 (no edit of a file with two `Status:` lines),
I47 and O12 (no out-of-scope file for a built feature), I53 (the maintainer's yes before the
edit of a quick override).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I2, I8, I41, I50 | R4: "role", "category role", "state role", "state" and "category" name two fields | Which terms does the skill use? | (a) `Status:` and `Type:`; (b) keep "role" | (a) **repo**: `skills/issues/SKILL.md`, "Fields" |
| M2 | I8 | R10: "should" with no exception | When may a triaged issue lack one of the two? | (a) never for `Status:` (S7 Post checks it); `Type:` is set when the Outcome names a type, so a quick override can leave an issue without one; (b) never for either: the override path asks for a type; (c) only epic tickets, which carry `Kind:` (`issues`) | (a) |
| M3 | I9 | no "otherwise": nothing says what follows the question | What does the run do after it flags two `Status:` lines? | (a) STOP: change no file, wait; (b) let the maintainer pick the line, correct the file, continue | (a) |
| M4 | I10 | R6: "normally" | When does an issue with no `Status:` line get `needs-triage`? | (a) only when the maintainer approves `needs-triage`; a move from no status to another triage state in one run is not flagged; (b) triage writes `needs-triage` at the start of every run on such an issue; (c) a direct move is flagged as unusual | (a) |
| M5 | I12 | the sentence names no actor | Does triage write `needs-triage` by itself when the reporter replied? | (a) no: the reply puts the issue in the third bucket of S2 and makes a move out of `needs-info` usual; (b) yes, in S3 | (a) |
| M6 | I14 | R5, R6: "look unusual" | Which transitions are unusual? | (a) a change whose starting `Status:` is not none, `needs-triage`, or `needs-info` with a New comment; (b) every change that I10 to I12 do not list, which also flags none to `ready-for-agent`; (c) the agent's judgment | (a) |
| M7 | I15 | no "otherwise" | What if the request names no issue? | (a) show what needs attention, which changes no file; (b) STOP and ask | (a) |
| M8 | I16 | "for example"; the `grep` also prints files that are not issues | Which files count as issues with no status? | (a) every file the command prints, outside `out-of-scope/`; (b) every file the command prints; (c) also leave out `report.md` and `epic.md` | (a) **repo**: `OUT-OF-SCOPE.md` (those files record rejections). Open for `owner`: a feature's `report.md` has no `Status:` line either and still shows as "no status" |
| M9 | I18 | two orders, no rule for which | Which date sorts a bucket? | (a) first-commit date, and modification time for a file that is not committed; (b) last-commit date | (a) |
| M10 | I21 | R5: "new comments since the last triage notes" | What is a new comment? | (a) a comment below the last `### Triage Notes` comment; (b) a comment with a later git date | (a) **repo**: `skills/issues/SKILL.md` (comments are newest last) |
| M11 | I23 | no "otherwise" | What if the maintainer picks nothing? | (a) DONE with the bucket counts; (b) STOP | (a) |
| M12 | I23 | R9: S2 to S1 to S2 has no maximum | How many times may the list run? | (a) 2; (b) 1 | (a) |
| M13 | I26 | no "otherwise" | What if the project has no glossary or no ADR? | (a) explore without them; (b) STOP | (a) |
| M14 | I29 | "(step 5)" reads as a pointer or as a jump | Does a found implementation skip the verification and the grilling? | (a) no: it becomes the recommendation in S4, S5 runs, and S6 does nothing because the Outcome is `wontfix`; (b) yes: after the approval the run goes to S7 | (a) |
| M15 | I32 | R6: "brief" | How long is the summary? | (a) no limit: "summarise"; (b) at most five sentences | (a) |
| M16 | I33 | R5: "direction" has no form; no "otherwise" | What counts as direction? | (a) the maintainer approves the recommendation or names another triage state; any other reply is STOP; (b) any reply lets the run continue | (a), as the definition "Outcome" |
| M17 | I35 | no "otherwise": only the bug case is stated | How is the claim of an enhancement checked? | (a) compare the current behaviour the issue states with the code; (b) skip S5 for an enhancement | (a) |
| M18 | I33, I36 | conflict: the direction comes before the verification result | What does a "failed" or "insufficient detail" result change? | (a) it is reported; the Outcome stays the one the maintainer last approved or named, so the maintainer changes it by naming another; (b) the run stops for a new approval | (a) |
| M19 | I38 | R6: "if needed", "needs fleshing out" | When does the run grill? | (a) when the Outcome is `ready-for-agent` or `ready-for-human` and a section of the agent brief template has no content yet; (b) when the maintainer asks for it; (c) always | (a) |
| M20 | I39 | R9: the rounds have no maximum here | What bounds the grilling? | (a) the limit in `grill`; (b) a limit in this skill | (a) **repo**: `skills/grill/SKILL.md` (`max_rounds`); `skills/README.md` (a rule is cited, never copied) |
| M21 | I38 | no "otherwise" | What if the grilling ends and a brief section is still empty? | (a) STOP; (b) write the brief with the gap | (a) |
| M22 | I45 | no "otherwise": a quick override to `wontfix` gives no reason | How is the comment chosen? | (a) ask for the reason before the confirmation; (b) treat it as rejected | (a) |
| M23 | I48 | R6: "short" | How long is the explanation? | (a) at most three sentences; (b) no limit | (a) |
| M24 | I41, O17, O18 | conflict: `SKILL.md` edits `Status:` and then comments; `OUT-OF-SCOPE.md` writes the file and the comment first | Which order does a rejected enhancement use? | (a) the order in `OUT-OF-SCOPE.md`: S7 hands over to OS2 before any edit; (b) `Status:` first | (a) **repo**: `OUT-OF-SCOPE.md` lines 79-86 at `pre-migration` |
| M25 | I51 | R5: "partial progress" | What is partial progress? | (a) anything this run established; (b) only answers from the grilling | (a) |
| M26 | I52 | R5: nothing says what makes a request a quick override | Which requests take the short path? | (a) one that names an issue and a triage state; (b) one with the word "move" | (a) |
| M27 | I7, I52 | no "otherwise": the request names `done` or `in-progress` | What happens? | (a) STOP in S1; (b) run a full triage of the issue | (a) **repo**: I7 |
| M28 | I55 | no "otherwise"; R5: "a grilling session" | What if the maintainer wants no brief, and what is a grilling session? | (a) "no" sets `Status:` with no comment; a grilling session is `grill` run in this session; (b) a brief is always written | (a) |
| M29 | I53 | no "otherwise" | What if the maintainer does not say yes? | (a) STOP, no change; (b) ask again | (a) |
| M30 | I58 | R6: "specific and actionable" | What makes a question pass? | (a) it asks for one fact that the reporter can supply; (b) keep the words | (a) |
| M31 | I61 | R5: "an updated picture" | What is shown, and when? | (a) which open questions the reporter answered, with the recommendation in S4; (b) a separate message before S3 | (a) |
| M32 | O9, O19 | conflict: O9 allows two actions on the file, O19 names one | What happens to the file on Reconsider? | (a) ask the maintainer which of the two, and act only on that answer; (b) always the action that O19 names | (a); it is also the confirmation before a destructive action |
| M33 | O8, O17 | Confirm lists no comment, the flow does | Does Confirm append a comment to the issue? | (a) yes: OS2 serves both entries; (b) no | (a) **repo**: `OUT-OF-SCOPE.md` line 85 at `pre-migration` |
| M34 | O20 | "does not need to" is not a rule | May the run reopen the old `wontfix` issues? | (a) no: it leaves them; (b) it may | (a) |
| M35 | O6 | "step 1" cites the old numbering | Which step is it now? | (a) S3.7 | (a) **repo**: new `SKILL.md` |
| M36 | I3, I27, I30, I38 | R4: "request" names the maintainer's words and also what the issue asks for | Which term for which? | (a) `request` for the maintainer's words, "the Issue" for the other; (b) rename the parameter | (a) |

## S8. Check

- R1 to R10 and the acceptance checklist: checked by hand on `SKILL.md`, `OUT-OF-SCOPE.md`
  and `OUTCOMES.md`.
- Paths walked: S1 → STOP (two `Status:` lines; a state triage does not set).
  S1 → S2 → DONE. S1 → S2 → S1 → S3 or S8 (S2 runs at most 2 times).
  S1 → S3 → S4 → S5 → S6 → S7 → DONE. S3 → OS1 → OS2 → DONE. S3 → OS1 → OS3 → S4.
  S3 → OS1 → S4. S7 → OS2 → DONE. S1 → S8 → S7 → DONE or OS2. Every other exit is STOP.
- Sub-step 3 of S8 (a fresh session lists its guesses) is not run here.

## Compact pass

- `OUTCOMES.md` is folded back into S7: the rows, the `wontfix` rule and the Triage Notes template. The file is deleted.
- Dropped terms: Issue (opening lines), Underspecified (S6.1).
- S3.1 and S3.2 are one sub-step, so S3.3 to S3.7 are now S3.2 to S3.6. S7.3 and S7.4 are now S7.3; the comment is S7.4.
- S2 Post is now the pick of the maintainer: an unclear answer is STOP and does not fall through to S3.
- S7 to DONE, S8 to S7, OS2 to DONE and OS3 to S4 need a true Post again.
- The maximum of 2 runs of S2 stays written.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- a claim that failed S5 still became `ready-for-agent`
- Confirm on a `bug` went to OS2, which forbids a `bug`
- a quick `wontfix` without a `Type:` matched no row
