# 01: Make escalation non-blocking, so a run can take longer than six minutes

Status: wontfix

> Closed 2026-12-20: the failure-driven `escalate` tool this ticket is about was removed (delegation is a card for `claudius`, then `heavy`; decision 0003 amendment), so there is nothing left to build.
Blocked by: none

## What already exists (2026-12-16)

The backgrounded machinery this asks for is built, for the OTHER door onto the same
rung: `plugins/trismegistos/escalate/background.py` launches, polls, collects and stops a
`claude -p` run, and `claude_task` / `claude_status` / `claude_stop` drive it
([../handoff/spec.md](../handoff/spec.md)). What is left here is moving `escalate` itself
onto it, and the Notes below still hold: the evidence that the six-minute cap binds has to
come from `decisions.jsonl` first.

Read that spec before starting, because it departs from one acceptance criterion below on
purpose. A handed-off run is detached (`start_new_session=True`) and OUTLIVES the Hermes
session that started it; its record on disk is what a later session collects. The
criterion "no claude outlives the Hermes session that started it" assumed a run short
enough to wait for, which is what this ticket is trying to stop assuming — so decide which
of the two shapes `escalate` should take rather than implementing both.

## Where it stands now

`escalate` runs `claude -p` synchronously and caps it at 380 s, because Hermes abandons a
sequential tool call at 420 s (`_DEFAULT_CONCURRENT_TOOL_TIMEOUT_S` in
`agent/tool_executor.py`) and the deadline-exempt list is a hardcoded frozenset of
`{delegate_task, manage_connections}` that a plugin cannot join.

Past the deadline Hermes returns `timed out after 420.0s` to the model and **does not kill
the subprocess**: `future.cancel()` is a no-op on a running worker, the interrupt flag is
cooperative and nothing blocked in `subprocess.run` observes it, and the `finally` block
deliberately never joins. So an over-long run becomes an orphan still editing the checkout
while the orchestrator is told it failed and told to retry — a second approval prompt and a
second `claude` in the same tree.

The 380 s cap avoids all of that by guaranteeing the subprocess dies first. The cost is
that the one rung meant for "exhaustive and demanding" work gets about six minutes, which
is not much more than the local model already had.

## What to build

`escalate` launches the run and returns immediately with a handle; a second tool reports on
it. The shape `delegate_task` was forced into by the same deadline, and what the deadline
is designed for.

- The approval gate still runs **before** anything is launched. Non-blocking must not
  become unattended.
- The launching process owns the pid, so there is no orphan: a run can be reported on,
  waited for, and killed.
- One run at a time, enforced by a lock file carrying pid, ticket and start time, with a
  stale-pid check. Two concurrent `claude` processes in one checkout is the failure this
  prevents. Note that two `escalate` calls in one assistant message already cannot overlap
  — a plugin tool is not parallel-safe, so Hermes serialises them — but two Hermes sessions
  can.
- The decision log still gets exactly one line per decision. It is currently written at the
  end of a blocking call; with a launch/poll split, the line is written when the outcome is
  known, not when the launch happens.
- `delegate` and the README both describe a blocking call that returns a result. They
  change with it. (`routing-mode` used to be on this list and has since been deleted.)

## Acceptance criteria

- [ ] A run longer than 420 s completes and its result reaches the orchestrator.
- [ ] No `claude` process outlives the Hermes session that started it, and none is left
      running after the run is reported.
- [ ] The approval gate is still asked before launch, and a denial launches nothing.
- [ ] A second `escalate` while one is in flight is refused, naming the ticket and start
      time of the one that is running.
- [ ] A stale lock file (dead pid) does not block a new run.
- [ ] Exactly one decision line per escalation, carrying the outcome.
- [ ] A limit hit during a non-blocking run still writes the lockout.
- [ ] `make check`'s escalation section reports an in-flight run.

## Out of scope

- Streaming Claude Code's output as it goes. The result at the end is enough.
- Resuming a run (`--resume`), or reusing its session id.
- Raising `timeouts.tools.sequential_call`: it would raise the deadline for every other
  tool too, so a wedged `terminal()` would hang for the same duration, and it would make
  the orphan rarer rather than impossible.

## Notes

Do not start this on the strength of the six-minute cap alone. The thing that justifies it
is evidence from `$HERMES_HOME/escalation/decisions.jsonl` that real escalations are
hitting the timeout — a `subtype` of `timeout` on runs that were otherwise progressing.
Until then the simpler blocking version is the honest one.
