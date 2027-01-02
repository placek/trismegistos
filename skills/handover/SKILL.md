---
name: handover
description: "Use when compacting a conversation into a handoff document for another agent to pick up."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Handover

Write a handoff document summarising the current conversation so a fresh agent can continue the work. Save it into the scratch root (`scratch`), not the workspace, and give the next agent its absolute path.

Include a "suggested skills" section in the document, naming which skills the next agent should load with `skill_view`.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

Redact the document by the `security` skill's Redact rule (`skill_view`): secrets and personal data never reach it.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
