---
type: log
status: done
updated: 2026-12-23
---

# 2026-12-23 — phase A: the ban that costs four and a half seconds a turn

First run under the new `measure` skill: re-measure `spec-draft-n-max`, whose October
optimum went stale when the sampler moved (min-p 0.05, 12-21) and the CJK ban arrived
(12-23), and measure what that ban costs. Both decision rules were written before the
first run; the pre-registration is quoted in `## What was pre-registered` below.

## The rig

A second, hand-run shim with `EFFORT=xhigh` fixed — the README's A/B instrument — on a
spare port, pointing at the live router. The live shims were never touched, so no session
lost its dial, and the no-ban arm pointed `LOGIT_BIAS_DIR` at an empty directory rather
than moving `biases/`. Box idle at the start (load 0.17, GPU 2%), display on this card,
one prompt (`effort/bench.py`'s own), `max_tokens=512`, warm-up run discarded after every
router restart.

## D1 — `spec-draft-n-max`: keep 2, but it is no longer a separated optimum

| arm | decode median | spread | draft acceptance (median) | mean accepted len |
|---|---|---|---|---|
| 1 | 30.78 tok/s | 0.95 | 0.883 | 1.89 |
| **2 (kept)** | **34.10 tok/s** | 2.47 | 0.840 | 2.68 |
| 3 | 34.25 tok/s | 0.89 | 0.733 | 3.20 |
| 4 | 33.10 tok/s | 6.75 | 0.635 | 3.54 |

Arm 2 was measured twice: 37.60 tok/s on the router that had been up for hours, 34.10 on
the protocol-identical re-measure after a restart. **That 3.5 tok/s drift on one unchanged
configuration is larger than every difference between arms 2, 3 and 4.** The ruling is the
pre-registered one — no challenger cleared arm 2 by 1.5 tok/s, so 2 stays — but it stays
because nothing beat it, not because it was shown to be best.

What *did* reproduce is the mechanism. Acceptance decays monotonically with depth
(0.883 → 0.840 → 0.733 → 0.635) and mean accepted length rises (1.89 → 3.54), with the
per-arm ranges disjoint between depths. October measured 0.82 / 0.76 / 0.68 at depths
2 / 3 / 4; today 0.840 / 0.733 / 0.635. **The right instrument for this decision is the
acceptance line in the router's own log, not end-to-end tok/s** — it separates the arms
that the rate cannot.

## D2 — the CJK ban costs 4.4-4.8 s on every request, and it is not the sampling

Eight interleaved pairs, ban against no ban, same router, alternating to cancel drift:
decode was flat (deltas −1.28 to +2.25 tok/s, mixed signs) while **wall-clock throughput
differed in all 8 of 8 pairs**, by 6.5-9.5 tok/s. Splitting wall against the server's own
`prompt_ms + predicted_ms` says where it goes:

| path | outside generation |
|---|---|
| router direct | 0.05 s |
| shim, no ban | 0.05 s |
| **shim, 65,932-entry ban** | **4.39-4.81 s** |

Generation itself is identical across all three. The shim is not the cost: merging the
table into a request body and serialising 1,026 KiB of JSON takes **5 ms**, and parsing it
back **9 ms**. The 4.4 s is inside llama.cpp, per request, and it does not scale with the
number of tokens generated — so the shorter the answer, the worse the ratio.

And it is not linear in entries:

| entries | outside generation |
|---|---|
| 0 | 0.05 s |
| 1,000 | 0.05 s |
| 10,000 | 0.12-0.13 s |
| 65,932 | 4.39-4.47 s |

Ten thousand entries cost 0.13 s; six and a half times more cost thirty-four times that.
Something superlinear starts between those two sizes.

**All three live shims pay it**, measured through each: auto 4.77 s, fixed-low 4.64 s,
no-think 4.63 s. The robot is the worst case — a profile designed around latency, whose
answers are spoken aloud, pays 4.6 s of overhead for an answer of about 13 tokens.

**Ruling, as pre-registered:** cost ≥5% ⇒ build a narrower list, and adopt it only if
`make cjk-check` finds zero CJK across its 40 prompts. The budget is now known: a few
thousand entries are free, ten thousand cost 0.13 s.

## What was pre-registered

- D1 metric: `timings.predicted_per_second`, median of 3. Threshold: adopt another depth
  only at **≥1.5 tok/s** over arm 2 — the size of October's 2-vs-3 gap. Guardrail:
  `make check` green, no HTTP error, finish reason unchanged.
- D2 metric: decode tok/s and tokens/wall, median of 3. Threshold: **<5%** of median
  decode ⇒ keep the full table; ≥5% ⇒ narrower list gated on `make cjk-check`.
- Instrument audit: the path must contain the shim, because the shim injects the ban; and
  arm 4 must come out clearly worse than arm 2, or the instrument is the finding.

## Deviations from the plan

- **The negative control passed only against the warm reading.** Arm 4 was clearly worse
  than arm 2's 37.60 (disjoint ranges) but not against the protocol-identical 34.10. Read
  strictly, the rate instrument failed its own control at the resolution D1 needed, which
  is why the acceptance line above carries the mechanism half of the answer.
- **The threshold turned out to be inside the spread.** 1.5 tok/s was taken from October;
  today's spread is 0.89-6.75. It is recorded rather than revised, and the consequence is
  stated: this instrument cannot resolve 1.5 tok/s on this workload.
- **Three things were added that nobody pre-registered**: a re-measure of arm 2 after a
  restart (which found the drift), the interleaved paired design for D2 (which is what
  made an 8-of-8 signal readable at all), and the table-size sweep (which turned "the ban
  is expensive" into "the ban is expensive above ten thousand entries").

## What is owed

- The narrower table, and the criterion for which CJK tokens it keeps. Until then every
  turn on this box pays ~4.6 s.
- `make cjk-check` has not been run at all; it is the gate the narrower list must pass,
  and at 40 prompts it currently pays the 4.6 s forty times over.
- Nothing measured quality. The sampler, the ban and the draft depth were all judged on
  speed alone.
