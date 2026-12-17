---
title: A registered tool is not a tool the session has
type: finding
status: confirmed
updated: 2026-12-16
tags: [toolsets, plugins, coding-context, telegram, gateway]
---

# A registered tool is not a tool the session has

Every plugin in this repo registers into the `coding` toolset, and `make check` asserts
that. It is the wrong question: a session's tool list comes from `platform_toolsets` for
its **surface**, and `coding` is not in any default. Measured on 2026-12-16, before
`platform_toolsets` was declared:

| surface | toolsets resolved | tools | `escalate` / `claude_task` |
|---|---|---|---|
| `cli` started in a code workspace | `coding` + MCP (the focus posture) | 30 | yes |
| `cli` started anywhere else | the `hermes-cli` composite, 16 sets | 27 | **no** |
| `telegram` | the same composite | 27 | **no, ever** |
| `local`, `desktop` | `hermes-local` / `hermes-desktop` | **0** | no |

## Why

`agent/coding_context.py` is the only route to `coding`, and it opens on two conditions at
once (`_detect_profile`):

- the surface is in `INTERACTIVE_CODING_PLATFORMS = {"cli", "tui", "acp", "desktop", ""}`
  — **`telegram` is not**, so a chat session never enters the coding posture whatever its
  cwd;
- and the cwd is a code workspace: a project marker (`pyproject.toml`, `package.json`, …)
  or a git repo that holds code. A repo rooted at `$HOME` is explicitly not a signal.

So the same agent had the tools in a TUI started inside the repo and not in one started
from `$HOME`, and never on Telegram. Nothing reports the difference: the plugin loads, the
tools register, `make check` is green, and the model simply does not see them. It reports
that as "this environment has no path to Claude Code", which is accurate and reads like a
design decision.

## What was done

`profile/config.yaml` declares `platform_toolsets` for `cli`, `telegram`, `local` and
`desktop`: the sixteen the default composite already gave, **plus** `coding`. Additive on
purpose — `coding` on its own lacks `web_research`, `cronjob_manage`, `text_to_speech`,
`image_generate` and `computer_use`, so declaring it alone would have taken the research
tool away from an agent whose own rules prefer it.

`check_default_session` in `scripts/check.py` now asks the session rather than the
registry, on every declared surface, and fails on a surface with zero tools. Verified
against the pre-change config: `cli` missing all seven of this repo's tools, `local` at
zero.

## The second layer: in the session is not callable

Being in the session's tool list is still not enough. Hermes defers every **MCP and plugin**
tool behind three bridge tools — `tool_search`, `tool_describe`, `tool_call` — and the
bridge activates on the first deferrable tool (`tools/deferral.py`:
`is_deferrable_tool_name` defers any toolset outside the client surfaces;
`should_activate` returns True as soon as one exists). `defer` in the config only ADDS
names; it cannot exempt a plugin tool.

Measured on the live model: given the exact schema it needed, the 27B spent a whole turn
budget alternating `tool_search` with "I MUST use `tool_call` now", the repetition
guardrail blocking each retry, and never issued the call. A model that cannot drive the
bridge has no tools behind it — including `web_research`, which the profile's own rules
tell it to prefer.

`tools.tool_search.enabled: "off"` is the only lever, and it is now set. The cost is every
schema in the prompt instead of a searchable catalog: about 35 here, which a 128k context
holds comfortably. `make check` fails if the bridge is ever turned back on while this
repo's tools are deferrable.

## What is still true

`focus` still collapses an interactive session in a code workspace to `coding` + MCP. That
session therefore has `claude_task` but **no `web_research`**, while a Telegram session has
both. Changing it means moving `agent.coding_context` off `focus`, which also changes the
system prompt and the skill-category demotion — not done, and worth deciding on its own.
