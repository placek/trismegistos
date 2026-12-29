---
name: verify
description: Evidence before claims. Use before saying anything is done, fixed, passing, or ready, and before committing, merging, or opening a PR.
metadata:
  hermes:
    tags: [rule]
---

# Verify

No completion claim without fresh evidence from this session. "Should pass", "looks right", "the agent said it worked" are not evidence; a command you ran and whose output you read is.

## The gate

Before claiming any status:

1. **Identify** the command that proves the claim (the project's `check` target — `setup` owns it — or a single test suite, typecheck, lint, build, a reproduction of the original bug).
2. **Run** it, in full, now. Not a subset, not an earlier run.
3. **Read** the whole output: exit code, failure count, warnings that matter.
4. **Compare** with the claim. If it does not match, state the real status with the evidence. If it does, state the claim *with* the evidence.

Only then make the claim.

5. **Record it**, whenever you ran an acceptance command — ticket or no ticket:
   `record_outcome(receiver=<inline|claude|heavy|child>, verdict, acceptance, turn, effort,
   ticket)` — `claude` for a claudius card, `heavy` for a heavy card, `child` only for legacy
   rows, and `ticket` only when one exists. The verdict you just read is the only evidence the
   effort threshold will ever get, and it exists for one turn — the gate is where it lives, so
   recording belongs here rather than in a habit kept separately. Inline work counts:
   recording only what was delegated labels the hardest tail and calibrates nothing. **Work
   with no ticket counts too**, which is the correction of 2026-12-29: requiring a ticket left
   the ledger empty for two months, because almost nothing asked for here carries a
   `docs/issues/` path. A turn with no acceptance command still records nothing, and a
   made-up row is still worse than a gap, because a gap is countable.

| Claim | Needs | Not enough |
|---|---|---|
| Tests pass | test command, 0 failures, this run | previous run, partial run |
| Typecheck / lint clean | the tool's output, 0 errors | tests passing |
| Build succeeds | build command, exit 0 | lint passing |
| Bug fixed | the original reproduction now passes, and the test failed before the fix | code changed |
| Regression test works | seen red, then green | passes once |
| Subagent finished | `git diff` / `git log` shows the change; its tests run by you | its report says "done" |
| Spec met | each acceptance criterion checked one by one | tests passing |

## Rules

- Passing this gate proves one claim. What "done" as a whole requires is the definition in
  `method`.
- Run the project's **full** checks (its `check` target, per `setup`) at least once before the final claim, even if every step along the way was green: typecheck, lint, test suite, build, whichever exist.
- A test you never saw fail proves nothing about the fix. For a bug or a review finding, write the test, watch it fail, then make it pass.
- Long output goes to a file; read its tail and grep for failures. Never truncate and assume.
- Wording does not matter: "done", "fixed", "ready", "works now", a satisfied tone, all need the same evidence.
- **Measure numbers before quoting them.** A before/after figure in a log entry (chain count, file count, byte size) is a claim, not a memory: run the OLD code to get the old side. Extract it from the base commit — `git show <base>:<path>`, pull the function out with `ast`, exec just that function against the same data — so "348 → 340" in the log is measured, not recalled.
- If you cannot run the proof (no test command, no environment), say so plainly and say what was and was not verified. Do not round up.
- When a suite carries environment failures, prove they are not yours: run the same suite on the unmodified base commit (`git worktree add <tmp> <base>`, same command, same environment) and require the failure set to be identical before attributing anything to your change.

## Credits

Distilled from [`verification-before-completion`](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md) in obra/superpowers (MIT).
