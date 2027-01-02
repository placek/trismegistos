# Phases 3 to 6: hypothesise, instrument, fix, clean up

Reached from `diagnose` S5, once the Loop is Tight and Red and the scenario is minimised.
Steps S7 to S11 of that skill: its terms, its "In every step" rules and its DONE hold here.

### S7. Rank the hypotheses (phase 3)
1. Write 3 to 5 hypotheses, without any that S8 falsified, each in this format:
   "If <X> is the cause, then <changing Y> will make the bug disappear / <changing Z> will make it worse."
2. Sharpen or discard each one that states no such prediction.
3. Rank them, the most likely cause first.
4. Show the user the ranked list before you test any of them.
5. Go on without waiting. If a reply re-ranks the list or rules one out, use the changed list.
- Post: The list you showed holds 3 to 5 ranked hypotheses, each with a prediction.

### S8. Test the hypotheses (phase 4)
1. If the task is to reach a number the spec agreed, load `perf` (`skill_view`) and go to Next.
   A regression stays here: it was fast, it is not, and nothing says why.
2. Take the highest-ranked hypothesis that is not yet tested.
3. Choose one probe that tests its prediction, the first of these that applies:
   - Slow timing: a baseline measurement (timing harness, `performance.now()`, profiler or query plan), then a bisection against it.
   - A debugger or a REPL is available: an inspection there. One breakpoint beats ten logs.
   - Any other case: a targeted log at a boundary that separates the hypotheses.
4. Start each debug log line with one tag for the whole run: `[DEBUG-<4 hex digits>]`, such as `[DEBUG-a4f2]`.
5. Change one variable, and only one, then run the Loop.
6. Record the hypothesis as confirmed or falsified.
7. If it is falsified, repeat from sub-step 2 until each hypothesis on the list is tested.
- MUST NOT add a probe that tests no prediction from S7, or "log everything and grep".
- For slow timing, MUST measure before you fix. SHOULD NOT probe with a log, unless the environment has no timing harness, profiler or query plan.
- Post: One hypothesis is recorded as confirmed by a run of the Loop.
- Next: Sub-step 1 loaded `perf` → DONE.
- Next: Every hypothesis is falsified → S7.

### S9. Write the regression test (phase 5)
1. Load `tdd` (`skill_view`). Its rules on seams, red before green and which tests to keep hold in full.
2. Look for a correct seam: a test there exercises the real bug pattern as it occurs at the call site.
3. If one exists, turn the minimised scenario into a test at that seam.
4. Run the test.
5. If none exists, record the finding "no correct seam": the architecture prevents locking this bug down.
- MUST NOT test at a seam that cannot reproduce the callers or the chain that triggered the bug: it gives false confidence. Example: a single-caller test when the bug needs several callers.
- MUST NOT apply the fix in this step.
- Post: The test fails with the Symptom, or the "no correct seam" finding is recorded.

### S10. Apply the fix (phase 5)
1. Apply the fix.
2. If S9 wrote a test, run it.
3. Do a Count of the Loop with its original scenario (S5).
4. If the test fails or a run is Red, correct the fix and repeat sub-steps 2 and 3.
- Post: The Count prints `red=0`, and the test from S9 passes or S9 wrote no test.

### S11. Clean up (phase 6)
1. Run `grep -rnF "<debug tag>" .` and remove each line it prints.
2. Run the Loop with its original scenario.
3. If S9 wrote a test, run it.
4. Delete from the repo each throwaway harness and prototype that this run added, and no other file.
5. Move a throwaway file you keep under the scratch root (`scratch`), which the session-end sweep clears.
6. If a commit or a pull request carries the fix, write the confirmed hypothesis in its message.
- Post: All five are true. They are required before DONE.
  - The Loop is Green with its original scenario, or S10 was skipped.
  - The regression test passes, or the "no correct seam" finding is recorded, or S9 was skipped.
  - The grep of sub-step 1 prints nothing.
  - `git status --short` lists no throwaway harness and no prototype.
  - The confirmed hypothesis is in the commit or pull request message, or no commit carries the fix.
