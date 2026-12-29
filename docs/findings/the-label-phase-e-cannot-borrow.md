---
title: The label phase E cannot borrow from the journal
type: finding
status: confirmed
updated: 2026-12-29
tags: [effort, measurement, calibration, ledger]
---

# The label phase E cannot borrow from the journal

`HARD_THRESHOLD` cannot be calibrated because nothing says whether a turn needed the effort
it got: the outcome ledger is empty and the shim's log carries a hash of the turn rather than
its text. Before asking for the operator's session store, there was a cheaper idea worth
testing — **use the work a turn actually took as its label**. Every request of a turn logs the
same turn key, so requests-per-turn is already in the journal, free and private.

**Pre-registered rule.** Adopt a threshold only if the median requests-per-turn on either side
of it differs by **≥2×** and the split is monotone across P(hard) buckets.

## It is not a label. It may be the opposite of one

414 turns, 4,600 requests, median 3 requests a turn, maximum 267.

| P(hard) | turns | requests/turn: median | mean | p90 |
|---|---|---|---|---|
| 0.30–0.35 | 1 | 5.0 | 5.0 | 5 |
| 0.35–0.40 | 8 | 2.0 | 4.9 | 6 |
| 0.40–0.45 | 34 | 4.0 | 4.8 | 7 |
| 0.45–0.50 | 94 | 3.0 | 8.5 | 12 |
| 0.50–0.55 | 71 | 3.0 | 5.9 | 13 |
| 0.55–0.60 | 75 | 3.0 | **24.4** | 39 |
| 0.60–0.65 | 115 | **1.0** | 11.8 | 35 |
| 0.65–0.70 | 19 | **1.0** | 1.4 | 3 |

At every candidate threshold the ratio runs the wrong way: at 0.50 it is 1.00×, at 0.55 and
0.60 it is **0.33×** — the turns judged harder took *fewer* rounds. The pre-registered rule
is not met by any candidate, and not nearly.

**Why it is backwards is the useful part.** Requests-per-turn counts tool-call rounds, and a
genuinely hard turn is often the one the model thinks about and answers in a single pass with
no tools at all, while "run the tests and fix what breaks" is trivial and takes fifteen
rounds. The proxy measures iteration, not difficulty, and on this workload the two are
anti-correlated.

The means say something the medians hide: the 0.55–0.60 bucket averages 24.4 requests against
a median of 3, and p90 of 39. The high-P buckets hold both the one-request turns and the
monsters, which is another way of saying this axis does not separate them.

## What is actually required

- **An outcome per turn.** `record_outcome` exists, is registered into the `coding` toolset,
  and joins on the same turn key the shim logs — the design is complete and the ledger is
  empty, because nothing calls it. `method`'s definition of done already says a checkable
  task has its `record_outcome` row; the rule is written and not followed. **Until it is,
  there is no threshold to calibrate, and no proxy in the journal will stand in for it.**
- Failing that, a hand-labelled sample, which needs the turn text and therefore the
  operator's own session store — the thing this attempt existed to avoid.

## What this closes

The cheap shortcut. It was worth one measurement and it is now refuted rather than lingering
as a plausible idea somebody tries again in three months.
