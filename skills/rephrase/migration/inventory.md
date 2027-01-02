# rephrase: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition.

The original body is one sentence (line 12). It reads as the user's own words to the agent.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | Wait, I don't understand where you've got to here. | fact | definition | Definitions "Background"; S3 Constraints ("continue the task"); DONE |
| I2 | 12 | Re-pitch that: | judgment | loose step | S3; Definitions "Re-pitch", "Last message", "Claim" |
| I3 | 12 | give me a little bit of context, | action | loose step | S3.1; Definitions "Background"; S3 Post |
| I4 | 12 | talk in ASD-STE100 Simplified Technical English, | constraint | loose step | S3.2; Definitions "STE"; S3 Post |
| I5 | 12 | and use the ubiquitous language from `CONTEXT.md` | constraint | loose step | S3.3; S3 Constraints ("Avoided word"); Definitions "Glossary", "Term", "Avoided word" |
| I6 | 12 | (follow `CONTEXT-MAP.md` to the right one if the repo has more than one). | condition | strict step | S2.1 to S2.3; S2 Next; Definitions "Glossary", "Root" |
| I7 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I8 | implicit | Find the message that did not land (line 3: "the last message"). | action | strict step | S1 |
| I9 | implicit | Read the `CONTEXT.md` before you use its language. | action | strict step | S2.4 |
| I10 | implicit | Send the re-pitch as the reply. | action | strict step | DONE |

No statement is deleted. No statement is a script: the one deterministic action is one
existing command (`ls`, S2.1), so it stays inline (S6: no script). No reference file: the
skill has no fact that only one branch uses.

S3 is the loose step: the wording of a Re-pitch has several valid answers. Its title is the
goal, its Do and Constraints are the criteria, and its Post is the check of the output.

The original body names no skill in backticks. It holds the word "repo" in the sense of
"repository"; the new body says "repository".

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
none from the original text. If `owner` accepts M4 and M8, "create or change no file while
this skill runs" (S2 and S3 Constraints, STOP 3) is a candidate for a read-only permission.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I2 | S2: the skill states no checkable result | What shows that the re-pitch is complete? | (a) it opens with the Background, holds each Claim, passes the STE checks and holds no Avoided word; (b) the user says that it landed | (a): one run can check it. (b) needs a second turn |
| M2 | I2 | R5: "that" has no referent in the body | Which text is re-pitched? | (a) the agent's last message before the skill was loaded; (b) the whole session | (a) **repo**: the description, line 3 ("the last message did not land") |
| M3 | I2 | R5: "re-pitch" has no test | What may change between the message and the re-pitch? | (a) the words and the order; each claim stays and none is added; (b) detail may be dropped; (c) no limit | (a) |
| M4 | I1 | R6: "Wait" does not say what follows the re-pitch | Does the agent continue the task in the same reply? | (a) no: the re-pitch is the whole reply, then the agent waits; (b) yes, after the re-pitch | (a) |
| M5 | I3 | R6: "a little bit of context" | How much, and about what? | (a) at most three sentences, first in the reply: the task and how far the work has got (I1: "where you've got to"); (b) one sentence; (c) no limit | (a) |
| M6 | I3, I6 | R4: "context" names two things: the opening of the reply (I3) and an area that `CONTEXT-MAP.md` lists (I6) | Which one keeps the word? | (a) the map's areas stay "context", as in `skills/domain/`; the opening becomes "Background"; (b) the opening stays "Context"; the areas become "map entry" | (a) |
| M7 | I4 | R5: STE has a special meaning and no definition here | What is checked? | (a) four checks taken from the standard: active voice, one topic in each sentence, at most 20 words in an instruction and 25 in any other sentence, one word for each meaning; (b) the name of the standard only | (a). `skills/authoring/STRICT-FORMAT.md` takes R2 to R4 from the same standard |
| M8 | I5 | no "otherwise" branch | What if the repository has no `CONTEXT.md` and no `CONTEXT-MAP.md`? | (a) write the re-pitch without a glossary, say so in its last sentence, create no file; (b) STOP; (c) create a `CONTEXT.md` | (a) |
| M9 | I5 | R4, R5: "ubiquitous language" has no test | What is the language, and what is "use"? | (a) the bold names under `## Language`; use the name, and never a word after `_Avoid_:`; (b) any wording in the file | (a) **repo**: `skills/domain/CONTEXT-FORMAT.md` (Structure) |
| M10 | I6 | R6: "the right one" | Which `CONTEXT.md` is right, and what if that is not clear? | (a) the one context that the last message is about; if it is about none or about several, STOP and ask the user; (b) read each context that matches, and treat "none" as M8 | (a) **repo**: `skills/domain/CONTEXT-FORMAT.md` ("infer which one the current topic relates to. If unclear, ask.") |
| M11 | I6 | no "otherwise" branch | What if `CONTEXT-MAP.md` names a `CONTEXT.md` that does not exist? | (a) STOP; (b) continue as in M8 | (a) |
| M12 | I6 | R5: "the repo" has no test | Where are the two files looked for? | (a) the git top level; outside a repository, the working directory; (b) the working directory only | (a) **repo**: `skills/domain/SKILL.md` ("at the root") |
| M13 | I8 | no "otherwise" branch | What if the session holds no message from the agent? | (a) STOP; (b) re-pitch the whole session | (a) |
| M14 | I2 | the Post of S3 can fail, and the original has no correction loop (R9) | What if the re-pitch fails its check? | (a) write it once more, then STOP; (b) STOP at once; (c) send it as it is | (a): the original always gives a re-pitch, so (b) changes behaviour more; (c) makes the Post empty. Maximum: S3 runs twice |

## S8. Walk of every Next

| From | Result | To |
|---|---|---|
| S1 | at least one Claim | S2 |
| S1 | anything else (no Last message) | STOP |
| S2 | one Glossary read, or neither file in the Root | S3 |
| S2 | map exists, no context or several | STOP |
| S2 | anything else (the map names a missing file) | STOP |
| S3 | Post true | DONE |
| S3 | Post false, first run | S3 (second and last run) |
| S3 | anything else (Post false on the second run) | STOP |

Every path ends at DONE or STOP. The one loop (S3) has a maximum of two runs.
