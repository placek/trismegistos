# questionnaire: inventory

Source: `SKILL.md` at `pre-migration` (59 lines; no reference file beside it). Types: action,
condition, constraint, fact, judgment, noise. Mechanisms (S5): delete, script, enforce,
strict step, loose step, reference, definition.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter, title |
| I2 | 12 | Turn something the user can't answer alone into a **questionnaire**: | action | definition | Parameters `topic`, Definitions "Questionnaire" |
| I3 | 12 | a Markdown document they hand to one person to fill in async, or fill out together over a meeting. | fact | definition | Definitions "Questionnaire", "Recipient" |
| I4 | 12 | The recipient holds knowledge the user lacks; | fact | definition | Definitions "Recipient", "Expertise" |
| I5 | 12 | the questionnaire pulls it out of them. | noise | delete | none: says again what I3 and I4 say |
| I6 | 14 | **Grill the send, not the subject.** | constraint | strict step | S1 Constraints, S2 Constraints |
| I7 | 14 | Interview the user only about the _send_, | constraint | strict step | S1 Constraints, S2 Constraints, Definitions "Send" |
| I8 | 14 | which they can answer from their own knowledge: | fact | delete | none: the reason for I7, no action |
| I9 | 14 | who it goes to, and what they need back. | fact | definition | Definitions "Send" |
| I10 | 14 | The questions in the document then target the **gap** between what the recipient knows and what the user needs. | constraint | strict step | S3.1, S3 Constraints, Definitions "Need" |
| I11 | 17 | **Who is it going to?** | action | strict step | S1 title |
| I12 | 17 | Ask, in one exchange, the recipient's role, expertise, and relationship to the user. | action | strict step | S1.1, S1.2 |
| I13 | 17 | This fixes the questionnaire's tone and how much context it must carry. | fact | strict step | S4.2 (context), S4.6 (tone) |
| I14 | 17 | Done when you know who the recipient is and what they know that the user doesn't. | condition | strict step | S1 Post, Definitions "Expertise" |
| I15 | 19 | **What do you need back?** | action | strict step | S2 title |
| I16 | 19 | Ask, in one exchange, the specific decisions or facts the user can't resolve alone and needs from this person. | action | strict step | S2.1, S2.2, Definitions "Need" |
| I17 | 19 | Done when you have a concrete list of what the user must walk away able to do or decide. | condition | strict step | S2.3, S2 Post |
| I18 | 21 | **Write the questionnaire.** | action | strict step | S3, S4, S5 |
| I19 | 21 | Draft questions aimed at the gap from steps 1–2, | action | strict step | S3.1 |
| I20 | 21 | following the Document structure below. | action | strict step | S4, section "Document structure" |
| I21 | 21 | Write it to `questionnaire-<slug>.md` in the current directory | action | strict step | S5.3, Definitions "File" |
| I22 | 21 | (slug from the topic) | fact | definition | Definitions "Slug", Parameters `topic`, S5.1 |
| I23 | 21 | and report the path. | action | strict step | DONE |
| I24 | 21 | Done when the file exists and every item the user named in step 2 is covered by a question. | condition | strict step | S3 Post, S5 Post |
| I25 | 23 | ## Document structure | fact | definition | heading kept, after DONE |
| I26 | 25 | Frame the document as a **discovery questionnaire**: the user lacks context, the recipient holds it. | constraint | strict step | S4.1, Template Purpose Placeholder |
| I27 | 25 | Order questions most-important-first, | action | strict step | S3.6, Definitions "Rank" |
| I28 | 25 | since async means you may only get one pass, | fact | delete | none: the reason for I27, no action |
| I29 | 25 | and group them under `##` headings by theme once there are more than a handful. | condition | strict step | S3.4, S3.5, S4.5 |
| I30 | 25 | Write it using the template below. | action | strict step | S4, Definitions "Template" |
| I31 | 27, 59 | `<questionnaire-template>` … `</questionnaire-template>` | fact | definition | Template tags kept, Definitions "Template" |
| I32 | 29 | `# <Questionnaire title>` | fact | definition | Template, S4.1 |
| I33 | 31 | **Purpose:** why this questionnaire exists and the decision riding on it. | fact | definition | Template, S4.1 |
| I34 | 33 | **From:** <the user>, **To:** <the recipient>, **How your answers will be used:** <where they go> | fact | definition | Template, S4.1 (From, To), S4.3 and S4.4 (use), Definitions "Fact field" |
| I35 | 35-37 | ## Context. One paragraph orienting a recipient who wasn't in the user's head. | action | strict step | S4.2, Template |
| I36 | 37 | Enough to answer well, not a page. | constraint | strict step | S4.2 ("one paragraph"), Template |
| I37 | 39-41 | ## How to answer. Deadline and rough effort. | action | strict step | S4.3, S4.4, Template, Definitions "Fact field" |
| I38 | 41 | Partial answers and "I don't know" are useful: flag anything you're unsure of rather than skipping it. | fact | definition | Template, word for word |
| I39 | 43-45 | ## <Theme heading>. One `##` section per theme. | action | strict step | S4.5, Template |
| I40 | 45 | Under each, its questions, most-important-first. | action | strict step | S3.6, S4.5 |
| I41 | 45 | Every question is one idea, never compound, | constraint | strict step | S3.2, S3 Post, Definitions "Question", "Compound" |
| I42 | 45 | with an answer stub directly beneath, | constraint | definition | Definitions "Question", Template example |
| I43 | 45 | and a one-line _why this matters_ only where the question could be misread or invite a throwaway answer. | condition | strict step | S3.3, S3 Constraints, Definitions "Fragile" |
| I44 | 47-53 | `<question-example>` … `</question-example>`: the example question, its reason line and its stub. | fact | definition | Template, word for word; Definitions "Template" |
| I45 | 55-57 | ## Anything else? A closing catch-all: anything we didn't ask that we should know? | action | definition | Template |
| I46 | implicit | Form the slug before the file is named. | action | strict step | S5.1 |
| I47 | implicit | Look for a file of the same name before writing. | action | strict step (enforcement candidate) | S5.2, S5 Constraints, S5 Next |
| I48 | implicit | Keep, for each item of step 2, the questions that cover it, so that I24 can be checked. | action | strict step | S3.1, S3 Post |
| I49 | implicit | Leave the template tags and the example question out of the written document. | constraint | strict step | S4 Constraints, Definitions "Placeholder" |

