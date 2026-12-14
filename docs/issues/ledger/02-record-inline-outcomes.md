# 02: Record outcomes for checkable tasks, not just delegated attempts

Status: done (widened and live; criterion 7 rests on prose, see Progress)
Type: enhancement
Blocked by: 01

## Progress

- 2026-12-14: built, as two halves. The receiver set gained `inline` and `report.analyze`
  now reads the one ledger twice -- every checkable task for `HARD_THRESHOLD`, only the
  delegated receivers for `BEYOND_THRESHOLD`, in the coverage count as well as the buckets.
  Then the trigger: the coding_instructions rule, the tool schema and the verify gate all
  said "delegated attempt", so the widened ledger would have stayed empty of the rows it
  was widened for. Recording is step 5 of the verify gate, which this ticket proposed and
  which holds up -- the verdict the gate just read is the only evidence either threshold
  gets, and it lives for one turn.
- Two findings worth carrying forward. Rows written under `01` have **no `receiver` field
  at all**, so a missing receiver reads as delegated: every pre-02 row was one by
  construction, and defaulting the other way would have deleted the escalation side's whole
  history. `01`'s own bucketing test, whose fixtures carry no receiver, passes unchanged --
  that is the evidence for the reading, not a convenience. And `DELEGATED_RECEIVERS` is
  written out rather than derived from `RECEIVERS`, so a receiver added for the effort side
  cannot silently widen the escalation side too.
- **Criterion 7 is prose, not code.** Nothing can tell a checkable task from a
  conversational turn, so "records no row" is model discipline -- the same weakness `01`
  accepted when it chose option 1 over the wrapper. Criteria 1 and 6 still rest on fixture
  rows: no real row has been written yet, by this ticket or by `01`.
- Unblocks `03`, which is the attribution half. Note what this ticket does **not** buy:
  every row still carries the greedy effort pick, so volume and bias coverage improve while
  the effort->outcome function stays unobservable. A widened ledger is not a calibrated
  threshold.

## Where it stands now

`01-record-outcomes` built the instrument: the escalate plugin's `record_outcome` appends
one row per **delegated** attempt to the outcomes ledger; the effort shim logs a `turn_key`
per turn (and `session_id` joins the escalation side); `make report` joins the outcome rows
to the predictions and buckets the pass rate above and below each threshold.

The trigger is scoped to delegation by a coding_instructions rule on the orchestrator
("record every delegated attempt's outcome"). `01` set that scope **deliberately**, with an
explicit Out-of-scope line: *"Recording turns that were never delegated. The orchestrator's
own inline work has no acceptance check to pass."*

That premise is now stale. The working practice is inline-first: the local model does most
work directly, and delegation (to the Claude API) happens only on hard-estimated effort.
Consequences:

- The ledger captures almost no real work — on this instance it is empty (the state dir does
  not even exist).
- What it *would* capture is the hardest tail — the worst possible selection bias for
  calibrating `HARD_THRESHOLD`, because the routine inline turns (the bulk) are never
  labelled.

The instrument itself is intact; only the **scope** of outcome recording is stale.

## What to build

Re-scope the outcome trigger from "delegated attempt" to "**any task with a checkable
acceptance verdict — inline or delegated**."

- **Trigger.** When a task's acceptance check is run and its pass/fail is known, record an
  outcome row — for inline tasks too, not only delegated ones. This is the same acceptance
  command the `verify` gate already runs; the change is that running it now also records the
  outcome.
- **Scope to what is checkable.** A task with an acceptance command. Conversational turns
  with no check record no row — you cannot calibrate on what you cannot check.
- **Join.** Key the row to the initiating user turn's `turn_key` (already logged by the
  shim), so it joins to that turn's `P(hard)`; keep `session_id` for the escalation side.
- **Preserve the escalation scope.** Do **not** change the escalation ledger's delegation
  scoping — that is correct for `BEYOND_THRESHOLD`. This ticket widens only the
  **effort-side** capture. Both sides share the outcomes ledger; the row gains a receiver
  value (below) and `make report`'s effort-side bucketing counts all checkable-task rows,
  while the escalation side still reads only delegated/escalated rows.
- **Receiver.** Extend the row's receiver from `{child, claude}` to also include `inline`,
  so a row records how the work was done.

## Key interfaces

- **The outcome row** (the escalate plugin's recorder, `outcomes.jsonl`): add `inline` to
  the `receiver` field's value set, `{child, claude, inline}`.
- **The trigger** (the orchestrator's coding_instructions rule): change "every delegated
  attempt" to "every checkable task (inline or delegated)."
- **The report** (`make report` / the report module): the **effort-side** bucketing counts
  all rows (inline + delegated); the **escalation-side** bucketing still counts only
  delegated/escalated rows. The join keys `turn_key` and `session_id` are unchanged.

## Acceptance criteria

- [ ] An inline task that passes its acceptance check appends exactly one outcome row with
      `receiver=inline`; one that fails appends exactly one, distinguishable.
- [ ] A delegated/escalated attempt still appends exactly one row (`receiver=child|claude`)
      — existing behaviour preserved.
- [ ] A row joins to the `P(hard)` of its initiating turn via `turn_key`, with no manual
      guesswork about which decision it belongs to.
- [ ] `make report`'s effort-side bucketing counts all checkable-task rows (inline +
      delegated); the escalation side counts only delegated/escalated rows.
- [ ] `make report` on an empty or absent ledger still says so and exits 0 (no table of
      zeros).
- [ ] A checkable task with no outcome row is countable, so the ledger's coverage gap stays
      measurable.
- [ ] A conversational turn with no acceptance command records no row (no noise).
- [ ] `make test` covers the inline row, the `receiver` value, and the effort-side
      bucketing with fixture rows, without Hermes.

## Out of scope

- **Shim effort-exploration** — deliberately running some tasks at a pinned/randomised
  effort to obtain the counterfactual (effort→outcome) column. That is the *attribution*
  half, a separate change to the effort shim, its own ticket. This ticket only widens
  *what gets an outcome*; it does not change *which effort a task runs at*.
- **Moving either threshold.** Reading the now-widened `make report` and changing a number
  is a separate decision against real data — the same rule `01` set.
- **Deriving the outcome from the acceptance command's exit status via a wrapper**
  (`01`'s option 3). It changes how every check is invoked; not needed while option 1's
  misses stay visible. Revisit if inline misses prove high.
- **Any richer quality metric** beyond the acceptance check's pass/fail — no judge exists.

## Notes

- This re-opens a **deliberate** scoping decision from `01-record-outcomes`, not a bug.
  `01` excluded inline work on the stated premise that inline work had no acceptance check.
  That premise is stale, so the scope is stale — the instrument is fine.
- **Attribution is not solved here.** A task that fails at medium is not necessarily
  "needed xhigh" — it may be a loose brief or the model's ceiling. This ticket buys
  *volume* and *bias coverage*; the *attribution* column needs the separate
  shim-exploration ticket. Do not treat a widened ledger as a calibrated threshold.
- **Cheapest unblock** is the trigger wording plus the `receiver` value: the join key
  (`turn_key`) and `make report` already exist from `01`.
- The `verify` gate is the natural seam: recording the outcome *is* part of verifying a
  task, so keeping the recording with the gate keeps the discipline where the evidence
  already lives.
