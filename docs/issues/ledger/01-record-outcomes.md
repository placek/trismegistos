# 01: Record outcomes, so the two thresholds stop being guesses

Status: done (instrument built and live; no real row written yet -- see Progress)
Blocked by: none

## Progress

- 2026-12-02: built (option 1, as chosen). `record_outcome` tool in the escalate
  plugin appends one row per delegated attempt to
  `$HERMES_HOME/escalation/outcomes.jsonl` (append-only, like decisions.jsonl);
  the effort shim now logs a `turn_key` per turn so a row joins to the effort
  decision, and `session_id` joins to the escalation decision. `make report`
  (scripts/report.py + report.analyze) prints, per threshold, the decisions
  above/below and the pass rate in each bucket, counts misses (decisions with
  no outcome row), exits 0 on an empty ledger, and prints n/a — not a zero —
  for an empty bucket. A coding_instructions rule tells the orchestrator to
  call the tool after every check; the misses are the visible cost. All
  acceptance criteria are code-complete and covered by tests/test_ledger.py
  (fixture rows, no Hermes). **Outstanding: a live `make report` on the host
  (real $HERMES_HOME, currently empty — verifies the driver's empty path) and
  a new session for the plugin tool to be live.**
- 2026-12-14: both outstanding items verified on the host, so this closes. `make report`
  against the real `$HERMES_HOME` prints "No outcome rows recorded yet -- nothing to
  report." and exits 0 -- acceptance criterion 4 observed, not asserted in a fixture.
  `record_outcome` is registered in the live plugin manager (`trismegistos/escalate ->
  ['escalate', 'escalation_mode', 'escalation_status', 'record_outcome']`). It had been
  live for days; it looked absent only because `make check` printed the tool set it
  expected instead of the one the plugin registered, which is fixed in the same commit.
  **Not verified, and not verifiable here: no real delegated attempt has written a row
  yet, so criteria 1 and 6 still rest on fixture rows. The ledger fills at the rate real
  work happens, which this ticket's own Notes call the point rather than a gap.**

## Where it stands now

Two decisions in this stack are made by a classifier against a threshold, and neither
threshold has any evidence behind it:

- **The effort dial.** `HARD_THRESHOLD` is 0.5 because two samples fell either side of it.
  `effort/README.md` records that Laya's absolute probabilities are calibrated in
  distribution and this question is out of it, so only the ordering transfers.
- **Escalation.** `BEYOND_THRESHOLD` separates 0.476 from 0.570 — 0.09 apart, both near
  0.5, which the spec itself calls weak.

The README's own Known Limits says why it cannot improve: *"Outcomes are no longer
recorded. The ledger went with the routing, so nothing accumulates labels: there is no
`make report`, and the only evidence about the effort switch is what `make effort-logs`
happens to still hold."*

What exists today is one half of each pair. `$HERMES_HOME/escalation/decisions.jsonl` holds
every escalation decision with its `p_beyond`, and `make effort-logs` holds every effort
decision with its probability — both are records of what was **predicted**. Nothing anywhere
records what **happened**. A probability with no outcome beside it cannot calibrate
anything, however much of it accumulates.

## What to build

One append-only JSONL of outcomes, and the join that makes the existing prediction logs
usable against it.

- **One row per delegated attempt**, written when its acceptance check has a verdict:
  the ticket path, the receiver (`child` or `claude`), pass or fail, the acceptance command
  that produced the verdict, and the effort level the turn ran at.
- **A correlation key** that the prediction logs already carry, so a row can be joined to
  the Laya probability that preceded it. The conversation id is in the escalation log; check
  whether the effort shim logs anything that identifies a turn, and if it does not, add it
  there as part of this ticket — a ledger that cannot be joined to a probability is just a
  pass-rate counter.
- **A `make report`** that reads both sides and prints, per threshold: the decisions above
  and below it, and the outcome rate in each bucket. That table is the whole point; the
  ledger is only what makes it possible.

**The hard part is who writes the row, and it is worth deciding before any code.** The
acceptance verdict exists only in the orchestrator's head — it runs the check itself, and
the receiver's report is explicitly not evidence. So nothing can observe the outcome from
outside: a `delegate_task` completion hook fires before the check is run, and the child's
own exit status is the claim the parent is told to distrust. That leaves a tool the parent
calls after each check, which makes the ledger only as reliable as the model's discipline
in calling it — the same weakness as any standing instruction. Options, in the order they
are worth trying:

1. A tool plus a `coding_instructions` rule, and accept the misses. Cheapest, and the
   misses are visible: a delegated attempt with no outcome row is itself a finding.
2. The same, with a stall-guard style nudge when a session ends having delegated and never
   recorded. `verify_on_stop` is the precedent in this config for exactly that shape.
3. Derive it from the acceptance command's exit status by making the orchestrator run
   checks through a wrapper. Most reliable, most intrusive, and it changes how every
   acceptance check is invoked.

Pick one, say why in the commit, and do not build more than one.

## Acceptance criteria

- [ ] A delegated attempt that passes its acceptance check appends exactly one row; one
      that fails appends exactly one row, distinguishable.
- [ ] A row can be joined to the Laya probability that preceded it, with no manual
      guesswork about which decision it belongs to.
- [ ] `make report` prints the outcome rate above and below each threshold, and says plainly
      how many decisions it had to work with.
- [ ] `make report` on an empty or absent ledger says so and exits 0, rather than failing or
      printing a table of zeros that reads like evidence.
- [ ] Rows survive a session restart and are never rewritten — append-only, like
      `decisions.jsonl`.
- [ ] A delegated attempt with no outcome row is countable, so the ledger's own coverage is
      measurable rather than assumed.
- [ ] `make test` covers the join and the bucketing with fixture rows, without Hermes.

## Out of scope

- **Moving either threshold.** This ticket builds the instrument. Reading it and changing a
  number is a separate decision made against real data, and doing both at once would mean
  tuning against a handful of rows, which is the mistake that set 0.5 in the first place.
- Any quality metric beyond the acceptance check's own verdict. Pass or fail is what the
  gate already decides; a richer score would need a judge, and there isn't one.
- Recording turns that were never delegated. The orchestrator's own inline work has no
  acceptance check to pass.

## Notes

The honest reading of this ticket is that it buys nothing immediately: the first useful
report is weeks of sessions away, because the sample accumulates at the rate real work
happens. That is the argument for building it now rather than when a threshold next looks
wrong — at that point the evidence still would not exist, which is exactly the position the
stack is in today.

`decisions.jsonl` is the model to copy and not just the file to join against: one line per
decision, written when the outcome is known, append-only, raw enough to re-parse later.
