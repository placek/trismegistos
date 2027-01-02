---
name: diagnose
description: "Use when something is broken, throwing, failing, or slow: the diagnosis loop for hard bugs and regressions."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Diagnose

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Definitions
- "Symptom": the failure the user described: the exact error message, wrong output or slow timing.
- "Loop": one command that checks for the Symptom. A "Red" run exits non-zero because the Symptom occurred. A "Green" run exits 0.
- "Flaky": a bug that one input triggers in some runs only. A Count with both Red and Green runs shows it.
- "Count": run `bash scripts/loop-runs.sh <runs> <Loop>`. It prints `runs= red= green= slowest_seconds=`.
- "Reproduction rate": the `red=` number of a Count of 10 runs.
- "Tight": the Loop is all four:
  - "Red-capable": it drives the bug's code path and asserts the Symptom, so it can be Red on this bug and Green after the fix. "Runs without an error" is not enough.
  - "Deterministic": a Count of 3 runs is all Red or all Green. For a Flaky bug: the Reproduction rate is 5 or more.
  - "Fast": one run takes under 60 seconds.
  - "Agent-runnable": you run it unattended. A human takes part only through `scripts/hitl-loop.template.sh`.
- "Hypothesis": a falsifiable statement of the cause, in the format in [`AFTER-THE-LOOP.md`](AFTER-THE-LOOP.md).
- "Show": write to the user, after redaction by the Redact rule of `security` (`skill_view`). From a captured artifact (a HAR file holds auth headers and cookies), quote only the lines that show the Symptom or a probe result.
- "Skip": go to a step's "Post is true" target without doing the step.

## Steps

S1 to S6 are below. S7 to S11 are in `AFTER-THE-LOOP.md`: S7 rank 3 to 5 Hypotheses and Show the list, S8 test one Hypothesis per run, S9 write the regression test by `tdd`, S10 apply the fix, S11 clean up.

In every step:
- You MUST NOT read code to form a Hypothesis before S3 Post is true. The one exception is in S6.
- You MUST NOT Skip a step. Exception: you MAY Skip S7, S8, S9 or S10 if you first write its ID and the reason to the user.

### S1. Record the Symptom
- Pre: The user reported a failure.
- Do:
  1. If `CONTEXT.md` exists, read it.
  2. Read each ADR that covers the area of the failure.
  3. Write the Symptom.
- Post: The Symptom is written.
- Next: Post is true → S2. Anything else → STOP.

### S2. Build the Loop (phase 1)
- Pre: S1 Post is true.
- Do:
  1. Take the first way in [`LOOPS.md`](LOOPS.md) that can reach the bug.
  2. Write the Loop as one command: a script path, a test invocation or a curl.
  3. Run the Loop once.
  4. Show the invocation and its output.
- Post: The Loop ran at least once, and sub-step 4 is done.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S3 |
  | No way in `LOOPS.md` gives a Loop | S6 |
  | Anything else | STOP |

### S3. Tighten the Loop (phase 1)
- Pre: S2 Post is true.
- Do:
  1. Count 3 runs. If the bug is Flaky, Count 10 runs.
  2. If the Loop is not Tight, apply one technique from "Tighten the Loop" in `LOOPS.md`.
  3. After each technique, do sub-step 1 again.
- Constraints: You MUST NOT do sub-step 2 more than 5 times.
- Post: The Loop is Tight.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S4 |
  | The Loop is not Tight after 5 techniques | S6 |
  | Anything else | STOP |

### S4. Reproduce (phase 2)
- Pre: S3 Post is true.
- Do:
  1. Count 3 runs. If the bug is Flaky, Count 10 runs.
  2. Compare the failure of a Red run with the Symptom.
  3. Record the exact output of one Red run: error message, wrong output or timing.
- Post: All 3 runs are Red, or the Reproduction rate is 5 or more. The failure is the Symptom. Its exact output is recorded.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S5 |
  | Post is false, and S2 has run fewer than 3 times | S2 |
  | Anything else | STOP |

### S5. Minimise (phase 2)
- Pre: S4 Post is true.
- Do:
  1. Keep a copy of the Loop with its original scenario.
  2. List the elements of the scenario: inputs, callers, config, data, steps.
  3. Remove one element.
  4. Run the Loop.
  5. If the run is Green, restore the element.
  6. Repeat sub-steps 3 to 5 once for each listed element.
- Constraints: You MUST NOT remove more than one element per run.
- Post: Each element that is left made the Loop Green when it alone was removed.
- Next: Post is true → S7. Anything else → STOP.

### S6. Ask for what a Loop needs
- Pre: S2 or S3 sent you here.
- Do:
  1. Tell the user that you cannot build a Loop.
  2. List each way that you tried.
  3. If the Symptom shows only in a CI run that you cannot run locally, apply "A CI run" in `LOOPS.md`.
  4. Ask the user for one of these:
     - access to an environment that reproduces the Symptom
     - a redacted captured artifact: HAR file, log dump, core dump, or screen recording with timestamps
     - permission to add temporary production instrumentation
  5. Wait for the user's answer.
- Constraints:
  - You MUST NOT go to S7 without a Loop.
  - You MUST NOT apply a fix in this step.
- Post: The user gave one of the three.
- Next: Post is true, and S6 has run fewer than 3 times → S2. Anything else → STOP.

## STOP
1. Show the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Show: the Symptom, the Loop, the confirmed Hypothesis, the fix, the regression test or the "no correct seam" finding, each Skipped step with its reason. After a hand-over to `perf` (S8), Show the ones that exist.
