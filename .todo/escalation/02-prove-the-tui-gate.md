# 02: Prove the approval gate reaches a human in the TUI

Status: ready-for-agent
Blocked by: none

## Where it stands now

The approval gate is the only thing between the model and an unsandboxed `claude -p` run
on the host with your privileges. `spec.md` records it verified **headlessly**, against the
real `request_tool_approval` and the real `/judge`, and is explicit about what that leaves
open:

> This reached the *CLI* prompt renderer. The profile runs `display.interface: tui`, which
> routes through `tui_gateway`, and whether that sets the approval callback on the thread
> that later dispatches a plugin tool is still untested.

The plan was a throwaway probe plugin exposing `approval_probe` and `approval_probe_async`.
**That probe was deleted on 2026-10-21 (`dd980b3`) with the verification item still open**,
and its leftover directory then sat in `plugins/` until it was found by review. So the
outstanding list in `spec.md` now points at a plugin that does not exist, and the one thing
it was built to confirm is still unconfirmed.

Two mitigations stand, and neither is the same claim:

- `escalate` **fails closed**: an unreachable gate makes it refuse rather than run. So the
  risk here is not an ungated run; it is that escalation is quietly dead in the interface
  the profile actually uses, and nobody finds out until someone needs it.
- The gate has deliberate human-initiated bypasses (`/yolo`, `HERMES_YOLO_MODE`,
  `approvals.mode: off`). Those are out of scope; `make test` already refuses the last one.

## What to build

A test, not a throwaway. The probe was deleted because it was a one-session experiment; the
reason the item is still open is that nothing durable replaced it.

- **Automate what can be automated.** The question is whether `tui_gateway` sets the
  approval callback on the thread that later dispatches a plugin tool. That is a property
  of Hermes' wiring, reachable from a test that drives the gateway's session setup and
  asserts the callback is in place on the dispatching thread — no human, no live session.
  Pin it in `tests/`, where `make test` runs it without Hermes if possible and
  `make check-offline` if not.
- **Then walk it once by hand**, because a passing test about a callback is not the same
  claim as a prompt appearing on a screen. The walk is `spec.md`'s outstanding list, with
  its two stale references repaired: there is no probe plugin, and the mode is set by
  `escalation_mode(mode=…)` rather than the deleted `/routing-mode` skill.
- **Record the result where the claim is made.** `spec.md`'s "What this does not prove"
  paragraph and the README's last Known Limit both state the TUI path is unproven. Whichever
  way it comes out, both change — and if it comes out badly, that is a bug ticket, not an
  edit to the limits list.

## Progress

- 2026-12-02: criterion 1 built. `tests/tui_gate_scenario.py` replays the pinned
  tui_gateway's live wiring in-process (the `HERMES_GATEWAY_SESSION` latch +
  `_wire_session_agent`'s notify callback — the pinned rev has no
  `set_approval_callback` call) and dispatches the exact `request_tool_approval`
  the plugin gate makes; `tests/test_tui_gate.py` asserts the `approval` frame
  reaches the client and resolves with the client's choice. Skips cleanly under
  the sandbox's `make test`; `scripts/check.py` `check_tui_gate` runs it under
  `make check-offline` in the pinned venv. Red-green demonstrated against a fake
  harness (removing `register_gateway_notify` fails it). **Outstanding: the
  `make check-offline` run on the host** — the real pinned wiring has not been
  exercised, only its replay.

## Acceptance criteria

- [ ] A test fails if the TUI gateway stops setting the approval callback on the thread a
      plugin tool is dispatched on, and it runs in `make test` or `make check-offline`.
- [ ] A live TUI session shows the approval prompt for `escalate`, naming the ticket and
      carrying Laya's probability.
- [ ] Declining in the TUI runs nothing: no `claude` process, and the checkout unchanged.
- [ ] Accepting in the TUI runs `claude -p` in the ticket's workdir.
- [ ] `escalation_mode(mode="local")` then refuses a proposal before Laya is asked.
- [ ] `decisions.jsonl` carries both decisions, with `p_beyond`, `dirty` and the gate's
      answer — and `p_beyond: null` for the run that was never judged.
- [ ] `spec.md`'s outstanding list and the README's Known Limit both reflect the outcome,
      with the stale probe and `/routing-mode` references gone.

## Out of scope

- The gate's human-initiated bypasses. They are deliberate and documented.
- Sandboxing the escalated run. That is the widest blast radius in the stack and its own
  piece of work; this ticket is only about whether the gate is reached.
- Re-verifying the CLI path. It is already verified and recorded.

## Notes

Do not re-create a throwaway probe. A plugin that exists to be deleted is how this item
came to be open twice: once when the probe was never run, and once when deleting it left a
half-plugin behind that `make test` could not see. There is now a rule for that second
failure (`scripts/stack.py`, `local_plugins`) — but the first is the one that matters here,
and the fix for it is a test that cannot be forgotten.