Scripts (S6): none. The one deterministic command is `test -s`, inline in S5 Post.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I47 (no write over an existing File without the user's yes). I6 and I7 (ask only about the
Send) stay prompt-only: a hook cannot read what a question is about.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I12, I16 | R5: "in one exchange" has no stated meaning | What is one exchange? | (a) one message that holds every question of the step, and the user's reply; (b) one question for each message | (a) |
| M2 | I12 with I14, I16 with I17 | conflict: one exchange, but the "done when" condition can be false after it | What if the reply leaves the condition false? | (a) ask once for the missing part, then STOP; (b) STOP at once; (c) ask until it is complete | (a) |
| M3 | I3 | no "otherwise" branch: "one person" | What if the user names several people? | (a) the one follow-up of S1 asks for one person; still several is STOP; (b) one file for each person; (c) one file for the group | (a) |
| M4 | I12, I16 | no "otherwise" branch | What if the request already states the recipient or the items? | (a) ask all the same, as the text says; (b) ask only for what the session does not state | (a) |
| M5 | I16, I17 | R6: "specific", "concrete" | What makes a list item concrete? | (a) it names one decision or one fact; (b) any item the user gives | (a) |
| M6 | I9, I10, I16, I19 | R4: "the gap", "what they need back" and "decisions or facts" name one concept | Which term? | (a) "Need" only; (b) "Gap" as a second term | (a) |
| M7 | I13 | R6: "tone" and "how much context" have no test | How does the recipient set them? | (a) Context is written for a reader with the Recipient's Expertise; the wording is what the user writes to a person in that relationship; (b) delete as a reason; (c) fixed rules of register | (a); the tone half stays a judgment |
| M8 | I22 | R5: "slug" has no form | What is the slug? | (a) at most five lowercase ASCII words of the topic, joined by hyphens; (b) any short name | (a) |
| M9 | I21, I47 | no "otherwise" branch, and a write over a file is destructive | What if the file exists? | (a) ask for a yes to replace it; no yes is STOP; (b) replace it; (c) add a number to the name | (a) **repo**: `skills/authoring/STRICT-FORMAT.md`, acceptance checklist, "Every destructive action has a confirmation step before it" rules out (b) |
| M10 | I29 | R6: "more than a handful" | What is the threshold? | (a) more than 5 questions; (b) more than 7; (c) always group | (a) |
| M11 | I29 with I39 | conflict: the template always has a theme heading, but grouping starts above the threshold | What holds the questions at or below the threshold? | (a) one `## Questions` section; (b) one section with a theme name; (c) no `##` section | (a) |
| M12 | I27, I40 | R5: "most important" has no test | What ranks a question? | (a) more Needs depend on its answer; a tie keeps the user's order; (b) ask the user to rank; (c) the agent's judgment with no criterion | (a) |
| M13 | I43 | R6: "could be misread", "throwaway answer" | When does a question get the reason line? | (a) it has two readings, or a one-word answer could close it without supplying the Need; (b) always; (c) never | (a) |
| M14 | I34, I37 | R5: deadline, effort and the use of the answers have no source; steps 1 and 2 do not ask for them | Where do the values come from? | (a) from the session; a value not stated leaves its placeholder, and the report names it; (b) add them to the S2 message; (c) the agent estimates them | (a) |
| M15 | I37 | R6: "rough" effort | What form has the effort? | (a) a time estimate, as the user states it; (b) free text | (a) |
| M16 | I36 | R6: "Enough to answer well, not a page" | What bounds Context? | (a) one paragraph, the bound I35 already gives; (b) a word limit | (a) |
| M17 | I26 | R6: "frame" has no test | Where does the framing show? | (a) the Purpose line names what the user lacks and the Recipient holds; (b) delete; (c) the word "discovery" in the title | (a) |
| M18 | I10, I19 | no "otherwise" branch | What if a Need lies outside the Recipient's Expertise? | (a) ask it all the same; (b) leave it out and report it; (c) STOP | (a) **repo**: this skill, I24 (every item is covered) and I38 ("I don't know" is useful) |
| M19 | I2 | R5: "something the user can't answer alone" has no source | Where does the topic come from? | (a) the request of the user, as parameter `topic`; without one S1 cannot run and ends at STOP; (b) ask the user for it | (a) |
| M20 | I3 | a condition with no stated effect: "async, or … over a meeting" | Does the way of filling in change the document? | (a) no, one document serves both and the agent does not ask; (b) ask, and write two forms | (a) |
| M21 | I44 | R5: the example and the tags have no stated role | Is the example copied into the document? | (a) no, it shows the form of one Question; (b) yes | (a) |
| M22 | STOP | the original has no stop state | What does STOP leave? | (a) no File is written; (b) a partial File | (a) |

## S8. Paths walked by hand

| Path | Ends at |
|---|---|
| S1 → S2 → S3 → S4 → S5 → DONE | DONE |
| S1, Post false (no `topic`, or the Recipient is still open after the one follow-up) | STOP |
| S2, Post false (no Need after the one follow-up) | STOP |
| S3, Post false | STOP |
| S4, Post false | STOP |
| S5, the File existed and the user did not say yes | STOP |
| S5, the write failed | STOP |

No Next returns to an earlier step. The two follow-up questions (S1.2, S2.2) run once each.

## Compact pass

- Deleted terms: "Questionnaire" and "Recipient" (the introduction), "Send" (S1, the MUST NOT line), "Question" and "Compound" (S3.1, S3.2), "Fragile" (S3.3), "Rank" (S3.5), "Template" and "Placeholder" (S4), "Fact field" (S4, the MUST NOT line), "Slug" and "File" (S5.1).
- S3.4 and S3.5 are now S3.4, and S3.6 is now S3.5.
- S4.1, S4.3, S4.4 and S4.5 are now S4.1 and the MUST NOT line; S4.6 is now S4.3.
- The S2 constraint is now in S1, which names S2.
