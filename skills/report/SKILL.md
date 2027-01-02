---
name: report
description: "Use when turning this session, or part of it, into a plain-language report for a non-technical reader."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Report

Numbered steps; `method` holds the defaults.

- `reader` (required): a named person or one role, with a stake in the work, who does not read the code. For an agent: `handover`.
- `shape` (required): `progress-report`, `change-summary`, `how-to` or `explainer`; each purpose is under Shapes.
- `part` (required): the whole session, or one feature, decision or problem in it.
- `place` (default: the current directory): a directory or file path that the user or a calling skill named.

### S1. Pin `reader`, `shape` and `part`
1. Read the parameters from the arguments and the request.
2. If the request states a purpose and no `shape`, pick the shape with that purpose.
3. If a required parameter is open, ask for every open one in one message, once.
- MUST NOT ask the user about the subject: you were there.
- Post: `shape` and `part` are set, and `reader` is not a group ("stakeholders").

### S2. Write the headline
1. Read `part` in the session and its artifacts: commits, diffs, `docs/issues/` files, specs, ADRs.
2. Write the headline: the one sentence the reader would keep if they read nothing else.
3. If you cannot, read the session again and retry, once.
4. Write the so-what after it: what the reader can now do, what changed for them, or what it costs or saves.
- Post: the headline states an outcome or a status of `part`, and the so-what follows it.

### S3. Write the draft
1. Fill the template of `shape`. A section with nothing to say holds "None", or the template's words for that case.
- Order: headline, so-what, body, risks and the ask, detail. Without a `**Headline:**` line, both open the first paragraph.
- Outcomes, not activities: "Customers can now pay by invoice", not "implemented the invoice module". Activities are evidence, one line at most.
- Use the project's own words: if `CONTEXT.md` exists, its terms; if not, the user's. Explain an acronym, or a term with no plain word, once in parentheses.
- State what is done, partly done and not started. A failure or slip goes into the headline or the so-what, before the first finished outcome.
- One ask at most: what exactly, by when, with your recommendation. Without one: "No action needed".
- No hedge ("should", "probably") on an outcome a command run in this session showed to work. Call any other untested.
- In a progress report, "At risk" again for the same risk, with nothing changed since the last one, is "Off track".
- MUST NOT praise the work.
- MUST NOT write a file path, function name, ticket number, branch name or tool name, except in a link the user or a calling skill asked for.
- Post: the draft has every section of the template, and no such name outside such a link.

### S4. Cut and check
1. From the bottom up, delete each sentence that tells this reader nothing new: usually a third of a draft.
2. Reread as the reader. If a check in Post fails, correct the draft and reread.
- Post: the headline is clear without the session; nothing the reader needs is missing; nothing else is present.

### S5. Save
1. Redact secrets and personal data (`security`).
2. If `place` is a file, use it. If not, use `<shape>-<slug>.md` in it; the slug is the subject in at most five lower-case, hyphenated words.
3. If that file exists, ask the user for a yes to replace it, or for another path.
4. Write the report.
- Post: `test -s <path>` exits 0, and the report holds no secret or personal data.
- Next: the file existed and the user gave neither → STOP, file unchanged.

## DONE
Report: the path, the reader, `part`, and the shape (say so if you picked it).

## Shapes

**Progress report** (where things stand):

```text
# <Project or feature>: progress, <date>

**Status:** On track / At risk / Off track
**Headline:** <one sentence>

## Done
- <outcome, in the reader's terms>

## In progress
- <item>: <how far, what is left>

## Not started / dropped
- <item>: <why, if it was dropped>

## Risks
- <risk>: <what it would mean for the reader>; <what we are doing about it>

## Needs from you
- <specific ask, by when, with a recommendation> (or "No action needed")

## Next
- <what happens next, and when the next update comes>
```

**Change summary** (what is different now and why):

```text
# <What changed>

**Headline:** <one sentence>

## Before
<how it worked or looked for the reader>

## After
<how it works now; what they can do that they could not>

## Why
<the reason the change was made, in the reader's terms, and any trade-off accepted>

## What stays the same
<reassurance about what this did not touch>

## Anything to watch for
<known limitations, follow-ups, or "nothing">
```

**How-to** (instructions a reader can follow without help):

```text
# How to <do the thing>

<One paragraph: when you would do this and what you end up with.>

## Before you start
- <what you need>

## Steps
1. <one action per step, in the reader's words, with what they should see afterwards>

## If something goes wrong
- <symptom>: <what to do>
```

**Explainer** (documentation of how something works, for reference):

```text
# <Topic>

<What it is and why it exists, two or three sentences.>

## How it works
<walk through it in the order the reader meets it, plain language, no internals>

## Terms
- **<term>**: <one-line meaning>

## Common questions
- **<question>?** <answer>
```

## Credits

Distilled from Anthropic's [`stakeholder-update`](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/skills/stakeholder-update/SKILL.md) (Apache-2.0: audience formats, status framework, risk communication) and rampstack's [`stakeholder-communication`](https://github.com/rampstackco/claude-skills/blob/main/skills/stakeholder-communication/SKILL.md) (MIT: the five questions, inverted pyramid, cutting rules, failure patterns).
