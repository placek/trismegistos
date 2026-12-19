---
name: perf
description: "Performance work: baseline before code, budget from the spec, one change per measurement. Use when the goal is latency, throughput or memory."
metadata:
  hermes:
    tags: [rule]
---

# Perf

A perf ticket is a measurement problem, not a coding problem. The loop is
baseline → budget → one change, one measurement, and a ticket is green only
when its numbers prove it.

## The four rules

1. **Baseline first, before any code change.** A measurement command with a
   named workload — fixed input size, fixed iterations, fixed machine state —
   run and recorded. A perf ticket with no baseline cannot be accepted, and
   cannot be green.
2. **The budget comes from the spec, not from the code.** "Under 200 ms at p95
   for a 10k-row table" is a number the user agreed at the spec gate. Baseline
   and budget are two numbers; the gap between them is the whole job. If the
   spec has no budget, that is a plan defect to raise, not a number to invent.
3. **One change, one measurement.** Each optimization is a commit with its own
   before/after numbers under the same workload. A change whose result is flat
   or inside noise is reverted: a perf diff that cannot show its gain is not a
   perf diff.
4. **Every line traces to a measurement.** Nothing is added because it is
   "faster in theory". An index, a cache, a batch: in because a number says so,
   out when a number says it does not pay.

## In the pipeline

`perf` is the inner loop for perf-scoped tickets, exactly as `tdd` is the inner
loop for behaviour tickets: red is the baseline red against the budget; green
is the measurement passing it. Refactoring a hot path for style is a `refactor`
session, not this one.

**Perf work or a diagnosis?** The question is whether the cause is known.

- **A budget to reach** — the spec names a number, the gap to it is the job:
  this skill, from the baseline on.
- **A regression** — it was fast, it is not, and nothing says why: that is a bug
  with a number for a symptom. `diagnose` owns it, with its measurement
  as the red loop, until the cause is named. Then a budgeted ticket brings the
  work back here.

## Report shape

The ticket's evidence is two tables the user can read without the session:
the baseline (workload, numbers), and the final state (same workload, numbers,
budget). A perf ticket marked `done` without both tables is not done.
