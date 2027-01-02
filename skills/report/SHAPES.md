# Shapes

Reached from `report` step S3, which fills one of these four templates. The Shape names and
their purposes are in the Definitions of [`SKILL.md`](SKILL.md).

## Rules for every template

- Keep every section of the template. A section with nothing to say holds the word "None",
  or the words the template gives for that case ("No action needed", "nothing").
- A template with a `**Headline:**` line holds the Headline there, and the So-what directly
  after it.
- A template with no `**Headline:**` line (how-to, explainer) opens its first paragraph with
  the Headline, then the So-what.
- In a progress report, `**Status:**` is one of the three values. "At risk" (yellow) that
  the previous progress report gave for the same risk, with nothing changed since, is
  written "Off track" (red): yellow that never changes is red.

## Templates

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
