# deepen: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition.

`HTML-REPORT.md` holds facts and templates, not steps, so it is not inventoried. It
received the report-only facts of `SKILL.md` (S4 is the only step that uses them). Its
changed lines: the CSS comment (its last word, an R6 word, removed), "Before / After diagram", "Problem",
"Wins", "ADR callout" and the first sentence of "Tone".

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | Surface architectural friction and propose **deepening opportunities**: refactors that turn shallow modules into deep ones. | fact | definition | Definitions "Candidate", "Friction" |
| I2 | 12 | The aim is testability and AI-navigability. | fact | definition | Definitions "Candidate" |
| I3 | 14 | This command is _informed_ by the project's domain model and built on a shared design vocabulary: | noise | delete | none: it introduces I4 to I8, which hold the content |
| I4 | 16 | Load the `design` skill (`skill_view`) for the architecture vocabulary (**module**, **interface**, **depth**, **seam**, **adapter**, **leverage**, **locality**) | action | strict step | S1.1, Definitions "Term" |
| I5 | 16 | and its principles (the deletion test, "the interface is the test surface", "one adapter = hypothetical seam, two = real"). | fact | strict step | S1.1 ("its principles"), S3.4; the three names are cited from `design`, not copied (`skills/README.md`: a rule is cited, never copied) |
| I6 | 16 | Use these terms exactly in every suggestion. | constraint | strict step | S3 Constraints, S4.2 |
| I7 | 17 | The domain language in `CONTEXT.md` gives names to good seams; | fact | strict step | S1.2, S4.2, Definitions "Term" |
| I8 | 17 | ADRs in `docs/decisions/` record decisions this command should not re-litigate. | constraint | strict step | S1.3, S3.7 |
| I9 | 19, 21 | Headings "Process" and "1. Explore". | noise | delete | none: the titles of S2 and S3 replace them |
| I10 | 23 | **Scope before you scan: YAGNI.** | constraint | strict step | S2 runs before S3; Definitions "Scope" |
| I11 | 23 | Deepening a module pays off by making future changes to it easier, so put extra weight on the parts of the codebase that have recently changed. | fact | definition | Definitions "Hot spot", S2.3; the reason clause is deleted (it names no action) |
| I12 | 23 | Decide *where* to look before you look: | action | strict step | S2 |
| I13 | 25 | If the user named a direction (a module, a subsystem, a pain point), take it, and skip the inference below. | condition | strict step | Parameters `direction`, S2.1 |
| I14 | 26 | Otherwise, walk back a good stretch of the commit history (`git log --oneline`) to find the codebase's hot spots, the files and areas that keep coming up, | action | strict step | S2.2, Definitions "Hot spot" |
| I15 | 26 | and let those paths pull your attention first. | judgment | strict step | S2.3 |
| I16 | 26 | If the changes are scattered with no clear hot spot, widen the net. | condition | strict step | S2.4 |
| I17 | 28 | Then walk the codebase yourself | action | strict step | S3.2 |
| I18 | 28 | (a large codebase: one card through `delegate`). | condition | strict step | S3.1, Definitions "Large" |
| I19 | 28 | Explore organically and note where you experience friction: | judgment | strict step | S3.3 |
| I20 | 30 | Where does understanding one concept require bouncing between many small modules? | judgment | definition | Definitions "Friction" |
| I21 | 31 | Where are modules **shallow**, with an interface nearly as complex as the implementation? | judgment | definition | Definitions "Friction" |
| I22 | 32 | Where have pure functions been extracted just for testability, but the real bugs hide in how they're called (no **locality**)? | judgment | definition | Definitions "Friction" |
| I23 | 33 | Where do tightly-coupled modules leak across their seams? | judgment | definition | Definitions "Friction" |
| I24 | 34 | Which parts of the codebase are untested, or hard to test through their current interface? | judgment | definition | Definitions "Friction" |
| I25 | 36 | Apply the **deletion test** to anything you suspect is shallow: would deleting it concentrate complexity, or just move it? | action | strict step | S3.4 |
| I26 | 36 | A "yes, concentrates" is the signal you want. | fact | strict step | S3.5, S3.6 |
| I27 | 38 | Heading "2. Present candidates as an HTML report". | noise | delete | none: the title of S4 replaces it |
| I28 | 40-41 | Write a self-contained HTML file into the scratch root (`scratch`), as `architecture-review-<timestamp>.html` | action | strict step | S4.1, Definitions "Report" |
| I29 | 41-42 | so each run gets a fresh one and nothing lands in the repo. | constraint | strict step (enforcement candidate) | Definitions "Report" (`<timestamp>`), S4 Constraints, S4 Post |
| I30 | 42-43 | Open it for the user (`xdg-open <path>` on Linux, `open <path>` on macOS, `start <path>` on Windows) | action | strict step | S4.3 |
| I31 | 43 | and tell them the absolute path. | action | strict step | S4.5, DONE |
| I32 | 45 | The report uses **Tailwind via CDN** for layout and styling, and **Mermaid via CDN** for diagrams where a graph/flow/sequence reliably communicates the structure. | fact | reference | `HTML-REPORT.md` first paragraph, "Scaffold" |
| I33 | 45 | Mix Mermaid with hand-crafted CSS/SVG visuals: use Mermaid when relationships are graph-shaped (call graphs, dependencies, sequences), and hand-built divs/SVG when you want something more editorial (mass diagrams, cross-sections, collapse animations). | judgment | reference | `HTML-REPORT.md` first paragraph, "Diagram patterns" |
| I34 | 45 | Each candidate gets a **before/after visualisation**. | fact | reference | `HTML-REPORT.md` "Candidate card": "Before / After diagram" |
| I35 | 45 | Be visual. | noise | delete | none: R6; I34 and `HTML-REPORT.md` ("The diagrams carry the weight") state what is checked |
| I36 | 47 | For each candidate, render a card with: | action | strict step | S4.1 |
| I37 | 49 | **Files**: which files/modules are involved | fact | reference | `HTML-REPORT.md` "Candidate card": "Files"; S3 Post |
| I38 | 50 | **Problem**: why the current architecture is causing friction | fact | reference | `HTML-REPORT.md` "Candidate card": "Problem" (line extended) |
| I39 | 51 | **Solution**: plain English description of what would change | fact | reference | `HTML-REPORT.md` "Candidate card": "Solution"; "Tone" |
| I40 | 52 | **Benefits**: explained in terms of locality and leverage, and how tests would improve | fact | reference | `HTML-REPORT.md` "Candidate card": "Wins" (line extended) |
| I41 | 53 | **Before / After diagram**: side-by-side, custom-drawn, illustrating the shallowness and the deepening | fact | reference | `HTML-REPORT.md` "Candidate card": "Before / After diagram" (line extended) |
| I42 | 54 | **Recommendation strength**: one of `Strong`, `Worth exploring`, `Speculative`, rendered as a badge | fact | reference | `HTML-REPORT.md` "Candidate card": "Badge row" |
| I43 | 56 | End the report with a **Top recommendation** section: which candidate you'd tackle first and why. | action | strict step | S4.1; `HTML-REPORT.md` "Top recommendation section" |
| I44 | 58 | Name the domain in `CONTEXT.md` vocabulary and the architecture in `design` vocabulary: | constraint | strict step | S4.2 |
| I45 | 58 | "the Order intake module", not "the FooBarHandler" or "the Order service". | fact | reference | `HTML-REPORT.md` "Tone" (sentence extended) |
| I46 | 60 | **ADR conflicts**: if a candidate contradicts an existing ADR, only surface it when the friction is real enough to warrant revisiting the ADR. | condition | strict step | S3.7 |
| I47 | 60 | Mark it clearly in the card (e.g. a warning callout: _"contradicts ADR-0007, but worth reopening because…"_). | action | reference | `HTML-REPORT.md` "Candidate card": "ADR callout" (line extended) |
| I48 | 60 | Don't list every theoretical refactor an ADR forbids. | constraint | strict step | S3.7; `HTML-REPORT.md` "ADR callout" |
| I49 | 62 | See [HTML-REPORT.md](../HTML-REPORT.md) for the full HTML scaffold, diagram patterns, and styling guidance. | fact | strict step | S4.1 (the link) |
| I50 | 64 | Do NOT propose interfaces yet. | constraint | strict step (enforcement candidate) | S3 Constraints, S4 Constraints |
| I51 | 64 | After the file is written, ask the user: "Which of these would you like to explore?" | action | strict step | S5.1 |
| I52 | 66 | Heading "3. Grilling loop". | noise | delete | none: the title of S6 replaces it; the loop is M19 |
| I53 | 68 | Once the user picks a candidate, load the `grill` skill (`skill_view`) to walk the decision tree with them: | action | strict step | S5 Next, S6.1, S6.3 |
| I54 | 68 | constraints, dependencies, the shape of the deepened module, what sits behind the seam, what tests survive. | fact | strict step | S6.3 |
| I55 | 70 | Side effects happen inline as decisions crystallize; | constraint | strict step | S6 Constraints |
| I56 | 70 | load the `domain` skill (`skill_view`) to keep the domain model current as you go: | action | strict step | S6.2 |
| I57 | 72 | **Naming a deepened module after a concept not in `CONTEXT.md`?** Add the term to `CONTEXT.md`. | condition | strict step | S6.4 |
| I58 | 72 | Create the file lazily if it doesn't exist. | condition | strict step | S6.5 |
| I59 | 73 | **Sharpening a fuzzy term during the conversation?** Update `CONTEXT.md` right there. | condition | strict step | S6.6 |
| I60 | 74 | **User rejects the candidate with a load-bearing reason?** Offer an ADR, framed as: _"Want me to record this as an ADR so future architecture reviews don't re-suggest it?"_ | condition | strict step | S6.7, Definitions "ADR offer" |
| I61 | 74 | Only offer when the reason would actually be needed by a future explorer to avoid re-suggesting the same thing; skip ephemeral reasons ("not worth it right now") and self-evident ones. | constraint | definition | Definitions "Load-bearing reason" |
| I62 | 75 | **Want to explore alternative interfaces for the deepened module?** Load the `design` skill (`skill_view`) and use its design-it-twice parallel sub-agent pattern. | condition | strict step | S6.9 |
| I63 | 1-10 | Front matter and title. | fact | unchanged | front matter, title |
| I64 | implicit | Read `CONTEXT.md` and the ADRs before a candidate is named (I7, I8, I44 and I46 need their content). | action | strict step | S1.2, S1.3 |
| I65 | implicit | Confirm that the report file exists and that it is not in the repository. | action | strict step | S4 Post |
| I66 | implicit | Wait for the user's pick before the grill starts. | action | strict step | S5.2 |
| I67 | implicit | Write the ADR when the user accepts the offer. | action | strict step | S6.8 |
| I68 | implicit | End the run and say what it produced. | action | strict step | DONE |

