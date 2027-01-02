# Building the Loop, and what to do when you cannot

Reached from `diagnose` S2, S3 and S6: ten ways to construct a Loop, the techniques that make
it Tight, and the case of a Symptom that shows only in CI. `SKILL.md` defines the terms.

### Ways to construct one, in this order

S2 takes the first way that can reach the bug.

1. **Failing test** at whatever seam reaches the bug: unit, integration, e2e.
2. **Curl / HTTP script** against a running dev server.
3. **CLI invocation** with a fixture input, diffing stdout against a known-good snapshot.
4. **Headless browser script** (Playwright / Puppeteer) that drives the UI and asserts on DOM/console/network.
5. **Replay a captured trace.** Save a real network request / payload / event log to disk; replay it through the code path in isolation.
6. **Throwaway harness.** Spin up a minimal subset of the system (one service, mocked deps) that exercises the bug code path with a single function call.
7. **Property / fuzz loop.** If the bug is "sometimes wrong output", run 1000 random inputs and look for the failure mode.
8. **Bisection harness.** If the bug appeared between two known states (commit, dataset, version), automate "boot at state X, check, repeat" so you can `git bisect run` it.
9. **Differential loop.** Run the same input through old-version vs new-version (or two configs) and diff outputs.
10. **HITL bash script.** The last resort: use it only if a human must click. Copy `scripts/hitl-loop.template.sh`, edit its steps and run the copy, so the Loop is still structured. Its captured output comes back to you as `KEY=VALUE` lines. It exits 1 when the Symptom occurred, 0 when it did not, and 2 when nobody answered, which is not a run. It reads the terminal, so `scripts/loop-runs.sh` cannot run it: run it directly, once for each run that a Count asks for.

### Tighten the Loop

S3 applies one technique per round. Take a technique for the part of Tight that fails.

- **Not Red-capable.** Assert on the Symptom, not on "didn't crash".
- **Not Deterministic.** Pin time, seed the RNG, isolate the filesystem, freeze the network.
- **Not Fast.** Cache setup, skip unrelated init, narrow the test scope.
- **Flaky, with under 5 of 10 runs Red.** Loop the trigger 100 times, parallelise, add stress, narrow timing windows, inject sleeps. The goal is a higher reproduction rate, not a clean reproduction: a bug that is Red in 5 of 10 runs is debuggable, and one that is Red in 1 of 100 is not.

### A CI run

S6 applies this section when the Symptom shows only in a CI run that you cannot
run locally, for example in a sandbox without Docker, Go or network.

- The log of the failing step **is** the captured artifact. In the S6 request, ask for that log, and name the step and the assertion.
- While you wait for the answer, you may write a ranked list of hypotheses from the code alone. This is the one exception to "no hypothesis before the Loop is Tight".
  - Each hypothesis MUST cite a file:line that you read.
  - Each hypothesis MUST carry the label "unverified".
  - Show the list as a menu for the user, not as a conclusion. The user often knows which hypothesis is already ruled out.
- MUST NOT fix anything against an unverified ranking.

Compose/service diff pitfall, for that list: when a diff swaps a service that was healthcheck-gated (`service_healthy`) for one with only `service_started`, flag the boot race. The case is strongest when a dependent resolves a resource **once at process start** (queue URL, config fetch, token) without retry. A one-shot startup resolution that races a slow sibling service is a top candidate for a Red run that appears only on a fresh stack boot or a CI stack boot.
