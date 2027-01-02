# The strict format

Reached from `authoring` when the document you are writing is a **procedure** or an
**orchestrator**: a skill with an ordered sequence of actions and a checkable result. A rule
skill has no steps and stays flat reference. To convert an existing skill:
[`MIGRATING.md`](MIGRATING.md).

## When to use it

Use numbered steps when a run can go wrong in an order, a branch, a loop, or an action that
is destructive or leaves the repository. A short linear skill with none of those stays
prose, and only R2 to R4 and R6 bind it (`rephrase`, `handover`, `research`).

## Skeleton

The defaults live once, in `method` ("Running numbered steps"), which every session has
loaded. A skill writes only what differs from them.

```text
---
<front matter: unchanged>
---

# <Skill name>

Numbered steps; `method` holds the defaults.

- `<parameter>` (required | default <x>): <allowed values>
- "<Term>": <one testable meaning>

### S1. <Verb + object>
- Pre: <only what the step before does not already guarantee>
1. <One action.>
2. <One action.>
- MUST NOT <action>.
- Post: <what a command or a yes/no question can confirm>
- Next: <condition> → S4.

## STOP
<only what differs from the default, for example the state to leave behind>

## DONE
Report: <the result fields>.
```

| Leave it out | The default that covers it |
| --- | --- |
| `Pre: S1 is complete` | a step starts when the `Post` before it is true |
| `Next: Post is true → S2` | the next step follows |
| `Next: anything else → STOP` | no match and a false `Post` is STOP |
| "at most 3 times" | the loop maximum is 3 |
| report, do not try another approach, wait | the STOP protocol |

`Next: S6`, without a condition, names the step that follows a true `Post`. Write a `Next`
line for: a jump, the end of the run before the last step, a STOP that a true
`Post` would hide. When a step chooses between several targets, its `Next` lines cover every
case, because a true `Post` with no match falls through to the next step.

A term earns a definition when it carries a threshold or a meaning the word alone does not
have, **and** it is used in two places or more. Used once, it is written out where it is
used. A word the reader already knows ("the document", "the repository") has none.

## Rules

| ID | Rule |
| --- | --- |
| R1 | Each step has one outcome and a stable ID. |
| R2 | Each sub-step has one action, in the imperative, in at most 20 words. |
| R3 | The condition comes before the command: "If X, do Y." |
| R4 | Each concept has one term. Synonyms are not allowed. |
| R5 | Each term with a threshold or a special meaning is defined once. |
| R6 | Untestable words are not allowed: "appropriate", "if needed", "properly", "etc." |
| R7 | A command or a yes/no question can check each postcondition. |
| R8 | Each result of a step has a target: a `Next` line, or the default. |
| R9 | Each loop has a maximum count: 3, or the number the step states. |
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

The body cap ([`BODY-CAP.md`](BODY-CAP.md)) binds before the 500-line limit does. The first
migration wrote every default into every step, and 26 skills grew from 85 KB to 135 KB; the
defaults moved to `method` for that reason. So:

- **Steps, terms and parameters stay in `SKILL.md`.** Facts that one branch uses move to a
  reference file, and the step that needs it names it. What every run reads stays in the
  body: moving it out hides its cost and does not save it.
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

- [ ] Every step has actions and a Post; a Pre or Next only where it differs from the default.
- [ ] Every result of every step has a target, and every path ends at DONE or STOP.
- [ ] Every loop has a maximum: 3, or a stated number.
- [ ] A search for "appropriate", "if needed", "properly", "as necessary", "where possible" and "etc." finds nothing.
- [ ] Every defined term is used twice or more, with one spelling and one meaning.
- [ ] Every sub-step has one action and at most 20 words.
- [ ] Every destructive action has a confirmation step before it.
- [ ] Loose steps state the goal, the criteria and the output format, and nothing more.
- [ ] `name`, `description` and `metadata` are unchanged.
- [ ] `SKILL.md` is under the body cap.
