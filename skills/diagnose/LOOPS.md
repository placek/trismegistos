# Building the loop, and what to do when you cannot

Reached from `diagnose` phase 1: ten ways to construct a feedback loop, in rough order of
preference, and the two refinements for a red signal you cannot reproduce locally.

### Ways to construct one, in roughly this order

1. **Failing test** at whatever seam reaches the bug: unit, integration, e2e.
2. **Curl / HTTP script** against a running dev server.
3. **CLI invocation** with a fixture input, diffing stdout against a known-good snapshot.
4. **Headless browser script** (Playwright / Puppeteer) that drives the UI and asserts on DOM/console/network.
5. **Replay a captured trace.** Save a real network request / payload / event log to disk; replay it through the code path in isolation.
6. **Throwaway harness.** Spin up a minimal subset of the system (one service, mocked deps) that exercises the bug code path with a single function call.
7. **Property / fuzz loop.** If the bug is "sometimes wrong output", run 1000 random inputs and look for the failure mode.
8. **Bisection harness.** If the bug appeared between two known states (commit, dataset, version), automate "boot at state X, check, repeat" so you can `git bisect run` it.
9. **Differential loop.** Run the same input through old-version vs new-version (or two configs) and diff outputs.
10. **HITL bash script.** Last resort. If a human must click, drive _them_ with `scripts/hitl-loop.template.sh` so the loop is still structured. Captured output feeds back to you.

Build the right feedback loop, and the bug is 90% fixed.

### When you genuinely cannot build a loop

Stop and say so explicitly. List what you tried. Ask the user for: (a) access to whatever environment reproduces it, (b) a redacted captured artifact (HAR file, log dump, core dump, screen recording with timestamps), or (c) permission to add temporary production instrumentation. Do **not** proceed to hypothesise without a loop.

Two refinements when the red signal is a CI run you cannot re-run locally (sandbox without Docker/Go/network):

- The failing step's log **is** the captured artifact. Ask for exactly that — which step, which assertion — and name it in the request.
- While waiting, a **ranked static hypothesis list** is acceptable: each hypothesis grounded in a file:line you actually read, each explicitly labelled unverified. It is a menu for the user to react to (they often know which hypothesis is already ruled out), not a conclusion. Do not fix anything against an unverified ranking.

Compose/service diff pitfall: when a diff swaps a service that was healthcheck-gated (`service_healthy`) for one with only `service_started`, flag the boot race — especially if any dependent resolves a resource **once at process start** (queue URL, config fetch, token) without retry. A one-shot startup resolution racing a slow sibling service is a top candidate for a red that only appears on a fresh/CI stack boot.
