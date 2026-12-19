---
type: log
status: done
updated: 2026-12-17
---

# 2026-12-17 — the bridge the model could not cross

Second attempt at a real hand-off, second environment problem. The agent had the
tool and its schema, said so, and still could not call it: it alternated
`tool_search` with "I MUST use `tool_call` now" for a whole turn budget while
the repetition guardrail blocked each retry.

## Why

Hermes defers every MCP and plugin tool behind `tool_search` / `tool_describe` /
`tool_call`, and activates that bridge as soon as one deferrable tool exists.
Everything this repo ships was behind it — `claude_task`, `escalate`,
`graft_wire`, `record_outcome` — and so was `web_research`, which the profile's
own rules tell the agent to prefer. The mechanism and the measurement:
[../findings/toolsets-reach-a-session.md](../findings/toolsets-reach-a-session.md).

A 27B cannot drive a two-step call protocol reliably. A bridge it cannot cross is
a toolset it does not have.

## What changed

- `tools.tool_search.enabled: "off"` in `profile/config.yaml`. The only lever:
  `defer` adds names, it cannot exempt a plugin tool. The cost is every schema in
  the prompt rather than a searchable catalog — about 35, which this context
  holds.
- `check_default_session` fails if the bridge is on while any of this repo's
  tools is deferrable, so turning it back on cannot be a silent change.
- The running agent had meanwhile written its own lesson from the failed attempt
  into `skills/delegate/SKILL.md` — how to get `workdir` right from inside the
  sandbox. It pushed the file over the 6144-byte cap, so the text moved into
  `HANDOFF.md`, where reference material belongs, rather than being dropped.

## Verified

`make check` exits 0 and reports `tool_search bridge off: 7 plugin tool(s) stay
directly callable`; the bridge no longer activates for a def named `claude_task`
(`assemble_tool_defs` passes it through, `activated=False`); `make test` 302
passed, 1 skipped.

## Follow-ups

The hand-off has still never completed end to end. Three environment faults have
been removed in two days — the toolset, the binary, the bridge — and each was
found only by a live attempt, which is the argument for making the next one soon.

## Related

- [2026-12-16-the-tools-the-session-never-had.md](2026-12-16-the-tools-the-session-never-had.md)
- [2026-12-16-the-hand-off-that-could-not-find-claude.md](2026-12-16-the-hand-off-that-could-not-find-claude.md)
