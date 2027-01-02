# diagnose: inventory

Sources at `pre-migration`: `SKILL.md` (IDs I), `LOOPS.md` (IDs L) and `AFTER-THE-LOOP.md`
(IDs A). The two reference files hold steps of the process, so they are part of the skill.
IDs X are implicit actions. Types: action, condition, constraint, fact, judgment, noise.
Mechanisms (S5): delete, script, enforce, strict step, loose step, reference, definition.

Phases of the original and the steps that replace them: phase 1 = S2, S3 and S6;
phase 2 = S4 and S5; phase 3 = S7; phase 4 = S8; phase 5 = S9 and S10; phase 6 = S11.
Each step title keeps its phase number. S1 to S6 are in `SKILL.md`, S7 to S11 in
`AFTER-THE-LOOP.md`.

## S3 and S5. Statements of `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | A discipline for hard bugs. | noise | delete: the description says it | none |
| I3 | 12 | Skip phases only when explicitly justified. | constraint | strict step | Definitions "Skip"; Steps, "In every step" |
| I4 | 14 | When exploring the codebase, read `CONTEXT.md` (if it exists) to get a clear mental model of the relevant modules | action | strict step | S1.1 |
| I5 | 14 | and check ADRs in the area you're touching. | action | strict step | S1.2 |
| I6 | 18 | This skill has you show commands, outputs and captured artifacts. | fact | definition | Definitions "Show" |
| I7 | 18 | Redact them first by the `security` skill's Redact rule (`skill_view`). | constraint | definition (enforcement candidate) | Definitions "Show"; every "Show" in S2, S6, S7, STOP, DONE |
| I8 | 18 | Captured artifacts such as HAR files carry auth headers and cookies: quote only the lines that carry the signal. | constraint | definition | Definitions "Show" |
| I9 | 22 | **This is the skill.** Everything else is mechanical: bisection, hypothesis-testing and instrumentation all just consume a **tight** pass/fail signal that goes red on _this_ bug. | fact | definition | Definitions "Loop", "Tight" |
| I10 | 22 | Without one, staring at code will not save you. | noise | delete: the reason for I28, which stays | none |
| I11 | 22 | Spend disproportionate effort here. | judgment | strict step | S3 (up to 5 techniques), S3 Post as the gate to S4 |
| I12 | 26-28 | Ten of them, in rough order — failing test, curl script, CLI with a fixture, headless browser, replayed trace, throwaway harness, property loop, bisection harness, differential loop, and a human-in-the-loop script as the last resort. | fact | reference | `LOOPS.md` "Ways to construct one"; S2.1 |
| I13 | 28-29 | Plus what to do when no loop can be built at all: [`LOOPS.md`](../LOOPS.md). | condition | strict step | S2 Next, S3 Next, S6 |
| I14 | 33 | Treat the loop as a product. | noise | delete: a figure of speech for I15 | none |
| I15 | 33 | Once you have _a_ loop, **tighten** it: | action | strict step | S3 |
| I16 | 35 | Can I make it faster? (Cache setup, skip unrelated init, narrow the test scope.) | judgment | reference | `LOOPS.md` "Tighten the Loop"; Definitions "Fast"; S3.2 |
| I17 | 36 | Can I make the signal sharper? (Assert on the specific symptom, not "didn't crash".) | judgment | reference | `LOOPS.md` "Tighten the Loop"; Definitions "Red-capable"; S3.2 |
| I18 | 37 | Can I make it more deterministic? (Pin time, seed RNG, isolate filesystem, freeze network.) | judgment | reference | `LOOPS.md` "Tighten the Loop"; Definitions "Deterministic"; S3.2 |
| I19 | 41 | The goal is not a clean repro but a **higher reproduction rate**. | fact | reference | `LOOPS.md` "Tighten the Loop"; Definitions "Flaky", "Reproduction rate" |
| I20 | 41 | Loop the trigger 100×, parallelise, add stress, narrow timing windows, inject sleeps. | action | reference | `LOOPS.md` "Tighten the Loop"; S3.2 |
| I21 | 41 | A 50%-flake bug is debuggable; 1% is not, so keep raising the rate until it's debuggable. | condition | definition | Definitions "Deterministic" (5 of 10); S3 Constraints |
| I22 | 45 | Phase 1 is done when the loop is **tight** and **red-capable**: you can name **one command** (a script path, a test invocation, a curl) | condition | strict step | Definitions "Loop", "Tight"; S2.2; S3 Post |
| I23 | 45 | that you have **already run at least once** (show the invocation and its output, redacted), and that is: | action | strict step | S2.3, S2.4, S2 Post |
| I24 | 47 | **Red-capable**: it drives the actual bug code path and asserts the **user's exact symptom**, so it can go red on this bug and green once fixed. Not "runs without erroring"; it must be able to _catch this specific bug_. | condition | definition | Definitions "Red-capable", "Symptom" |
| I25 | 48 | **Deterministic**: same verdict every run (flaky bugs: a pinned, high reproduction rate, per above). | condition | definition | Definitions "Deterministic" |
| I26 | 49 | **Fast**: seconds, not minutes. | condition | definition | Definitions "Fast" |
| I27 | 50 | **Agent-runnable**: you can run it unattended; a human in the loop only via `scripts/hitl-loop.template.sh`. | condition | definition | Definitions "Agent-runnable" |
| I28 | 52 | If you catch yourself reading code to build a theory before this command exists, **stop: jumping straight to a hypothesis is the exact failure this skill prevents.** | constraint | strict step (enforcement candidate) | Steps, "In every step" |
| I29 | 52 | No red-capable command, no Phase 2. | constraint | strict step (enforcement candidate) | S3 Post and Next; S4 Pre; "In every step" (no Skip) |
| I30 | 56 | Run the loop. Watch it go red as the bug appears. | action | script + strict step | S4.1 (`scripts/loop-runs.sh`) |
| I31 | 58-60 | Confirm: The loop produces the failure mode the **user** described, not a different failure that happens to be nearby. Wrong bug = wrong fix. | condition | strict step | S4.2, S4 Post, S4 Next |
| I32 | 61 | The failure is reproducible across multiple runs (or, for non-deterministic bugs, reproducible at a high enough rate to debug against). | condition | script + strict step | S4.1, S4 Post |
| I33 | 62 | You have captured the exact symptom (error message, wrong output, slow timing) so later phases can verify the fix actually addresses it. | action | strict step | S4.3, S4 Post |
| I34 | 66 | Once it's red, shrink the repro to the **smallest scenario that still goes red**. | action | strict step | S5 |
| I35 | 66 | Cut inputs, callers, config, data, and steps **one at a time**, re-running the loop after each cut, and keep only what's load-bearing for the failure. | action | strict step | S5.2 to S5.6, S5 Constraints |
| I36 | 68 | Done when **every remaining element is load-bearing**: removing any one of them makes the loop go green. | condition | strict step | S5 Post |
| I37 | 70 | Do not proceed until you have reproduced **and** minimised. | constraint | strict step (enforcement candidate) | S5 Next; S7 Pre; "In every step" (no Skip) |
| I38 | 74 | With a tight red loop and a minimised repro in hand, the rest is mechanical: | noise | delete: a comment on I39 to I42 | none |
| I39 | 74-75 | **3** generate 3-5 ranked falsifiable hypotheses and show the list before testing; | action | strict step | Steps, first paragraph; S7 (see A2, A7) |
| I40 | 75-76 | **4** instrument one variable at a time, every debug line carrying a unique tag; | action | strict step | Steps, first paragraph; S8 (see A11, A15) |
| I41 | 76-78 | **5** write the regression test at a correct seam before the fix (this is the `tdd` loop pointed at one bug), and if no correct seam exists, that is the finding; | action | strict step | Steps, first paragraph; S9 (see A22 to A27) |
| I42 | 78-79 | **6** clean up — repro gone, test passing, instrumentation grepped out, harnesses swept. | action | strict step | Steps, first paragraph; S11 (see A36 to A39) |
| I43 | 79-80 | In full: [`AFTER-THE-LOOP.md`](../AFTER-THE-LOOP.md). | fact | reference | Steps, first paragraph; Definitions "Hypothesis" |

