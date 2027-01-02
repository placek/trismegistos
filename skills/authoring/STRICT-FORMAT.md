# The strict format

Reached from `authoring` when the document you are writing is a **procedure** or an
**orchestrator**: a skill with an ordered sequence of actions and a checkable result. A rule
skill has no steps and stays flat reference. To convert an existing skill:
[`MIGRATING.md`](MIGRATING.md).

## Skeleton

```text
---
name: <unchanged>
description: <unchanged>
metadata: <unchanged>
---

# <Skill name>

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `<name>` (required | optional, default <x>): <allowed values>

## Definitions
- "<Term>": <one testable meaning>

## Steps

### S1. <Verb + object>
- Pre: <what must be true before the step>
- Do:
  1. <One action.>
  2. <One action.>
- Constraints: You MUST NOT <action>.
- Post: <what a command or a yes/no question can confirm>
- Next:
  | Result         | Go to |
  |----------------|-------|
  | <condition>    | S2    |
  | <condition>    | S4    |
  | Anything else  | STOP  |

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report <the result fields>.
```

A section with nothing in it is left out (`Parameters` of a skill that takes none,
`Constraints` of a step that has none).

## Rules

| ID | Rule |
| --- | --- |
| R1 | Each step has one outcome and a stable ID. |
| R2 | Each sub-step has one action, in the imperative, in at most 20 words. |
| R3 | The condition comes before the command: "If X, do Y." |
| R4 | Each concept has one term. Synonyms are not allowed. |
| R5 | Each term with a threshold or a special meaning is in Definitions. |
| R6 | Untestable words are not allowed: "appropriate", "if needed", "properly", "etc." |
| R7 | A command or a yes/no question can check each postcondition. |
| R8 | Each Next table ends with an "Anything else" row. |
| R9 | Each loop has a maximum count. |
| R10 | Each SHOULD states its exception. |

The skeleton follows [Agent SOP](https://github.com/strands-agents/agent-sop) for structure
and RFC 2119 keywords. R2 to R4 follow [ASD-STE100](https://asd-ste100.org/about_STE.html).
Pre, Post and Next come from design by contract and decision tables.

## Where each statement goes

Give each statement the first mechanism that matches.

| If the statement is | Mechanism | Destination |
| --- | --- | --- |
| Noise, or something the model does correctly without it | Delete | None |
| An action with the same output for the same input | Script | `scripts/` |
| An order or limit that must never be broken | Enforcement outside the prompt | Hook, permission or workflow engine |
| An action that needs the model but has a checkable result | Strict step | `## Steps` |
| A judgment with several valid answers | Loose step: goal, criteria and output format only | `## Steps` |
| A fact used in one branch only | Reference file | beside `SKILL.md` |
| Any other fact | Definition or parameter | `SKILL.md` |

## What this repository adds

The pilot migration (`conflicts`) showed that the format is about 3.5 times the size of
free prose, and the body cap ([`BODY-CAP.md`](BODY-CAP.md)) still binds. So:

- **The cap wins over the 500-line limit.** Steps, Definitions and Parameters stay in
  `SKILL.md`. Facts that one branch uses move to a reference file, and the step that needs
  the file names it.
- **A Next with two rows may be one line:** `- Next: Post is true → S2. Anything else → STOP.`
  Three rows or more are a table.
- **A deterministic action that is one existing command stays inline** as that command
  (`git status`). Write a script only when several commands run together with logic
  between them.
- **An orchestrator's body names the same skills after the rewrite as before.** The
  approval gate reads `SKILL.md` for skill names: a yes for the orchestrator covers every
  orchestrator its body names. A name added widens what one yes covers; a name dropped
  adds a prompt. Compare the two sets of names before release.
- **A skill another skill cites keeps the cited name.** Search the repository for the
  heading, file or step you are about to rename, and keep it if anything points at it.

## Acceptance checklist

- [ ] Every step has Pre, Do, Post and Next.
- [ ] Every Next ends with an "Anything else" row.
- [ ] Every loop has a maximum count.
- [ ] Every path ends at DONE or STOP.
- [ ] A search for "appropriate", "if needed", "properly", "as necessary", "where possible" and "etc." finds nothing.
- [ ] Every defined term is used with one spelling and one meaning.
- [ ] Every sub-step has one action and at most 20 words.
- [ ] Every deterministic action of more than one command is a script call.
- [ ] Every destructive action has a confirmation step before it.
- [ ] Loose steps state the goal, the criteria and the output format, and nothing more.
- [ ] `name`, `description` and `metadata` are unchanged.
- [ ] `SKILL.md` is under the body cap.
