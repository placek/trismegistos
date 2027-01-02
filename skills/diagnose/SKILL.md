---
name: diagnose
description: "Use when something is broken, throwing, failing, or slow: the diagnosis loop for hard bugs and regressions."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Diagnose

Numbered steps; `method` holds the defaults. S1 to S6 are here. S7 to S11 (hypotheses, probes, regression test, fix, clean-up) are in [`AFTER-THE-LOOP.md`](AFTER-THE-LOOP.md).

- "Symptom": the failure the user described: the exact error message, wrong output or slow timing.
- "Loop": one command that checks for the Symptom. A run is Red (non-zero exit) when the Symptom occurs, and Green (exit 0) when it does not.
- "Count": `bash scripts/loop-runs.sh 3 <Loop>`, which prints `runs= red= green= slowest_seconds=`. Both Red and Green runs mean a flaky bug: from then on, a Count has 10 runs.
- "Tight": the Loop is all four:
  - Red-capable: it drives the bug's code path and asserts the Symptom, so it is Red on this bug and Green after the fix. "Runs without an error" is not enough.
  - Deterministic: a Count is all Red or all Green. For a flaky bug, at least 5 of 10 runs are Red.
  - Fast: one run takes under 60 seconds.
  - Agent-runnable: you run it unattended. A human takes part only through `scripts/hitl-loop.template.sh`.

In every step:
- Redact each command, output and artifact before you show it (`security`, Redact rule). From a captured artifact, quote only the lines that carry the signal: a HAR file holds auth headers and cookies.
- MUST NOT read code to form a hypothesis before the Loop is Tight. The one exception is the CI run in S6.
- MUST NOT skip a step. Exception: S7 to S10, after you write the step ID and the reason to the user.

### S1. Record the Symptom
1. Read `CONTEXT.md`, if it exists, and each ADR that covers the area of the failure.
2. Write the Symptom.
- Post: The Symptom is written.

### S2. Build the Loop (phase 1)
1. Take the first way in [`LOOPS.md`](LOOPS.md) that can reach the bug.
2. Write the Loop as one command: a script path, a test invocation or a curl.
3. Run it once, and show the invocation and its output.
- Post: The Loop ran, and its output is shown.
- Next: No way in `LOOPS.md` gives a Loop → S6.

### S3. Tighten the Loop (phase 1)
1. Do a Count.
2. If the Loop is not Tight, apply one technique from "Tighten the Loop" in `LOOPS.md`, then Count again.
- Post: The Loop is Tight.
- Next: The Loop is not Tight after 5 techniques → S6.

### S4. Reproduce (phase 2)
1. Do a Count.
2. Compare the failure of a Red run with the Symptom. A different failure nearby is the wrong bug.
3. Record the exact output of one Red run: error message, wrong output or timing.
- Post: All 3 runs are Red, or 5 of 10 for a flaky bug. The failure is the Symptom, and its output is recorded.
- Next: Post is false → S2.

### S5. Minimise (phase 2)
1. Keep a copy of the Loop with its original scenario.
2. List the elements of the scenario: inputs, callers, config, data, steps.
3. Remove one element, and only one, then run the Loop.
4. If the run is Green, restore the element.
5. Repeat sub-steps 3 and 4 once for each listed element.
- Post: Each element that is left made the Loop Green when it alone was removed.
- Next: S7.

### S6. Ask for what a Loop needs
1. Tell the user that you cannot build a Loop, and list each way you tried.
2. If the Symptom shows only in a CI run you cannot run locally, apply "A CI run" in `LOOPS.md`.
3. Ask the user for one of these, then wait:
   - access to an environment that reproduces the Symptom
   - a redacted captured artifact: HAR file, log dump, core dump, or screen recording with timestamps
   - permission to add temporary production instrumentation
- MUST NOT go to S7 or apply a fix without a Loop.
- Post: The user gave one of the three.
- Next: S2.

## DONE
Report: the Symptom, the Loop, the confirmed hypothesis, the fix, the regression test or the "no correct seam" finding, each skipped step with its reason. After a hand-over to `perf` (S8), report the ones that exist.
