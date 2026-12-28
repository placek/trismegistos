---
title: How often a turn actually pays for its prompt
type: finding
status: confirmed
updated: 2026-12-28
tags: [prompt-cost, prefill, measurement, context]
---

# How often a turn actually pays for its prompt

[What a turn pays before it starts](../log/2026-12-28-what-a-turn-pays-before-it-starts.md)
measured the prompt at 16,651 tokens of tool schema and 12.0 s of prefill on a cold prefix,
and said the real question was **how often the prefix goes cold**. The router's own log
answers it: every request leaves a `prompt eval time = X ms / N tokens` line, so the
distribution is already recorded and needed no new instrument.

## 792 prompt evaluations, 2026-12-21 to 2026-12-28

| prompt tokens | events | share |
|---|---|---|
| under 100 — a cached continuation | 443 | **56%** |
| 100 – 2k | 205 | 26% |
| 2k – 10k | 44 | 6% |
| 10k – 20k | 32 | 4% |
| over 20k | 68 | **9%** |

**The prefix cache does most of the work.** More than half of all requests re-prefill fewer
than a hundred tokens, which is the tool-schema block being reused rather than rebuilt. The
12-second figure is real and it is paid on fewer than one request in ten.

**A session reached 99,862 tokens** — 76% of the 131k window. Context pressure at the top
end is not hypothetical; the largest prompts in this week are three quarters of the slot.

## What this cannot say

The router serves one preset to every caller, so a line in its log carries no profile and no
surface. The cluster of events around 11.4k tokens cannot be attributed: too small to be a
default-profile session start with its full schema block, so most likely the robot or a
fixed-effort profile with its 21 tools, or an auxiliary task — but that is inference, not
measurement.

Attributing a prompt to a surface needs instrumentation on Hermes' side of the shim, which
is upstream code. **So the gap the prompt-cost log named — Hermes' own share of the system
prompt — stays open, and now with a precise reason rather than a shrug.**

## What it changes

The earlier reading, that switching between two sessions pays 12 s each way, stands as an
upper bound rather than a typical cost: with `parallel = 1` an eviction does force a full
re-prefill, and the log says that outcome is the minority of requests. Cutting the schema
block was still worth 2,618 tokens of permanently occupied context — which the cache does
not help with at all — but it buys prefill time only on the one request in ten that pays it.
