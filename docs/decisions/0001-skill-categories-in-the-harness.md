---
title: Skill categories in the harness
type: decision
status: accepted
updated: 2026-12-11
tags: [skills, harness, approval]
---

# 0001 Skill categories in the harness

Every skill is a **rule**, a **procedure** or an **orchestrator**; the shape decides who
starts it. Rules bind always but load on demand, procedures start themselves, and an
orchestrator reaches the human-approval gate before it can load.

## Context

`skills/` had grown to 35 skills with no stated shape. Three symptoms: the same rule lived
in two files, two skills were entry points to one procedure, and nothing in the harness
distinguished "load this reference" from "start a run that will spend an hour and write to
git". The agent learned which skill to use from six sentences in `profile/config.yaml` —
a file Hermes rewrites on its own, which detaches it from this checkout.

Three facts about the harness shaped what was possible:

- `skills.auto_load` injects a skill's full text into every session, and Hermes' own name
  for that channel is **rules** (`--ignore-rules` disables exactly it).
- Nothing gates loading a skill. Hermes reads `name`, `description`, `metadata.hermes`,
  `platforms`, `optional` and `disabled` from frontmatter and ignores
  `disable-model-invocation`; `skills.write_approval` governs writing a skill, not using one.
- A plugin `pre_tool_call` hook can block or redirect any model-issued tool call, and
  `tools.approval.request_tool_approval` routes it to the same human gate that guards
  dangerous shell commands — "so the LLM cannot skip it". A slash command the human types
  does not pass through that hook: `agent/skill_commands.py` calls `skill_view` as a
  function, not as a tool.

## Decision

1. **A rule binds always, but enters context when its act arrives.** A thirteenth rule
   skill, `method`, carries the index *act -> rule* and joins `auto_load` beside `verify`
   and `delegate`; the other rules load through that index. The six skill-selection
   sentences move out of `profile/config.yaml`, which keeps one pointer line.
2. **The orchestrator gate is a `pre_tool_call` hook**, not prose and not a tool the
   orchestrator calls. The hook recognises an orchestrator by its tag, states in prose what
   the skill will do, and calls `request_tool_approval`. The human types `/ship` and it
   starts; the model reaching for `skill_view("ship")` asks first.
3. **The category lives in `metadata.hermes.tags`** as its one home (`rule`, `procedure`,
   `orchestrator`). The hook, `skills/README.md` and `make test` read it; a tag that
   disagrees with the README fails the suite.
4. **One yes covers the tree the orchestrator announced.** The hook passes a nested
   orchestrator when its parent was approved earlier in the session and the parent's own
   body names it, so `ship` -> `implement` -> `review` asks once while `deepen` after
   `ship` asks again. Edges derive from git-tracked skill bodies only.
5. **The gate carries closed questions; the conversation carries the rest.** Through the
   gate: starting an orchestrator, an irreversible or destructive operation, a side effect
   outside the repo, an escalation. Prose first, always; `reason` is its one-line summary.
6. **Work records live under `docs/`**: decisions in `docs/decisions/`, tasks, features and
   epics in `docs/issues/` (moved from `.issues/`), with `docs/issues/` governed by the
   `issues` skill rather than by the front matter `docs` requires elsewhere.

## Alternatives considered

- **`auto_load` every rule skill.** Twelve rules are 63 KB, about 16k tokens, 12.5% of a
  128k window spent before any work. Rejected for the index.
- **Prose, or a tool the orchestrator calls.** Both depend on the model choosing to ask,
  which is the behaviour the gate exists to stop being optional.
- **Orchestrator list in the plugin's settings.** A second home for the category; it
  drifts the first time a skill is added.
- **A session memo instead of parent coverage.** One yes would open every orchestrator for
  the session, so `deepen` could start silently after `ship` was approved.
- **A shared `rule_key` for all orchestrators.** Works only if the human picks `session`
  rather than `once` at the prompt.
- **Keeping tasks in `.issues/` at the repo root.** Rejected: one tree for everything written about the
  work, with `docs/` as its root.

## Consequences

- `auto_load` grows to roughly 10 KB (~2.5k tokens) per session: `verify`, `delegate`,
  `method`.
- An orchestrator cannot start where no human can answer: a non-interactive, non-gateway
  context fails closed by design. `[a]lways` at the prompt is the way to pre-approve one.
- Three consecutive denials in a session trip the gate's hard stop, so the gate must not be
  used for open questions.
- Every new skill needs a tag and a row in `skills/README.md`, both enforced by the suite.
- Two skills were retired as duplicate entry points: `grill-me` (an alias of `grilling`)
  and `grill-docs` (a router over `grill` + `domain`).
- Skills carry one-word names (two at most), so `/browser` and `/handoff` being Hermes'
  built-ins is why `headless` and `handover` read as they do.