## S3 and S5. Statements of `LOOPS.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| L1 | 1-4 | Title. Reached from `diagnose` phase 1: ten ways to construct a feedback loop, in rough order of preference, and the two refinements for a red signal you cannot reproduce locally. | fact | reference | `LOOPS.md` head |
| L2 | 6-16 | Ways to construct one, in roughly this order: ways 1 to 9, from "Failing test" to "Differential loop". | fact | reference | `LOOPS.md` "Ways to construct one", text unchanged |
| L3 | 17 | **HITL bash script.** Last resort. If a human must click, drive _them_ with `scripts/hitl-loop.template.sh` so the loop is still structured. Captured output feeds back to you. | condition | reference | `LOOPS.md` way 10; Definitions "Agent-runnable" |
| L4 | 21 | Stop and say so explicitly. | action | strict step | S6.1 |
| L5 | 21 | List what you tried. | action | strict step | S6.2 |
| L6 | 21 | Ask the user for: (a) access to whatever environment reproduces it, (b) a redacted captured artifact (HAR file, log dump, core dump, screen recording with timestamps), or (c) permission to add temporary production instrumentation. | action | strict step | S6.4, S6.5, S6 Post |
| L7 | 21 | Do **not** proceed to hypothesise without a loop. | constraint | strict step (enforcement candidate) | S6 Constraints |
| L8 | 23 | Two refinements when the red signal is a CI run you cannot re-run locally (sandbox without Docker/Go/network): | condition | reference | S6.3; `LOOPS.md` "A CI run" |
| L9 | 25 | The failing step's log **is** the captured artifact. Ask for exactly that — which step, which assertion — and name it in the request. | action | reference | `LOOPS.md` "A CI run" |
| L10 | 26 | While waiting, a **ranked static hypothesis list** is acceptable: each hypothesis grounded in a file:line you actually read, each explicitly labelled unverified. | condition | reference | `LOOPS.md` "A CI run"; "In every step" (the one exception) |
| L11 | 26 | It is a menu for the user to react to (they often know which hypothesis is already ruled out), not a conclusion. | fact | reference | `LOOPS.md` "A CI run" |
| L12 | 26 | Do not fix anything against an unverified ranking. | constraint | strict step (enforcement candidate) | S6 Constraints; `LOOPS.md` "A CI run" |
| L13 | 28 | Compose/service diff pitfall: when a diff swaps a service that was healthcheck-gated (`service_healthy`) for one with only `service_started`, flag the boot race — especially if any dependent resolves a resource **once at process start** (queue URL, config fetch, token) without retry. A one-shot startup resolution racing a slow sibling service is a top candidate for a red that only appears on a fresh/CI stack boot. | fact | reference | `LOOPS.md` "A CI run", last paragraph |

