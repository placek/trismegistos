---
title: Documentation index
type: index
status: current
updated: 2026-12-15
tags: [index]
---
Start here. One line per doc, grouped by folder.

This tree is young: it holds the decisions and the work plan for the skill
system, and nothing else yet. Adopting the full layout the `docs` skill
prescribes (`state/`, `log/`, `findings/`, `runbooks/`) is itself a planned
task — [adopt the docs layout](issues/adopt-docs-layout.md).

## How to find things

- Why we chose X -> `decisions/`
- What we learned about a dependency -> `findings/`
- What is planned, in progress or rejected -> `issues/`
- Search: `grep -ril "keyword" docs/`
- Which commit introduced a doc: `git log --diff-filter=A -- <path>`

## Decisions

- [0001 Skill categories in the harness](decisions/0001-skill-categories-in-the-harness.md) - accepted - the three shapes, how each one starts, and where the rules live
- [0002 The scratch workspace](decisions/0002-the-scratch-workspace.md) - accepted - one session-scoped root for everything temporary, swept one generation
- [0003 Claude Code as a worker](decisions/0003-claude-code-as-a-worker.md) - accepted - the subscription runs the work, Hermes stays the harness, one skill tree in capability language
- [0004 The terminal runs on the host](decisions/0004-the-terminal-runs-on-the-host.md) - superseded by 0005 - the docker sandbox showed one tree and hid the rest
- [0005 The sandbox, with named exceptions](decisions/0005-the-sandbox-with-named-exceptions.md) - accepted - the fault was the mount list, not the boundary: seven exceptions in, the docker socket out
- [0006 A profile per role, and two boards](decisions/0006-a-profile-per-role-and-two-boards.md) - accepted - orchestrator, heavy, mail and calendar as separate profiles coordinating through the kanban; mail never reaches a remote model

## Findings

- [Sterowanie Hermes Desktop ze skryptu](findings/hermes-desktop-control-surfaces.md) - current - trzy rozlaczne powierzchnie (RPC bramki, deep link, klawiatura) i `hermesctl`, ktory na nich stoi

## Issues

Work items live in `docs/issues/`, governed by the `issues` skill: plain
`Status:` lines rather than front matter, so `grep` finds work. Individual
tickets are not indexed here.

- [skill-harness/](issues/skill-harness/spec.md) - feature - wiring the three categories into the running agent
- [adopt-docs-layout](issues/adopt-docs-layout.md) - task - bring this repo under the `docs` skill in full
- [kanban/](issues/kanban/01-rejoin-the-ledger-to-cards.md) - enhancement - the outcome ledger joins on `turn_key` and a card has no turn; rejoin it
