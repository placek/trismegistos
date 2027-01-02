---
name: rephrase
description: "Use when the last message did not land: re-pitch it."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Rephrase

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Definitions
- "Last message": the agent's last message before this skill was loaded.
- "Claim": one statement, plan or question in the Last message.
- "Background": at most three sentences that state the task and how far the work has got.
- "Re-pitch": a text that opens with the Background, then states each Claim again in other words.
- "Root": the directory that `git rev-parse --show-toplevel` prints. Outside a repository, the working directory.
- "Glossary": one `CONTEXT.md` file. If the Root has no `CONTEXT-MAP.md`, it is the `CONTEXT.md` in the Root. If the Root has a `CONTEXT-MAP.md`, it is the `CONTEXT.md` of the one context that the Last message is about.
- "Term": a bold name under `## Language` in the Glossary.
- "Avoided word": a word after `_Avoid_:` in the Glossary.
- "STE": ASD-STE100 Simplified Technical English. The STE checks are: active voice; one topic in each sentence; at most 20 words in an instruction and 25 words in any other sentence; one word for each meaning.

## Steps

### S1. Find the Last message
- Pre: This skill was loaded in a session.
- Do:
  1. Find the Last message.
  2. List each Claim.
- Post: The list holds at least one Claim.
- Next: Post is true → S2. Anything else → STOP.

### S2. Read the Glossary
- Pre: S1 Post is true.
- Do:
  1. Run `ls CONTEXT-MAP.md CONTEXT.md` in the Root.
  2. If `CONTEXT-MAP.md` exists, read it.
  3. If `CONTEXT-MAP.md` exists, select the one context that the Last message is about.
  4. If the Glossary exists, read it.
- Constraints: You MUST NOT create or change a file.
- Post: You read one Glossary, or the Root has no `CONTEXT-MAP.md` and no `CONTEXT.md`.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S3 |
  | `CONTEXT-MAP.md` exists, and the Last message is about no context or about several | STOP |
  | Anything else | STOP |

### S3. Write the Re-pitch
- Pre: S2 sent you here.
- Do:
  1. Write the Background.
  2. Write each Claim again in STE.
  3. If the Glossary has a Term for a concept, use that Term.
  4. If S2 read no Glossary, write that fact as the last sentence.
- Constraints:
  - You MUST NOT use an Avoided word.
  - You MUST NOT drop a Claim.
  - You MUST NOT add a statement other than the Background, the Claims and the sentence of sub-step 4.
  - You MUST NOT continue the task.
  - You MUST NOT create or change a file.
- Post: The Re-pitch opens with the Background, holds each Claim, passes the STE checks and holds no Avoided word.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | DONE |
  | Post is false, and S3 has run once | S3 |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last command and its output.
2. If S2 found no single context, ask the user which `CONTEXT.md` applies.
3. Do not try another approach. Do not create or change a file.
4. Wait for the user.

## DONE
Send the Re-pitch as the whole reply. Then wait for the user.
