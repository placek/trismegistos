---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — the gate that would have caught it, and two others

Three instruments, all of them owed by the measurement that found a logit_bias shape
costing 4.4-4.8 s a turn while every check in this stack stayed green.

## What changed

- `scripts/check.py` — `make check` now times the shim: wall minus the server's own
  `prompt_ms + predicted_ms`, failing above `SHIM_OVERHEAD_S` (1.0 s, overridable through
  `TRISMEGISTOS_SHIM_OVERHEAD_S`). Measured twice per run, and the second one is the number.
- `effort/bench.py` — prints the same subtraction on every line (`0.25 s outside`).
- `scripts/cjk_check.py` — a code prompt that answers without code is retried (`--retries`,
  default 2) before it is called a problem; one that needed a second go is reported as
  flaky with a `~` and does not fail the run. A CJK hit is never retried.
- `effort/server.py` — `warm_judge()` builds Laya in a background thread at startup, in
  `auto` mode only.

## The numbers

| | before | after |
|---|---|---|
| first request after a restart, auto shim | 8.4 s outside generation | **0.16 s** (judge warm in 5.6 s at startup) |
| the gate's own bar | nothing measured it | 1.0 s, failing at 0.01 s on demand |
| a codeless code answer | fails the whole run | retried, reported flaky, run passes |

The bar is 1.0 s rather than the measured 0.16 because the auto shim asks Laya per request,
which is 0.19-0.46 s of it. The two fixed shims have no judge and sit at 0.08-0.11 s.

## What was learned

**A gate that cannot fail cannot pass.** The overhead check was run against a threshold of
0.01 s before it was trusted at 1.0: it failed, and named the logit_bias shape as the first
suspect, which is what the message exists to do. The threshold is an environment variable
for exactly that reason.

**A gate that goes red at random stops being read.** Both changes here are shaped by it.
`cjk_check` asked each prompt once at temperature 1.0 and failed the run on one miss; the
overhead gate would have gone red after every restart if it blamed a turn for a cold judge.
Retry, and measure the second one.

**The costs that hide are the ones with no wrong answer.** Four seconds of request
overhead, five of model load: nothing refuses, nothing logs, every answer is correct. The
subtraction that separates "the model is slow" from "the path around the model is slow" is
one line of arithmetic, and it is now in two instruments and one gate.

## What is owed

- Phase B (what a turn's prompt costs: 47 tool schemas and the skill descriptions),
  C (the display on the iGPU, and the VRAM warning it would clear), E (the effort
  threshold, still uncalibrated), F (a quality harness, and only then the quant question).
- Nothing here measures quality. A turn that spends its whole budget reasoning and returns
  nothing — 108 s, 10,079 characters of reasoning, zero of answer — is still possible, and
  it is the strongest argument for E.
