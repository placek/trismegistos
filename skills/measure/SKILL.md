---
name: measure
description: "Deciding on measured premises: the rule written before the number, paired arms, spread, a guardrail. Use when evidence should settle a choice."
metadata:
  hermes:
    tags: [rule]
---

# Measure

A number becomes evidence only when the rule that reads it was written first.
Everything here exists to keep a measurement from being read backwards — picked
up after the fact to support the option somebody already preferred.

## The rules

1. **The decision first, the metric second.** Name the decision and the options
   it chooses between, then ask what number would move it. A measurement that
   cannot change what you do is reassurance, not evidence, and the cheapest way
   to spot one is that no result would surprise you. Start from an observed
   problem and a mechanism that could be wrong, not from a preferred variant.
2. **Pre-register the rule.** Before the first run, write the threshold and the
   statistic that will be compared to it: *"adopt at ≥1.5 tok/s on the median of
   three, otherwise keep the current value."* A threshold chosen after the
   number is in is a rationalisation wearing a decimal point. Write it where the
   result will be written — the ticket, the ADR — so both are read together.
3. **One variable, paired arms.** Each arm differs from the current state in
   exactly one thing, and the current state is always one of the arms: a
   measurement with no baseline arm measures nothing. Two changes at once make
   the next measurement uninterpretable, which is how a tuned value quietly goes
   stale — when the thing it was tuned against moves, the tuning is gone.
4. **Spread before effect.** Three runs per arm, report the median and the
   spread, and read the spread first. An effect smaller than the run-to-run
   spread is not an effect yet, and the answer is more runs or a bigger lever,
   never a kinder reading. Hold the environment still and write down what you
   held: the workload, the machine state, who else was running.
5. **A guardrail beside the target.** Name, before the run, what must *not* get
   worse. The ruling is net gain **and** nothing noticeably worse — a change
   that buys throughput and loses correctness is a change that failed, and
   without a named guardrail nobody looks.
6. **Audit the instrument before the result.** Two checks, both before
   interpreting anything. The path must contain the layer you are deciding
   about: a harness that bypasses it measures something else, confidently. And a
   negative control — feed the instrument a change known to be bad and watch it
   say so; an instrument that cannot fail cannot pass.
7. **Deterministic gate first, judgement second.** Where the metric is quality,
   score it with the project's own objective gate — does its `check` target pass
   on the output — before any model-as-judge. A judge's score is reported as the
   second, weaker number, with the gate's result beside it.
8. **The record is the deliverable.** A measurement nobody can re-run is an
   anecdote. The record carries: the decision and its options, the mechanism
   under test, the pre-registered metric and threshold, the command and the
   environment, every arm's runs with median and spread, the guardrail result,
   deviations from the plan, and the ruling — adopt, iterate or stop. It lands
   in `docs/` as a log entry, or as an ADR when the choice has lasting
   consequences (`docs`, `domain`).

## Where the boundary runs

- `verify` owns the completion claim: did *this* change do what I say it did.
  This skill owns the choice *between* options, before anybody has changed
  anything.
- `perf` owns a performance ticket: a budget from the spec and the gap to it.
  When that ticket needs an A-against-B, the rules above are how it is run.
- `diagnose` owns finding a cause. Its hypotheses are falsifiable for the same
  reason, and a fix is measured here when more than one fix is on the table.

## Reading a result honestly

- A result inside the spread, reported as a win, costs more than the change was
  worth: it moves a value that now has a number attached and no evidence under
  it. Report flat as flat.
- Significance is not mechanism. A number that moved tells you something
  changed, not why; the mechanism named in rule 1 is what the number tests.
- Measure the old side by running the old code (`git show <base>:<path>`, a
  worktree at the base), not by recalling what it used to do.
- When the measurement cannot be run — no instrument, no environment, no time —
  say which decision is therefore unmeasured, and name the assumption standing
  in for it. That is a plan defect to raise, not a number to invent.
