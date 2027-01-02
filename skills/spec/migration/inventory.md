# spec: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. "T" in a destination is `TEMPLATE.md`, the reference file that S4 names.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | This skill takes the current conversation context and codebase understanding and produces a spec. | fact | definition | Definitions "Conversation", "Spec"; DONE |
| I3 | 12 | Do NOT interview the user; just synthesize what you already know. | constraint | strict step (enforcement candidate) | Definitions "Interview"; S1 Constraints; S4 Constraints 1; STOP 2 |
| I4 | 14 | Issues live as markdown files in `docs/issues/` at the repo root | fact | definition | Definitions "Spec" |
| I5 | 14 | (create it if missing). | action | strict step | S3.1 |
| I6 | 14 | The spec goes to `docs/issues/<feature-slug>/spec.md`. | fact | definition | Definitions "Spec"; Parameters `feature-slug` |
| I7 | 16 | ## Process | noise | delete | none: a heading, replaced by `## Steps` of the skeleton |
| I8 | 18 | Explore the repo to understand the current state of the codebase, if you haven't already. | action | strict step | S1.1; S1 Post; Definitions "Explored" |
| I9 | 18 | Use the project's domain glossary vocabulary throughout the spec | constraint | strict step | S4 Constraints 2; Definitions "Glossary" |
| I10 | 18 | respect any ADRs in the area you're touching. | constraint | strict step | S1 Next row 1; S4 Constraints 3; Definitions "ADR" |
| I11 | 20 | Sketch out the seams at which you're going to test the feature. | action | strict step | S2.1; Definitions "Seam" |
| I12 | 20 | Existing seams should be preferred to new ones. | constraint | strict step | S2 Constraints 1 |
| I13 | 20 | Use the highest seam possible. | constraint | strict step | S2 Constraints 2; Definitions "Highest" |
| I14 | 20 | If new seams are needed, propose them at the highest point you can. | condition | strict step | S2 Constraints 1 (the exception) and 2 |
| I15 | 20 | The fewer seams across the codebase, the better - the ideal number is one. | judgment | strict step | S2 Constraints 3 |
| I16 | 22 | Check with the user that these seams match their expectations. | action | strict step | S2.2; S2.3; S2 Post |
| I17 | 24 | Write the spec using the template below | action | strict step | S4.1; S4.3; Definitions "Template" |
| I18 | 24 | and save it to `docs/issues/<feature-slug>/spec.md`. | action | strict step | S4.3; S4 Post |
| I19 | 24 | Put a `Status: ready-for-agent` line under the title | action | strict step | S4.4; S4 Post; T |
| I20 | 24 | no need for additional triage. | fact | definition | Definitions "Spec" |
| I21 | 26, 96 | `<spec-template>` and `</spec-template>` | fact | reference | T |
| I22 | 28-30 | `# <Feature title>` and `Status: ready-for-agent` | fact | reference | T |
| I23 | 32-34 | `## Problem Statement`: The problem that the user is facing, from the user's perspective. | fact | reference | T; heading in S4 Post |
| I24 | 36-38 | `## Solution`: The solution to the problem, from the user's perspective. | fact | reference | T; heading in S4 Post |
| I25 | 40-42 | `## User Stories`: A LONG, numbered list of user stories. | judgment | reference | T; heading in S4 Post |
| I26 | 42-44 | Each user story should be in the format of: 1. As an <actor>, I want a <feature>, so that <benefit> | constraint | reference | T |
| I27 | 46 | Cover all aspects of the feature. | constraint | reference | T |
| I28 | 48-50 | `## Implementation Decisions`: A list of implementation decisions that were made. | fact | reference | T; heading in S4 Post |
| I29 | 50-58 | This can include: The modules that will be built/modified; The interfaces of those modules that will be modified; Technical clarifications from the developer; Architectural decisions; Schema changes; API contracts; Specific interactions | fact | reference | T |
| I30 | 60 | Two contract rules bind the API-contract part of this section: | fact | reference | T; pointer in S4 Constraints 5 |
| I31 | 62-65 | **An external interface is a contract, with examples.** Anything a caller outside the change will touch (an endpoint, a CLI flag, a public function, a file format) is written down as a contract: the shape, the values, and one concrete request/response (or call/return) example. | constraint | reference | T; pointer in S4 Constraints 5 |
| I32 | 66-70 | **A breaking change is a named decision.** If the change alters anything an existing caller depends on — a removed field, a renamed flag, a changed default, a stricter validation — it is listed as its own decision with what breaks and what replaces it, so the implementer and the reviewer see the break at the spec gate instead of in the diff. | constraint | reference | T; pointer in S4 Constraints 5 |
| I33 | 72 | Do NOT include specific file paths or code snippets. | constraint | strict step (enforcement candidate) | S4 Constraints 4; T |
| I34 | 72 | They may end up being outdated very quickly. | fact | reference | T |
| I35 | 74 | Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. | condition | reference | T; pointer in S4 Constraints 4 |
| I36 | 74 | Trim to the decision-rich parts, not a working demo, just the important bits. | judgment | reference | T |
| I37 | 76-78 | `## Security and Data`: Load the `security` skill (`skill_view`) | action | strict step | S4.2; heading in S4 Post |
| I38 | 78 | and answer, in a few lines: the assets worth taking, the actors and trust boundaries, the data classes touched (secret, personal, internal, public), the top threats, and the control for each. | action | reference | T |
| I39 | 78 | Personal data adds a purpose, a lawful basis and a retention period per field. | condition | reference | T |
| I40 | 78 | Write "none: <why>" when the feature touches no data and no boundary. | condition | reference | T |
| I41 | 80-82 | `## Testing Decisions`: A list of testing decisions that were made. Include: | fact | reference | T; heading in S4 Post |
| I42 | 84 | A description of what makes a good test (only test external behavior, not implementation details) | fact | reference | T |
| I43 | 85 | Which modules will be tested | fact | reference | T |
| I44 | 86 | Prior art for the tests (i.e. similar types of tests in the codebase) | fact | reference | T |
| I45 | 88-90 | `## Out of Scope`: A description of the things that are out of scope for this spec. | fact | reference | T; heading in S4 Post |
| I46 | 92-94 | `## Further Notes`: Any further notes about the feature. | fact | reference | T; heading in S4 Post |
| I47 | implicit | Read the glossary and the ADRs before the spec is written (I9 and I10 need them). | action | strict step | S1.2; S1.3 |
| I48 | implicit | Write the seams the user agreed into the spec. | action | strict step | S4.5; T (Testing Decisions) |
| I49 | implicit | Confirm that the file has the `Status:` line and every heading of the template. | action | strict step | S4 Post |
| I50 | implicit | Do not replace a spec that already exists without a yes. | action | strict step | S3.2; S3 Post |

