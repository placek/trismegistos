---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — what a turn pays before it starts

Phase B of the optimisation plan: the prompt. Decoding is measured, the path around the
model is gated, and neither said anything about what every turn carries into the slot
before a token is generated.

## The instrument

`make prompt-cost` (`scripts/prompt_cost.py`), built on two endpoints of the pinned
llama.cpp so the numbers are the model's own tokenizer over the model's own chat template
rather than an estimate: `/apply-template` renders messages plus tool schemas exactly as a
request would, `/tokenize` counts the result. Every part is measured by **subtraction
against the same baseline**, one variable at a time, because the template is free to lay a
part out differently depending on what else is in the prompt. The tool definitions come
from Hermes' own resolution (`tools.schemas.get_tool_definitions` over the surface's
toolsets), not from re-reading a config key.

`SURFACE=cli` adds the per-tool table. What it does not measure, and says so: the rest of
Hermes' system prompt, which needs a live agent to build.

## What this repo puts in front of a turn

| part | tokens |
|---|---|
| baseline (one `hi`, no tools, no system) | 53 |
| the skill index (one name and description per skill) | 1,447 |
| `profile/SOUL.md` | 2,382 |
| **the 42 tool schemas** | **16,651** |

**81% of it is tool schemas**, identical on all four declared surfaces (cli, desktop, local,
telegram). The pre-registered rule for this phase was that schemas over 40% of the prompt
mean every tool must justify its surface; this is twice that bar.

The eight most expensive, of 42: `computer_use` 1,655, `session_search` 1,240,
`diurnus_note` 1,158, `manage_connections` 1,153, `skill_manage` 1,123, `browser_exec` 953,
`execute_code` 942, `terminal` 830. The cheapest sit near 280.

## What it costs in time, which is not what it costs in tokens

| | prompt tokens | prefill |
|---|---|---|
| 42 tools, prefix not in the slot | 16,704 | **12.0 s** |
| no tools, prefix not in the slot | 53 | 0.47 s |
| 42 tools, prefix already cached | 4 | 0.15 s |
| no tools, prefix already cached | 4 | 0.14 s |

So the schemas cost **~11.5 s once per prefix**, and nothing at all on a turn whose prefix
is still in the slot. That makes the real question not "how many tokens" but **how often
the prefix goes cold** — a new session, an eviction, a compaction, or any edit to the tool
block. With `parallel = 1` a second session evicts the first (known-limits), so switching
between two conversations pays 12 s each way.

The other half of the cost is not time at all: 16.7k tokens is 13% of the 131k window,
occupied on every turn whether or not the prefix was cached.

## What was learned

**A token count is not a latency.** The instrument that answers "what is in the prompt"
and the one that answers "what does the prompt cost" are different measurements, and the
second one depends on the cache. Reporting 16,651 tokens as if it were a per-turn tax would
have been wrong by the whole width of the prompt cache.

**The decision this opens is not mine.** Which tools earn their place on which surface is a
judgement about what the agent is for. What the measurement contributes is the price list
and one suspicion worth testing rather than asserting: several of the most expensive tools
may not be usable on this box at all — `computer_use`, `browser_exec`, `browser_vault` and
`manage_connections` against a sandbox with no browser and no docker socket, and
`web_search`/`web_extract` against a profile whose rules tell the agent to prefer
`web_research`. Each would need its own check before anything is dropped.

## What is owed

- Whether those tools work here at all. Dropping a tool that works is a capability lost;
  keeping one that cannot work is 1,655 tokens of nothing.
- Hermes' own share of the system prompt, which this does not reach.
- The same measurement for the named profiles. `buddy` was measured once at 73% schemas on
  five tools; it has never been measured with this instrument.
