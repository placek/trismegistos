# 03: Explore effort off-policy, so the effort→outcome function is observable

Status: done (built, off by default; no explored row recorded yet -- see Progress)
Type: enhancement
Blocked by: 02

## Progress

- 2026-12-14: built. The shim gained `explore(greedy, tkey)` and a `Decision` carrying
  `actual`, `greedy`, `explored`, `turn_key` and `why`; the per-turn line appends
  `greedy=` and `explored=` **after** the reason, because `scripts/report.py` matches
  `effort=<level> turn=<key> (` adjacently and rearranging the prefix would unread every
  line already in the journal. `report.analyze` splits on-policy from off-policy, bucketed
  by the same `P(hard)` side so the columns compare, and `build_report` renders the
  off-policy block only when there is one -- `n/a` against a cut nobody deviated from
  would read as an experiment that came back empty rather than one never run.
- The knob is `EFFORT_EXPLORE`, default 0, baked into the effort unit and settable as
  `make install EFFORT_EXPLORE=0.1`. Deterministic on `sha256(seed:turn_key)`, not the
  clock: `make test` has to reproduce a decision, and a turn replayed mid-task must not
  change effort under the model. `EFFORT_EXPLORE_SEED` is what makes a run repeatable
  rather than fixed forever.
- Two readings worth recording. A pre-03 journal line has no `greedy=`/`explored=` at all,
  so it parses as on-policy with `greedy` equal to the level it ran -- before this ticket
  there was no other possibility, and defaulting to unknown would push most of the existing
  evidence out of the on-policy column. And `low` is excluded from the flip: the greedy
  policy never picks it, so flipping into it would compare against a level nothing would
  have chosen.
- **The TDD loop was broken on the flip slice.** The first slice implemented the whole of
  `explore`, so the tests for the fraction, the direction and the determinism passed
  without ever going red -- and by this repo's own `verify` rule a test never seen failing
  proves nothing. They were checked by mutation instead (`draw >= EXPLORE` -> `>= 1.0` kills
  the fraction test; `return other` -> `return greedy` kills the direction test), which is
  weaker evidence than red-first and is recorded as such.
- **Not verified: the fraction in the wild.** Approximately-epsilon is asserted over 2000
  synthetic turn keys, not over real traffic, and no explored row has been recorded because
  the knob is off. The handler path itself was proven end to end on a throwaway shim
  (`EFFORT=medium EFFORT_EXPLORE=1` logged `effort=xhigh ... greedy=medium explored=true`),
  which is the one layer no unit test covers.
- Sequence from here is unchanged and deliberate: turn the knob on, accumulate rows, and
  only then read the two columns against each other. A handful of explored points is not a
  calibrated threshold, and the on-policy rate is the one number exploration must never
  move.

## Where it stands now

`02` widens the ledger to record an outcome for every checkable task (inline +
delegated), keyed to the initiating turn's `turn_key`. After `02`, each row carries
`(turn_key, P(hard), effort_used, outcome)`.

But `effort_used` is always the **greedy** pick — the shim runs `xhigh` iff
`P(hard) >= HARD_THRESHOLD`, else `medium`. So every row is observed at exactly one
effort: the one the policy chose. You can bucket pass rate above and below the
threshold, but you never see what would have happened at the *other* effort. That is
the **counterfactual gap** — the reason a widened ledger alone cannot tell you whether
the threshold is good.

The shim already has the seam: it is the component that injects `reasoning_effort` per
turn, and it already supports a pinned effort (`EFFORT=fixed`) alongside the greedy one
(`EFFORT=auto`). What is missing is a way to *occasionally deviate from the greedy pick
and record that it did.*

## What to build

Add a small, human-set **off-policy exploration** branch to the effort shim: for a
configurable fraction of turns, run the task at the *other* effort in the live set
(medium↔xhigh — the opposite of the greedy pick), and record that the turn was
explored. The rest run the greedy pick. This generates the second column of the
effort→outcome function: the same turn-distribution, at both efforts, so a pass-rate
difference can be read.