The template (I21 to I46) is used by one step only, S4. It moved to `TEMPLATE.md` so that
`SKILL.md` stays under the body cap: the strict body with the template inline is about
7500 bytes. The rules that are limits (I3, I9, I10, I33) stay in S4 as Constraints, and
S4 Constraints 5 points at the two contract rules (I31, I32).

Scripts (S6): none. The deterministic actions are single commands (`mkdir -p`, `sed -n 3p`,
`grep -cxE`), so they stay inline.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I3 (no interview), I33 (no file paths or code snippets in Implementation Decisions).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I3, I16 | conflict: "Do NOT interview the user" and "Check with the user" | Which questions may the skill ask? | (a) the seam question, and the overwrite question of M17; each other question is an interview; (b) no question, and the seam check is dropped; (c) each question that fills a gap | (a) **repo**: source line 22 is itself a question. Definitions "Interview" |
| M2 | I2, I3 | R5: "what you already know" has no boundary | What is the source of the spec? | (a) the current conversation and the files read in this session; (b) also the memory of earlier sessions | (a), as Definitions "Conversation" |
| M3 | I3 | no "otherwise" branch | What if the conversation holds no feature? | (a) STOP; (b) write the spec with empty sections; (c) ask the user what to build | (a): S1 Post is false → STOP |
| M4 | I3, I45, I46 | no "otherwise" branch | What if the conversation holds nothing for one section? | (a) keep the heading and write `None.`; (b) leave the heading out; (c) ask the user | (a): S4.6 |
| M5 | I6 | R5: `<feature-slug>` has no source | Where does the slug come from? | (a) a parameter; without one, the feature title in lower case, words joined by hyphens; (b) always ask the user | (a) **repo**: `skills/ship/SKILL.md` at `pre-migration` ("resolve the feature slug from the argument", or derive it) |
| M6 | I8 | R6: "understand" and "if you haven't already" have no test | What shows that the exploration is complete? | (a) in this session the code of each module that the feature changes was read; (b) explore again on each run | (a), as Definitions "Explored" |
| M7 | I9 | R5: "the project's domain glossary" has no location, and no "otherwise" branch | Where is the glossary, and what if there is none? | (a) a `CONTEXT.md` file; without one, the terms of the conversation; (b) each file with "glossary" in its name | (a) **repo**: `skills/domain/SKILL.md` at `pre-migration` names `CONTEXT.md` as the glossary |
| M8 | I10 | R5, R6: "respect", "ADRs" and "the area you're touching" have no test | What is an ADR, which ones count, and what is "respect"? | (a) a file in `docs/decisions/` about the code that the feature changes; no decision in the spec contradicts it; (b) each ADR in the repository | (a) **repo**: `skills/domain/SKILL.md` at `pre-migration` puts ADRs in `docs/decisions/` |
| M9 | I10 | no "otherwise" branch | What if the conversation made a decision that contradicts an ADR? | (a) STOP and report the ADR; (b) write the decision and name the ADR in Further Notes; (c) follow the ADR and drop the decision | (a): S1 Next row 1, before the user is asked about seams |
| M10 | I11 | R5: "seam" has no definition | What is a seam? | (a) a public interface where a test observes the behaviour; (b) no definition, and the body names the `tdd` skill | (a) **repo**: `skills/tdd/SKILL.md` ("Seams: where tests go"). One line, so that the body names no skill that the original does not name |
| M11 | I13, I14 | R6: "the highest seam possible", "the highest point you can" | What is "highest"? | (a) of the seams that can observe the behaviour, the one nearest the external caller; (b) the highest function in the call stack of the module | (a) **repo**: `skills/ship/GATES.md` at `pre-migration` ("The highest one available: the HTTP or CLI surface, the application service, the UI flow") |
| M12 | I12, I14 | R10: "should be preferred" has no exception. R6: "if new seams are needed" | When is a new seam needed? | (a) when no existing seam can observe the behaviour; (b) when the user asks for one | (a) |
| M13 | I15 | R10: "the fewer, the better - the ideal number is one" has no exception | How many seams? | (a) SHOULD be one; exception: one seam cannot observe each behaviour of the feature; (b) MUST be one | (a) |
| M14 | I11 | "sketch out" has no output format | What does the sketch hold? | (a) a list: the name of each seam, existing or new, the behaviour it observes; (b) free prose | (a) |
| M15 | I16 | no "otherwise" branch | What if the user does not accept the seams? | (a) if the user names other seams, use them; if the user names none, STOP; (b) revise the list and ask again, at most 3 times; (c) STOP at each "no" | (a): no loop, and no question that is an interview |
| M16 | I16 | no "otherwise" branch | What if no user can answer (a run with no person)? | (a) STOP; (b) write the spec and mark the seams as not confirmed | (a): S2 "Anything else" |
| M17 | I18, I50 | no "otherwise" branch, and an overwrite is destructive | What if the spec file exists? | (a) ask the user to confirm the overwrite; without a yes, STOP; (b) overwrite without a question, as the original does; (c) STOP each time | (a): the acceptance checklist needs a confirmation before a destructive action |
| M18 | I19 | R5: "under the title" has no position | Which line? | (a) line 3, after one blank line; (b) line 2 | (a) **repo**: source lines 28 to 30, and `skills/issues/SKILL.md` "Fields" |
| M19 | I25, I27 | R6: "LONG" has no threshold, "all aspects" has no test | How many user stories? | (a) one for each behaviour that the conversation names, for each actor; two behaviours are not put in one story; no count; (b) a minimum count, such as 10; (c) keep "long" as it is | (a) |
| M20 | I26 | R10: "should be in the format" has no exception | Is the format a MUST? | (a) yes, each user story has the format; (b) SHOULD, with an exception for a story with no actor | (a) |
| M21 | I29 | R4: "the developer" and "the user" | Are they one person? | (a) yes: "the user"; (b) no | (a) |
| M22 | I31, I33 | conflict: a contract needs "one concrete example", and code snippets are not allowed | Is the example of a contract a code snippet? | (a) no, it is allowed; (b) yes, write the contract in prose only | (a): the contract rule cannot be met with (b) |
| M23 | I33 | the scope of "Do NOT include" is not stated | Which sections does it bind? | (a) Implementation Decisions, the section that holds it; (b) the whole spec | (a) |
| M24 | I35, I36 | R6: "note briefly", "decision-rich parts", "just the important bits" | How much of the snippet stays? | (a) one sentence for the note; keep the lines that state the decision, remove the lines that only make the demo run; (b) a maximum number of lines | (a) |
| M25 | I38 | R6: "in a few lines" | How many lines? | (a) one line for each item; (b) at most 10 lines for the section | (a) |
| M26 | I38 | R5: "the top threats" has no count | Which threats are the top ones? | (a) the `security` skill decides: S4 loads it first; (b) a fixed number, such as 3 | (a) **repo**: `skills/security/SKILL.md` ("Plan security in the project") owns this section |
| M27 | I37, I40 | no "otherwise" branch | Is `security` loaded when the feature touches no data? | (a) yes, on each run: the skill holds the data classes that the answer needs; (b) only when data is touched | (a) |
| M28 | I44 | no "otherwise" branch | What if the codebase has no prior art? | (a) write `none`; (b) leave the line out | (a) |
| M29 | I48 | implicit: the seams are agreed, and no statement writes them down | Where do the agreed seams go? | (a) Testing Decisions; (b) they are not written | (a) **repo**: `skills/tdd/SKILL.md` ("the spec's Testing Decisions name the seams") and `skills/ship/GATES.md` at `pre-migration` ("The spec's Testing Decisions should name it") |

## S8. Checks

R1 to R10 and the acceptance checklist of `STRICT-FORMAT.md`, checked by hand on
2027-01-02. Sub-step 3 of S8 (a fresh session lists its guesses) is not done here.

Paths through the Next lines:

| From | Result | To |
|---|---|---|
| S1 | a decision of the Conversation contradicts an ADR | STOP |
| S1 | Post is true | S2 |
| S1 | Anything else | STOP |
| S2 | Post is true | S3 |
| S2 | Anything else | STOP |
| S3 | Post is true | S4 |
| S3 | Anything else | STOP |
| S4 | Post is true | DONE |
| S4 | Anything else | STOP |

No step sends a run back to an earlier step, so the skill has no loop (R9).

## Compact pass

- `TEMPLATE.md` is folded back into `SKILL.md`, below S4. The file is deleted.
- Dropped terms: Conversation, Interview (opening lines), Spec, Template, Glossary, ADR, Explored (S1), Highest (S2).
- The no-interview rule is stated once, above S1, and again in STOP.
- S4.4 and S4.5 (the Status line, the Seams) are carried by the template. S4.6 is now S4.3.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- Security and Data could be `None.`
