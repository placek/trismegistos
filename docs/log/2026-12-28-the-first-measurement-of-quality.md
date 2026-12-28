---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — the first measurement of quality, and the cap that faked a failure

Phase F. Nothing in this stack had ever asked whether the local model is good enough to be
the orchestrator; `make quality` asks the narrower question it can answer without judgement:
**given a small self-contained task, does the model write code that passes a test it never
saw?**

## The harness

Nine easy tasks and five hard ones, each a prompt plus a hidden test. Every run goes through
the production path — the shim, so the real sampler, the real CJK ban and the real effort
dial — the answer's code block is extracted, the test is appended, and the result runs in
the sandbox image with `--network=none` as uid 1000. Pass is the test exiting 0: a
deterministic gate, no model-as-judge anywhere. Three runs a task, because the sampler is at
temperature 1.0 and one answer is a sample rather than a verdict.

The last task is a **negative control** whose test correct code cannot pass. It was proven
to fail (0/3, with the test's own assertion as the reason) before any result was read.

## The baseline

| tier | result |
|---|---|
| easy (8 tasks: merge, roman, balanced, flatten, kv, base62, chunks, dedupe) | **24/24, 100%** |
| hard (semver, lru, expr, isoweek, nomutate) | **13/15, 87%** |
| negative control | 0/3, as required |

The one real failure is `hard-isoweek`: 1 of 3, the other two wrong by `AssertionError` on
ISO week numbers computed without `datetime`. Answers on that task take 197-266 s. Every
other hard task passes 3/3.

## The cap that faked a failure

The hard tier first reported **8/15 (53%)**, with six of its seven failures being *an empty
answer* — no code at all, 50-58 s each. That looked like the failure mode this stack had
seen once before (108 s of reasoning, zero characters of answer) and it was written up as
"the dominant failure mode of this model is silence, not error".

It was not. It was `max_tokens`, set to 1,600 in the harness:

| cap | hard-semver | time → tokens |
|---|---|---|
| 1,600 | 0/3 empty | 56 s ≈ 1,900 — cut at the cap |
| 4,000 | 0/2 empty | 142 s ≈ 4,800 — cut at the cap |
| 10,000 | 1/1 pass | 72 s ≈ 2,400 |
| 12,000 | 3/3 pass | 60-152 s, longest ≈ 5,100 |

The task needs up to ~5,100 tokens. Below that the reasoning is truncated mid-thought and
nothing comes out; above it, four of four answered. The intermediate conclusion — "not the
cap, because 4,000 failed too" — was drawn from two runs at a cap that was still too low.

**The default is now 12,000, and the number has a rule rather than a comfort behind it: the
harness's cap must sit above the preset's own `reasoning-budget` (8,192), or the harness is
measuring its own limit instead of the model.**

**And it never affected the live agent.** `profile/config.yaml` sets no `max_tokens` for the
main model, and in Hermes the parameter appears only on auxiliary paths and only when a
caller passes it. Every empty answer ever observed here — including the first one — came
from a request this investigation capped itself. The claim about silence is withdrawn.

## What this instrument can and cannot do

It can answer "does the model still write code that runs", repeatably, with a control that
fails. That is a regression gate for the model the way `make check` is one for the stack —
except that it takes 20-40 minutes and reports a rate, so it belongs in neither `check` nor
any hook.

It cannot yet rank one configuration against another. At 100% easy and 87% hard with a
single discriminating task, a quant or KV change would have to be enormous to show. For
**D5** (q8_0 at 115k against q4_0 at 128k) and **D8** (quant against context) the honest
instrument is KLD or perplexity against a held-out text — the measure upstream already
publishes (0.051265 for the plain IQ3_S at 512 tokens) and the one that does not depend on
how hard somebody's tasks happen to be.

## What is owed

- More tasks in the `hard-isoweek` band, if this harness is ever to rank configurations.
- KLD/perplexity, for the quant question it cannot answer.
- Nothing here touches planning, reviewing, gate-keeping, tool use or long context. It is
  the deterministic floor of quality, and it is the first floor this stack has had.