- **A knob, off by default.** A configuration value (the exploration fraction) defaults
  to **0** — no exploration. It is turned on deliberately, by a human, because it changes
  what effort *real* tasks run at.
- **Flip, don't randomise.** The explored effort is the *other* one in the live set
  (greedy medium → xhigh; greedy xhigh → medium). That is the cleanest A/B; a random pick
  from all efforts is noisier and wastes effort (out of scope here).
- **Record it.** Every turn's shim log gains the fields needed to separate on-policy from
  off-policy: `turn_key`, `P(hard)`, `greedy_effort`, `actual_effort`, and an `explored`
  flag (true exactly when `actual_effort != greedy_effort`).
- **Join to the outcome.** The outcome row from `02` joins on `turn_key`. A turn that was
  explored now yields `(P(hard), greedy_effort, actual_effort, explored, outcome)` — one
  point on each side of the A/B.

## Key interfaces

- **The shim's effort-injection point** (where it chooses `reasoning_effort` for a
  turn): add the exploration branch — with the knob > 0, a fraction ε of turns take the
  other effort.
- **The shim's per-turn log line**: add `greedy_effort`, `actual_effort`, `explored`.
- **The knob**: a configuration/env value for the exploration fraction, default 0
  (an `EFFORT_EXPLORE`-style setting).
- **The report**: split rows into on-policy (`actual_effort == greedy_effort`) and
  off-policy (`explored`); the on-policy threshold bucketing is unchanged by
  exploration.

## Acceptance criteria

- [ ] With the knob at 0 (default), behaviour is exactly today's: every turn runs the
      greedy effort, `explored` is false, and no new field disturbs existing consumers.
- [ ] With the knob at ε > 0, a fraction ≈ ε of turns run the *other* effort, and each
      such turn is logged with `explored: true` and the correct `actual_effort` /
      `greedy_effort`.
- [ ] A turn's log line always carries `turn_key`, `P(hard)`, `greedy_effort`,
      `actual_effort`, and `explored`.
- [ ] The exploration is deterministic for a given fraction and seed (reproducible in
      `make test`), not wall-clock random.
- [ ] The report buckets on-policy rows (unchanged by exploration) separately from
      off-policy rows; an explored row does not alter the on-policy pass rate.
- [ ] `make test` covers: knob-off no-op, knob-on fraction + flagging, and the
      on/off-policy split — without Hermes.

## Out of scope

- **The ledger scope change** — that is `02`. This ticket *builds on* `02`'s outcome
  rows; it needs outcomes to join to.
- **Adaptive exploration** (decaying ε, bandit/UCB, learning the policy). Start with a
  *fixed* human-set fraction. Adaptivity is a later ticket and needs the data this one
  generates.
- **Training a new judge model.** The bandit/judge-training idea is downstream of this:
  it needs the off-policy data this ticket produces, in volume, first.
- **Moving either threshold.** Reading the now-observable function and placing the
  threshold is a separate decision against real data.
- **Exploring to a third effort** (`low`) — the live set is medium/xhigh; the flip is
  between those two.

## Notes

- **This is the attribution half.** `02` buys *volume* and *bias coverage*; this ticket
  buys the *counterfactual* — the other column of the function. Together they let you
  see whether higher effort actually changes outcomes, which is the only basis for
  placing the threshold.
- **Exploration changes real work.** An explored turn runs at a non-greedy effort, so a
  hard task may run medium and fail *because of the exploration*, not the model. That is
  exactly why the knob defaults to **off**, the fraction must stay small, and explored
  rows are flagged and kept out of the on-policy estimate.
- **Interpretation is a human/report job.** Exploration *generates* the data; "is the
  pass-rate difference at this band real, and worth the effort cost?" needs enough tasks
  per band and a human reading the report. Do not treat a handful of explored points as a
  calibrated threshold.
- **Sequence:** `02` (volume) → this (counterfactual) → *then* a threshold decision
  against real data, and only later any judge training.