## S3 and S5. Statements of `AFTER-THE-LOOP.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| A1 | 1-4 | Title. Reached from `diagnose` once the loop is tight and red and the repro is minimised. Mechanical by comparison with phase 1, and skipped only with an explicit reason. | constraint | strict step | `AFTER-THE-LOOP.md` head; "In every step" (same rule as I3) |
| A2 | 8 | Generate **3–5 ranked hypotheses** before testing any of them. | action | strict step | S7.1, S7.4, S7 Constraints, S7 Post |
| A3 | 8 | Single-hypothesis generation anchors on the first plausible idea. | noise | delete: the reason for A2, which stays | none |
| A4 | 10 | Each hypothesis must be **falsifiable**: state the prediction it makes. | constraint | definition | Definitions "Hypothesis" (`SKILL.md`), "Hypothesis format"; S7 Post |
| A5 | 12 | Format: "If <X> is the cause, then <changing Y> will make the bug disappear / <changing Z> will make it worse." | fact | definition | Definitions "Hypothesis format" |
| A6 | 14 | If you cannot state the prediction, the hypothesis is a vibe: discard or sharpen it. | condition | strict step | S7.3 |
| A7 | 16 | **Show the ranked list to the user before testing.** | action | strict step | S7.5, S7 Constraints |
| A8 | 16 | They often have domain knowledge that re-ranks instantly ("we just deployed a change to #3"), or know hypotheses they've already ruled out. Cheap checkpoint, big time saver. | fact | strict step | S7.6 |
| A9 | 16 | Don't block on it; proceed with your ranking if the user is AFK. | constraint | strict step | S7 Constraints |
| A10 | 20 | Each probe must map to a specific prediction from Phase 3. | constraint | strict step | S8.4, S8 Constraints |
| A11 | 20 | **Change one variable at a time.** | constraint | strict step | S8.6, S8 Constraints |
| A12 | 22-24 | Tool preference: 1. **Debugger / REPL inspection** if the env supports it. One breakpoint beats ten logs. | condition | strict step | S8.4 |
| A13 | 25 | 2. **Targeted logs** at the boundaries that distinguish hypotheses. | condition | strict step | S8.4 |
| A14 | 26 | 3. Never "log everything and grep". | constraint | strict step | S8 Constraints |
| A15 | 28 | **Tag every debug log** with a unique prefix, e.g. `[DEBUG-a4f2]`. | action | strict step | Definitions "Debug tag"; S8.5 |
| A16 | 28 | Cleanup at the end becomes a single grep. Untagged logs survive; tagged logs die. | fact | definition | Definitions "Debug tag"; S11.1 |
| A17 | 30 | **Perf branch.** For performance regressions, logs are usually wrong. | condition | strict step | S8 Constraints (SHOULD NOT, with its exception) |
| A18 | 30 | Instead: establish a baseline measurement (timing harness, `performance.now()`, profiler, query plan), then bisect. | action | strict step | S8.4, first line |
| A19 | 30 | Measure first, fix second. | constraint | strict step | S8 Constraints |
| A20 | 30 | A regression is this skill's: it was fast, it is not, and nothing says why. | fact | definition | Definitions "Budget work" |
| A21 | 30 | Work to a number the spec agreed belongs to `perf` instead (`skill_view`), which draws that line in full. | condition | strict step | Definitions "Budget work"; S8.1, S8.2, S8 Next |
| A22 | 34 | This phase is the `tdd` loop (`skill_view`) pointed at one bug: seams, red before green, and what makes a test worth keeping are its rules, and they hold here in full. | constraint | strict step | S9.1, S9 Constraints |
| A23 | 34 | What a bug adds is one check on the seam. | fact | strict step | S9 Constraints |
| A24 | 36 | Write the regression test **before the fix**, but only if there is a **correct seam** for it. | constraint | strict step (enforcement candidate) | S9.2, S9.3, S9 Constraints; S10 Pre |
| A25 | 38 | A correct seam is one where the test exercises the **real bug pattern** as it occurs at the call site. | fact | definition | Definitions "Correct seam" |
| A26 | 38 | If the only available seam is too shallow (single-caller test when the bug needs multiple callers, unit test that can't replicate the chain that triggered the bug), a regression test there gives false confidence. | fact | definition | Definitions "Correct seam"; S9 Constraints |
| A27 | 40 | **If no correct seam exists, that itself is the finding.** Note it. | condition | strict step | S9.5, S9 Post |
| A28 | 40 | The codebase architecture is preventing the bug from being locked down. | fact | strict step | S9.5 |
| A29 | 40 | Flag this for the next phase. | action | strict step | S11 Post, second line; DONE |
| A30 | 42-44 | If a correct seam exists: 1. Turn the minimised repro into a failing test at that seam. | action | strict step | S9.3 |
| A31 | 45 | 2. Watch it fail. | action | strict step | S9.4, S9 Post |
| A32 | 46 | 3. Apply the fix. | action | strict step | S10.1 |
| A33 | 47 | 4. Watch it pass. | action | strict step | S10.2, S10 Post |
| A34 | 48 | 5. Re-run the Phase 1 feedback loop against the original (un-minimised) scenario. | action | script + strict step | S10.3 (`scripts/loop-runs.sh`), S10 Post |
| A35 | 52 | Required before declaring done: | constraint | strict step | S11 Post; "In every step" (S11 has no Skip) |
| A36 | 54 | Original repro no longer reproduces (re-run the Phase 1 loop) | action | strict step | S11.3, S11 Post |
| A37 | 55 | Regression test passes (or absence of seam is documented) | condition | strict step | S11.4, S11 Post |
| A38 | 56 | All `[DEBUG-...]` instrumentation removed (`grep` the prefix) | action | strict step | S11.1, S11.2, S11 Post |
| A39 | 57 | Throwaway harnesses and prototypes gone from the repo; what is left sits under the scratch root (`scratch`), which the session-end sweep clears | action | strict step | S11.5, S11.6, S11 Constraints, S11 Post |
| A40 | 58 | The hypothesis that turned out correct is stated in the commit / PR message, so the next debugger learns | action | strict step | S11.7, S11 Post; DONE |

## S3. Implicit actions

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| X1 | implicit | Write down the user's exact symptom before the loop is built: I24 and I31 compare against it. | action | strict step | S1.3; Definitions "Symptom" |
| X2 | implicit | Run the loop several times and count the red runs: I25 and I32 need it. | action | script | `scripts/loop-runs.sh`; Definitions "Count" |
| X3 | implicit | Keep the un-minimised scenario: A34 runs the loop against it. | action | strict step | S5.1 |
| X4 | implicit | Test the hypotheses in rank order, one after the other, and record each result. | action | strict step | S7.2, S8.3, S8.8, S8.9 |
| X5 | implicit | Correct a fix that leaves the test failing or the loop red. | action | strict step | S10.4, S10.5 |
| X6 | implicit | Copy and edit `scripts/hitl-loop.template.sh` before it is run (the file's own header says so). | action | reference | `LOOPS.md` way 10 |

## S5. Scripts and enforcement candidates

Script (S6): `scripts/loop-runs.sh <runs> <command>` runs a command several times and prints
one line, `runs= red= green= slowest_seconds=`. It covers I30, I32, A34 and X2. It is not
interactive. Exit 0: every run finished. Exit 2: wrong usage. Exit 3: the command could not
be run. Tests: `loop-runs.sh 3 true` gives `runs=3 red=0 green=3`, exit 0;
`loop-runs.sh 3 false` gives `red=3`, exit 0; `loop-runs.sh x true` gives exit 2;
`loop-runs.sh 2 no-such-command` gives exit 3.

`scripts/hitl-loop.template.sh` is unchanged. It is a template that a human answers, so it
is interactive on purpose and is not a script in the sense of S6.

Enforcement candidates (no hook exists; each constraint stays in its step until one does):
I7 (redaction before anything is shown), I28 (no Hypothesis before the Loop is Tight),
I29 (no S4 without a Tight Loop), I37 (no S7 before S5), L7 and L12 (no Hypothesis testing
and no fix without a Loop), A24 (the regression test before the fix).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I3, A1 | R6: "explicitly justified"; conflict with I29, I37, L7 and A35, which allow no skip | Which steps may be skipped, and what is a justification? | (a) S7 to S10 (phases 3 to 5), after the step ID and the reason are written to the user; S1 to S6 and S11 never; (b) every step; (c) no step | (a) **repo** for the steps that are never skipped: `SKILL.md` lines 52 and 70, `LOOPS.md` line 21, `AFTER-THE-LOOP.md` line 52 |
| M2 | I4, I5 | "when exploring" names no moment; no "otherwise" | When are `CONTEXT.md` and the ADRs read, and what if there are none? | (a) once, in S1, before the Loop; with none, continue; (b) each time a new module is opened | (a) |
| M3 | I8 | R5: "the signal" is not defined | Which lines of a captured artifact may be quoted? | (a) the lines that show the Symptom or a probe result; (b) any line that helps the diagnosis | (a) |
| M4 | I11 | R6: "disproportionate effort" | How much effort is that? | (a) no time budget: S4 is closed until the Loop is Tight, with up to 5 techniques; (b) a fixed share of the session | (a) |
| M5 | I12, L2, L3 | R6: "rough order", "roughly this order", "last resort" | How is a way chosen? | (a) the first way in the list that can reach the bug, so way 10 only when ways 1 to 9 cannot; (b) a free choice | (a) |
| M6 | I15 to I18 | R9: the tightening loop has no maximum | How many rounds? | (a) 5 techniques, then S6; (b) 3; (c) 10 | (a) |
| M7 | I19, I21, I25, I32 | R4 and R5: "higher reproduction rate", "debuggable", "pinned, high reproduction rate", "high enough rate" | What rate is enough for a flaky bug? | (a) Red in 5 of 10 runs, from "a 50%-flake bug is debuggable"; (b) Red in 2 of 10; (c) another number from `owner` | (a) |
| M8 | I25, I32 | R5: "same verdict every run", "multiple runs" | How many runs? | (a) 3 in a row; (b) 5; (c) 10 | (a) |
| M9 | I26 | R5: "seconds, not minutes" | What is the limit for one run? | (a) under 60 seconds; (b) under 10 seconds | (a) |
| M10 | I9, I22, I24 | R4: "tight" and "red-capable" are named side by side, and "tight" also means fast, sharp and deterministic | What does Tight cover? | (a) all four boxes of lines 47 to 50, Red-capable included; (b) only fast and deterministic | (a) |
| M11 | I9, I22, I30, I34 | R4: "loop", "feedback loop", "signal", "command", "repro"; "non-deterministic" and "flaky" | Which terms stay? | (a) "Loop" for the command, "scenario" for what it runs, "Flaky" for the bug; (b) keep them all | (a) |
| M12 | I28, L10 | conflict: no theory from code before the command exists, but a static hypothesis list from code is acceptable; and the loop itself cannot be built without reading code | What may be read before the Loop is Tight? | (a) code may be read to build the Loop, not to form a Hypothesis; the unverified list of the CI case is the one exception; (b) no code at all | (a) **repo**: `LOOPS.md` line 26 |
| M13 | I31, I32 | no "otherwise" branch | What if the loop is green, or shows a different failure? | (a) back to S2 for another Loop, S2 at most 3 times, then STOP; (b) STOP at once | (a) |
| M14 | I35, I36 | R9: the cutting loop has no maximum | What bounds it? | (a) one removal for each element listed at the start; (b) repeated passes until one removes nothing, at most 3 | (a) |
| M15 | L4 to L6 | no "otherwise" branch; R9 | What follows the request to the user? | (a) wait; with access, an artifact or permission go back to S2, at most 3 times; without, STOP; (b) always STOP | (a) |
| M16 | A2 | R5: "ranked" names no order | Ranked by what? | (a) the most likely cause first; (b) the cheapest test first | (a) |
| M17 | A9 | R5: "AFK", "don't block" | Does the agent wait for a reply to the list? | (a) no: it shows the list, goes on, and uses a reply when one comes; (b) it waits for one reply | (a) **repo**: `skills/ship/SKILL.md` line 21 takes the recommended option and continues |
| M18 | A10 to A13, X4 | no "otherwise" branch; R9 | What if every hypothesis is falsified? | (a) a new list in S7, S7 at most 3 times, then STOP; (b) STOP at once | (a) |
| M19 | A15, A38 | R4 and R5: "unique prefix", "tag", "`[DEBUG-...]`"; unique per what | What is the tag? | (a) one Debug tag per run, `[DEBUG-<4 hex digits>]`, on every debug line; (b) a new tag per line | (a) **repo**: `AFTER-THE-LOOP.md` line 28, "a single grep" |
| M20 | A17 | R6 and R10: "usually wrong" states no exception | When may a log be the probe for a slow Symptom? | (a) SHOULD NOT; exception: the environment has no timing harness, profiler or query plan; (b) MUST NOT, with no exception | (a) |
| M21 | A21 | no "otherwise" branch: "belongs to `perf` instead" | What happens to this run? | (a) load `perf` and end this skill at DONE with what exists; (b) STOP and ask the user | (a) |
| M22 | A24, A27, A32 | no "otherwise" branch | Is the fix applied when no correct seam exists? | (a) yes, without a test; (b) STOP | (a) **repo**: `AFTER-THE-LOOP.md` lines 54 and 55 |
| M23 | A26 | R5: "too shallow" | When is a seam not correct? | (a) when its test cannot reproduce the callers or the chain that triggered the bug, the two cases the source names; (b) a separate test | (a) |
| M24 | A27, A29, A37 | R4 and R5: "note it", "flag this", "documented" name no place | Where does the "no correct seam" finding go? | (a) the DONE report; (b) the DONE report and the commit message | (a) |
| M25 | A33, X5 | no "otherwise" branch; R9 | What if the fix leaves the test failing or the loop red? | (a) correct the fix, at most 3 times, then STOP; (b) back to S8 with the Hypothesis as falsified | (a) |
| M26 | A34, A36 | R5: "no longer reproduces" for a flaky bug | How many green runs show that? | (a) the same Count as S4: 3 runs, or 10 for a Flaky bug, with `red=0`; (b) one run | (a) |
| M27 | A39 | R5: "throwaway harnesses and prototypes"; a deletion with no confirmation step | Which files are deleted, and is the user asked first? | (a) only files that this run added, with no question; (b) show the list and wait for a yes | (a) |
| M28 | A40 | no "otherwise" branch | What if no commit or pull request carries the fix? | (a) the Hypothesis goes in the message when there is one, and always in the DONE report; (b) the skill makes a commit | (a) **repo**: `skills/README.md` gives commits to `branching` |
| M29 | I22, I23 | R7: "tight", "deterministic" and "multiple runs" need a command to check them | How are the runs counted? | (a) a script, `scripts/loop-runs.sh`; (b) the agent counts by hand | (a) |

## Compact pass

The Definitions heading is gone; the terms sit under the title of `SKILL.md`.
- "Reproduction rate" and "Flaky" are written out in "Count" and "Tight"; "Show" (redaction) and "Skip" are rules in "In every step".
- "Hypothesis format" is in S7.1, "Budget work" in S8.1, "Debug tag" in S8.4, "Correct seam" in S9.2 and its constraint.
- Carried by the loop default (3, then STOP): S4 to S2, S6 to S2, S8 to S7, and the corrections in S10. S3 keeps its own 5.
- S11.1 greps with `-F`: as a pattern, a tag in square brackets is a character class and matches unrelated lines.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- the HITL template exited 0 on the Symptom and 1 on closed input: now 1, 0 and 2
