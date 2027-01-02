---
name: report
description: "Use when turning this session, or part of it, into a plain-language report for a non-technical reader."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Report

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `reader` (required): a named person or one role.
- `shape` (required): `progress-report`, `change-summary`, `how-to` or `explainer`.
- `part` (required): the whole session, or one feature, decision or problem in it.
- `place` (optional, default: the current directory): a directory or a file path that the user or a calling skill named.

## Definitions
- "Report": the document this skill writes and saves.
- "Draft": the Report before S5 saves it.
- "Reader": the person `reader` names. The Reader has a stake in the work, does not read the code, and is not an agent (for an agent: `handover`).
- "Shape": progress report (where things stand), change summary (what is different now and why), how-to (instructions the Reader can follow without help), explainer (how something works, for reference).
- "Headline": one sentence that the Reader would keep if they read nothing else.
- "So-what": one sentence directly after the Headline. It states what the Reader can now do, what changed for them, or what it costs or saves.
- "Outcome": a result the Reader can see or use. What you did is an activity, not an Outcome.
- "Code word": a file path, function name, ticket number, branch name or tool name.
- "Verified": a command run in this session showed that it works.
- "Ask": one decision, piece of information or review that you need from the Reader.
- "Slug": the subject of the Report in at most five lower-case words, joined by hyphens.

## Steps

### S1. Pin `reader`, `shape` and `part`
- Pre: The user or a calling skill asked for a Report.
- Do:
  1. Read `reader`, `shape`, `part` and `place` from the arguments and the request.
  2. If the request states a purpose and no `shape`, pick the Shape with that purpose.
  3. If a required parameter is open, ask for every open one in one message.
- Constraints:
  - You MUST NOT ask a second time.
  - You MUST NOT ask the user about the subject of the Report.
- Post: `reader` names a person or one role, not a group ("stakeholders"). `shape` and `part` are set.
- Next: Post is true → S2. Anything else → STOP.

### S2. Write the Headline and the So-what
- Pre: S1 Post is true.
- Do:
  1. Read `part` in the session and its artifacts: commits, diffs, `docs/issues/` files, specs, ADRs.
  2. Write the Headline.
  3. If you cannot write the Headline, read the session again and repeat sub-step 2.
  4. Write the So-what.
- Constraints: You MUST NOT do sub-step 3 more than once.
- Post: The Headline is one sentence that states an Outcome or a status of `part`. The So-what follows it.
- Next: Post is true → S3. Anything else → STOP.

### S3. Write the Draft (loose step)
- Pre: S2 Post is true.
- Goal: As the person responsible for the work, report `part` so that the Reader understands it without the code.
- Do:
  1. Fill the template of `shape` in [SHAPES.md](SHAPES.md).
- Criteria:
  - The order is Headline, So-what, body, risks and the Ask, detail. A Reader who stops halfway has the important part.
  - Each body item is an Outcome: "Customers can now pay by invoice", not "implemented the invoice module". Activities are evidence: one line at most.
  - The words are the project's own, from `CONTEXT.md`. Without that file, they are the user's words.
  - Plain words replace technical terms. An acronym, or a term with no plain word, is explained once, in parentheses.
  - The Draft states what is done, what is partly done and what is not started.
  - Each failure or slip comes before the first finished Outcome.
  - There is one Ask, with what exactly, by what date, and your recommendation. Without an Ask, the Draft says "No action needed".
  - A Verified Outcome has no hedge ("should", "probably"). Any other Outcome is called untested.
- Constraints:
  - You MUST NOT write a Code word, except in a link that the user or a calling skill asked for.
  - You MUST NOT praise the work.
- Post: The Draft has every section of the template, and no Code word outside such a link.
- Next: Post is true → S4. Anything else → STOP.

### S4. Cut and check the Draft
- Pre: S3 Post is true.
- Do:
  1. Delete each sentence that tells this Reader nothing new. Start at the bottom of the order.
  2. Expect to delete about a third of a first Draft.
  3. Answer the three checks in Post as the Reader.
  4. If a check fails, correct the Draft and repeat sub-step 3.
- Constraints: You MUST NOT do sub-step 4 more than 3 times.
- Post: The Headline is clear without the session. Nothing the Reader needs is missing. Nothing the Reader does not need is present.
- Next: Post is true → S5. Anything else → STOP.

### S5. Save the Report
- Pre: S4 Post is true.
- Do:
  1. Redact secrets and personal data by the Redact rule of `security`.
  2. If `place` is a file path, use it. If not, use `<shape>-<Slug>.md` in `place`.
  3. If a file exists at that path, ask the user to allow the replacement or name another path.
  4. Write the Report to the path.
- Constraints: You MUST NOT replace a file without the user's yes.
- Post: `test -s <path>` exits 0. The Report holds no secret and no personal data.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. State the step ID and the Post that failed.
2. Do not try another approach.
3. Wait for the user.

## DONE
State: the path of the saved Report, the Reader, the Shape (say so if you picked it), `part`.

## Credits

Distilled from Anthropic's [`stakeholder-update`](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/skills/stakeholder-update/SKILL.md) (Apache-2.0: audience formats, status framework, risk communication) and rampstack's [`stakeholder-communication`](https://github.com/rampstackco/claude-skills/blob/main/skills/stakeholder-communication/SKILL.md) (MIT: the five questions, inverted pyramid, cutting rules, failure patterns).
