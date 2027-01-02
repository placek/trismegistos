# Phases 3 to 6: hypothesise, instrument, fix, clean up

Reached from `diagnose` S5, once the Loop is Tight and Red and the scenario is minimised.
These are steps S7 to S11 of that skill, in the same format. Terms in capitals that are not
defined here, the Skip rule, STOP and DONE are in `SKILL.md`.

## Definitions
- "Hypothesis format": "If <X> is the cause, then <changing Y> will make the bug disappear / <changing Z> will make it worse." The part after "then" is the prediction. A statement with no prediction is not a Hypothesis.
- "Debug tag": one prefix for this run, in the form `[DEBUG-<4 hex digits>]`, for example `[DEBUG-a4f2]`. Every debug log line that you add starts with it, so one grep finds them all.
- "Budget work": a task to reach a number that the spec agreed. It is not a regression, and it belongs to `perf`, which draws that line in full. A regression is this skill's work: it was fast, it is not, and nothing says why.
- "Correct seam": a seam where a test exercises the real bug pattern as it occurs at the call site. A seam is not a Correct seam if its test cannot reproduce the callers or the chain that triggered the bug. Examples: a single-caller test when the bug needs several callers; a unit test that cannot replicate the chain. A regression test at such a seam gives false confidence.

## Steps

### S7. Rank the Hypotheses (phase 3)
- Pre: S5 Post is true, or S8 sent you here.
- Do:
  1. Write 3 to 5 Hypotheses, each in the Hypothesis format.
  2. Leave out each Hypothesis that S8 recorded as falsified.
  3. If a Hypothesis states no prediction, sharpen it or discard it.
  4. Rank the Hypotheses, the most likely cause first.
  5. Show the ranked list to the user.
  6. If a reply from the user re-ranks the list or rules a Hypothesis out, use the changed list.
- Constraints:
  - You MUST NOT test a Hypothesis before sub-step 5.
  - You MUST NOT wait for the user's reply. Go on with your own ranking.
- Post: The list that you Showed holds 3 to 5 ranked Hypotheses, and each one states a prediction.
- Next: Post is true → S8. Anything else → STOP.

### S8. Test the Hypotheses (phase 4)
- Pre: S7 sent you here.
- Do:
  1. If the Symptom is slow timing and the task is Budget work, load `perf` with `skill_view`.
  2. If sub-step 1 loaded `perf`, go to Next now.
  3. Take the highest-ranked Hypothesis that is not yet tested.
  4. Choose one probe that tests its prediction. Take the first line that applies:
     - The Symptom is slow timing: a baseline measurement (timing harness, `performance.now()`, profiler or query plan), then a bisection against it.
     - The environment supports a debugger or a REPL: an inspection there. One breakpoint beats ten logs.
     - Any other case: a targeted log at a boundary that separates the Hypotheses.
  5. Start each debug log line that you add with the Debug tag.
  6. Change one variable.
  7. Run the Loop.
  8. Record the Hypothesis as confirmed or falsified.
  9. If it is falsified and a Hypothesis is not yet tested, repeat from sub-step 3.
- Constraints:
  - You MUST NOT change more than one variable per run.
  - You MUST NOT add a probe that maps to no prediction from S7.
  - You MUST NOT "log everything and grep".
  - If the Symptom is slow timing, you MUST measure before you fix.
  - If the Symptom is slow timing, you SHOULD NOT use a log as the probe. Exception: the environment has no timing harness, profiler or query plan.
  - The list holds at most 5 Hypotheses, so sub-step 9 repeats at most 4 times.
- Post: One Hypothesis is recorded as confirmed by a Loop run.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true | S9 |
  | The task is Budget work | DONE |
  | Every Hypothesis is falsified, and S7 has run fewer than 3 times | S7 |
  | Anything else | STOP |

### S9. Write the regression test (phase 5)
- Pre: S8 sent you here.
- Do:
  1. Load `tdd` with `skill_view`.
  2. Look for a Correct seam.
  3. If a Correct seam exists, turn the minimised scenario into a test at that seam.
  4. If you wrote the test, run it.
  5. If no Correct seam exists, record the finding "no correct seam": the architecture prevents locking this bug down.
- Constraints:
  - The rules of `tdd` on seams, on red before green and on what makes a test worth keeping hold here in full. This step is the `tdd` loop pointed at one bug, and it adds one check: the Correct seam.
  - You MUST NOT apply the fix in this step.
  - You MUST NOT write the regression test at a seam that is not a Correct seam.
- Post: The test fails with the Symptom, or the "no correct seam" finding is recorded.
- Next: Post is true → S10. Anything else → STOP.

### S10. Apply the fix (phase 5)
- Pre: S9 sent you here.
- Do:
  1. Apply the fix.
  2. If S9 wrote a test, run it.
  3. Count 3 runs of the Loop with its original scenario. If the bug is Flaky, Count 10 runs.
  4. If the test fails or a run is Red, correct the fix.
  5. After each correction, do sub-steps 2 and 3 again.
- Constraints: You MUST NOT do sub-step 4 more than 3 times.
- Post: The Count prints `red=0`, and the test from S9 passes or S9 wrote no test.
- Next: Post is true → S11. Anything else → STOP.

### S11. Clean up (phase 6)
- Pre: S10 sent you here.
- Do:
  1. Run `grep -rn "<Debug tag>" .`.
  2. Remove each line that the grep printed.
  3. Run the Loop with its original scenario.
  4. If S9 wrote a test, run it.
  5. Delete from the repo each throwaway harness and prototype that this run added.
  6. If you keep a throwaway file, move it under the scratch root (`scratch`). The session-end sweep clears it.
  7. If a commit or a pull request carries the fix, write the confirmed Hypothesis in its message.
- Constraints: You MUST NOT delete a file that this run did not add.
- Post: All five are true. They are required before DONE.
  - The Loop is Green with its original scenario, or S10 was Skipped.
  - The regression test passes, or the "no correct seam" finding is recorded, or S9 was Skipped.
  - `grep -rn "<Debug tag>" .` prints nothing.
  - `git status --short` lists no throwaway harness and no prototype.
  - The confirmed Hypothesis is in the commit or pull request message, or no commit carries the fix.
- Next: Post is true → DONE. Anything else → STOP.