No statement got the mechanism "script": the one deterministic action (I14) is a single
command line with no logic between its commands, so it stays inline in S2.2.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I29 (the Report is never written inside the repository), I50 (no interface before the user
picks), M20 (S6 runs once for one Candidate).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I14 | R6: "a good stretch" | How many commits are read? | (a) 200; (b) 100; (c) 500 | (a) |
| M2 | I14 | `git log --oneline` prints no file names, but the statement asks for "the files and areas that keep coming up" | Which command finds them? | (a) one command line that counts the files of those commits (`git log --format= --name-only -200`, sorted and counted); (b) keep `git log --oneline` and read the areas from the subjects | (a) |
| M3 | I14, I16 | R5: "hot spots", "keep coming up" and "no clear hot spot" have no threshold | When is a file a hot spot? | (a) 5 or more of the 200 commits changed it; (b) 3 or more; (c) the 10 most-changed files | (a) |
| M4 | I15 | "pull your attention first" does not say if the rest is read too | What is the Scope when hot spots exist? | (a) the hot spots with their directories, nothing else (I10: YAGNI); (b) the hot spots first, then the whole codebase | (a) |
| M5 | I16 | R6: "widen the net" | What is the wider net? | (a) the whole codebase; (b) a longer stretch of history | (a) |
| M6 | I18 | R5: "a large codebase" has no threshold | When does the scan go to `delegate`? | (a) the Scope has more than 50 files; (b) more than 200; (c) more than 20 | (a) |
| M7 | I19 | R6: "organically" | How is the reading bounded? | (a) delete the word: the Scope and the Friction definition bound it; (b) define a reading order | (a) |
| M8 | I26 | no "otherwise" branch | What if deleting the module would only move the complexity? | (a) it is not recorded as shallow; (b) keep it as a `Speculative` candidate | (a) **repo**: `skills/design/SKILL.md`, "The deletion test" |
| M9 | I19, I36 | no "otherwise" branch | What if the scan finds no candidate? | (a) DONE: say so, write no Report; (b) write a Report with no card; (c) STOP | (a) |
| M10 | I28 | R5: `<timestamp>` has no format | Which format? | (a) `date +%Y%m%d-%H%M%S`; (b) the date only; (c) epoch seconds | (a): I29 needs a fresh name for each run |
| M11 | I30 | no "otherwise" branch | What if the open command fails (no display, sandbox)? | (a) continue: the path is told anyway (I31); (b) STOP | (a) |
| M12 | I33 | conflict: "collapse animations" against `HTML-REPORT.md` "The report is otherwise static" | Is a collapse animated? | (a) no: the static before/after "Call-graph collapse"; (b) yes, with CSS only | (a) **repo**: `HTML-REPORT.md`, "Style guidance" and "Call-graph collapse" |
| M13 | I40 | R4: "Benefits" here and "Wins" in `HTML-REPORT.md` name one card field | Which name? | (a) "Wins"; (b) "Benefits" | (a): `HTML-REPORT.md` holds the card format; its "Wins" line now carries I40 |
| M14 | I18, I36 | R4: "card" is a kanban card of `delegate` and a card of the report | Which terms? | (a) "`delegate` card" and "Candidate card"; (b) rename the report card to "article" | (a) **repo**: `HTML-REPORT.md`, heading "Candidate card" |
| M15 | I1, I6, I36 | R4: "deepening opportunity", "candidate" and "suggestion" name one thing | Which term? | (a) "Candidate"; (b) "Opportunity" | (a) **repo**: `HTML-REPORT.md` uses "candidate" |
| M16 | I46 | R6: "real enough to warrant revisiting" | What shows that the friction is real enough? | (a) a one-sentence reason that comes from a recorded Friction, shown in the ADR callout; (b) only a `Strong` candidate; (c) ask the user | (a): the callout example of I47 has such a reason |
| M17 | I50 | R6: "yet" has no end | Until when is an interface not proposed? | (a) until S6, the grill of a picked Candidate; (b) until the user asks for one | (a) |
| M18 | I51 | no "otherwise" branch | What if the user picks none? | (a) DONE; (b) ask again; (c) STOP | (a) |
| M19 | I53 | "a candidate": the user can name several | What if the user picks several? | (a) grill each in turn, once each; (b) grill the first only; (c) ask which one | (a) |
| M20 | I52 | R9: "Grilling loop" has no maximum | What bounds the loop? | (a) the rounds belong to `grill`, which ends at an empty frontier; S6 runs once for each picked Candidate; (b) a fixed number of rounds | (a) **repo**: `skills/grill/SKILL.md`, last paragraph |
| M21 | I60 | no "otherwise" branch | What follows a rejection? | (a) the Candidate is finished: the next picked Candidate, or DONE; (b) ask for another pick | (a) |
| M22 | I60, I61 | conflict with `domain` "Offer ADRs sparingly" (three tests) | Which test decides the offer? | (a) the Load-bearing reason decides the offer, `domain` gives the ADR format; (b) both tests must hold; (c) the `domain` tests alone | (a): changes behaviour least |
| M23 | I61 | R6: "self-evident" | How is it checked? | (a) a yes/no question: would a later run see the reason in the code without being told?; (b) delete the exclusion | (a) |
| M24 | I62 | conflict: "parallel sub-agent pattern" against `DESIGN-IT-TWICE.md` "There is no sub-agent to spawn" | How is the pattern named and run? | (a) "the design-it-twice pattern of `design`"; `design` decides how the passes run; (b) keep "parallel sub-agent" | (a) **repo**: `skills/design/DESIGN-IT-TWICE.md`, first paragraph |
| M25 | I58 | R6: "lazily" | When is `CONTEXT.md` created? | (a) at the moment the first Term is added; (b) in S1 | (a) **repo**: `skills/domain/SKILL.md`, "Create files lazily" |
| M26 | I13 | R5: a pain point is not a path | What is the Scope for a pain point? | (a) `direction` itself; S3 finds the code; (b) ask the user for paths | (a) |
| M27 | I7, I4 | R4: "domain language", "domain model", "vocabulary" and "terms" | Which term? | (a) "Term" for one word of either source; (b) two terms, one per source | (a) |

## Compact pass

- Deleted terms, written out where used: "Hot spot" (S2.3), "Large" (S3.2), "Friction" (the list in S3.3), "Report" (S4.1), "Load-bearing reason" and "ADR offer" (S6.3), "Scope" and "Term" (plain words).
- S6.4 to S6.9 are the list in S6.3, each item done when its condition becomes true.
- S6 runs once for each picked Candidate: the limit is in its Next line, not in a default.
- Sub-step numbers above are those of the long version.
