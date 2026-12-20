# 01: Rejoin the ledger to cards, so the thresholds keep accumulating evidence

Status: needs-triage
Type: enhancement
Blocked by: none (decision 0006 created it)

## Where it stands now

Tickets `ledger/01`–`03` built an instrument: one append-only row per checkable task,
joined to the Laya probability that preceded it through `turn_key`, with off-policy
exploration to make the effort→outcome function observable. All three closed on 2026-12-14.

Decision 0006 then turned `delegate_task` off. Heavy work now leaves the orchestrator as a
kanban card (`claudius` first, `heavy` when that fails), which a worker runs in its own session under its own
profile. **A card has no `turn_key`.** The join the whole instrument rests on has no left
side any more.

Nothing is broken and nothing is lost: `outcomes.jsonl` is append-only, `make report` still
reads it, and the rows already there still describe the turns that produced them. What
stopped is accumulation. Every escalation from here on is a card, and no card writes a row.

Worth being precise about what survives, because it is more than half:

- **The effort shim is untouched.** It still logs one line per turn with `P(hard)`,
  `turn_key`, `greedy=` and `explored=`. The orchestrator's own turns are still measured;
  it is the *escalation* half that lost its receiver.
- **`record_outcome` still works** and `receiver=inline` is still the right value for work
  the orchestrator checked itself. Ticket `ledger/02` widened the ledger to inline tasks
  precisely so it would not depend on delegation, which turns out to have been the useful
  half to build first.
- **What has no path:** `receiver=child` (a `delegate_task` child, which no longer exists) and, until the join is built, the cards' `claude` and `heavy` rows: `record_outcome` writes them by hand from the orchestrator's own verdict, which works but is reported rather than observed.

## What to build

A join between a card and the turn that created it, and a row written when the card's
acceptance check has a verdict.

- **Carry the originating `turn_key` onto the card.** The orchestrator knows it when it
  calls `kanban_create`; the question is where it goes. A card comment is the cheap answer
  and a label/field is the clean one — check what the schema already has before adding
  anything (`tasks`, `task_links`, `task_comments`, `task_events`, `task_runs` per
  `kanban_db.py`), and prefer a field that already exists to one this repo invents.
- **Decide who writes the row, again, and expect a different answer than `ledger/01` got.**
  There the acceptance verdict existed only in the orchestrator's head, so a tool plus a
  standing instruction was the only option and the misses were the visible cost. A card is
  different: it has a lifecycle, and `kanban_complete` / `request_changes` are *events* with
  a verdict in them. A row derived from a card event would be the first outcome in this
  stack that is observed rather than reported — which is what option 3 in `ledger/01` wanted
  and could not have.
- **A receiver value for a card.** `RECEIVERS` is `("child", "claude", "inline")` and
  `DELEGATED_RECEIVERS` is deliberately not derived from it. A card worked by the heavy
  profile is neither `inline` nor a `child` in the delegation sense. Adding `card` (or
  `heavy`) touches `outcomes.py`, `report.py`, the `coding_instructions` rule and
  `skills/verify` — `tests/test_ledger.py` already pins that those four agree, which is the
  test that caught the last prose/code mismatch.
- **Keep `make report` honest about the gap.** Rows from before 0006 are in-turn
  escalations and rows after it are cards. Bucketing them together would compare two
  different handoffs and read as one trend.

## Acceptance criteria

- [ ] A card created by the orchestrator carries the `turn_key` of the turn that created
      it, recoverable without guesswork about which card belongs to which turn.
- [ ] A completed card appends exactly one outcome row; a card sent back for changes
      appends one too, distinguishable.
- [ ] The row's receiver distinguishes card work from inline work and from the (now
      historical) in-turn delegated work.
- [ ] `make report` does not pool pre-0006 delegated rows with post-0006 card rows.
- [ ] `make test` covers the card→row path with fixture rows, without Hermes and without a
      live board.
- [ ] A card completed with no outcome row is countable, so coverage stays measurable —
      the property `ledger/01` was careful to keep.

## Out of scope

- **Moving either threshold.** Still a separate decision against real data, and still the
  mistake that set 0.5 in the first place.
- **Restoring `delegate_task`.** The operator chose cards over in-turn delegation with the
  ledger cost stated. This ticket makes cards measurable; it does not reopen that.
- **Measuring the local profiles' work.** `mail` and `calendar` run on the `personal` board
  and their output is the operator's own data. Nothing about their rows belongs in a report
  that exists to tune a threshold for code work.

## Notes

The sequence matters and it is the same argument `ledger/01` made for building early: the
instrument is worth having before a threshold next looks wrong, because at that point the
evidence still would not exist. The difference now is that the gap is known and dated
rather than discovered later from a report with a suspicious flat line in it.
