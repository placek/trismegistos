# 02: Prove both gates reach a human, in the TUI and in the desktop

Status: wontfix

> Closed 2026-12-20, with the `escalate` tool it names. The question it asked -- does the approval gate reach a human on every surface -- still applies to `claude_card`, `claude_task` and `heavy_card`; it is checked by the live walk-through in [../handoff/spec.md](../handoff/spec.md), not by a ticket of its own.
Type: enhancement
Blocked by: none

## Where it stands now

Two gates in this stack put a decision to the user through Hermes' human-approval gate:
`escalate` (an unsandboxed `claude -p` on the host, with your privileges) and the
orchestrator gate (`plugins/trismegistos/gate/`, which decides whether `/ship` and the
other four orchestrators may load at all). Both travel the same road, so they share one
piece of unfinished evidence.

What has since been established, and narrows this ticket to its last question:

- **The transport exists and is explicitly shared.** `tools/approval_gateway_wait.py`'s
  `_await_gateway_decision` says it serves "the terminal command guard, the execute_code
  guard, **the plugin escalation gate**, and MCP elicitation". `tui_gateway/server.py`
  carries the pending-approval queue (`get_pending_gateway_approval`,
  `_emit_approval_request`) and the `approval.respond` RPC.
- **Both clients already render and answer it.** ink TUI:
  `ui-tui/src/app/useInputHandlers.ts` and `useMainApp.ts` respond with a `choice`.
  Electron: `apps/desktop/src/app/session/hooks/use-message-stream/gateway-event/`
  handles `approval.pending` / `approval.received` / `approval.respond`, with an e2e test
  (`group-approval-click-submits.spec.ts`).
- **The thread hop is no longer a suspect.** `make check-offline` now probes it: a gateway
  session's marking is set in `os.environ` by `tui_gateway/server.py`, so it reaches the
  thread a plugin tool is dispatched on, with an unmarked thread as the negative control
  (`scripts/check.py::check_approval_context`).
- **The surfaces are one backend with two renderers**, and `make test` holds the launch
  environment identical (`test_the_desktop_inherits_every_export_the_tui_gets`).

So the open question is no longer "is there a path" but the one thing no static check can
answer: **does a notify listener exist for the live session, so the prompt reaches a
screen and the answer comes back?** Per-session wiring, observable only in a running
client. `escalate` and the orchestrator gate both fail closed, so a wrong answer here is
not an ungated run: it is escalation and every orchestrator silently refusing in the only
interface this profile uses.

## What to build

A walk through both clients, for both gates, and whatever that walk turns into.

1. **In the ink TUI** (`display.interface: tui`, the default here) and **in the desktop
   app** (`trismegistos desktop`), separately.
2. **For the orchestrator gate:** ask for something that makes the model reach for an
   orchestrator on its own (not `/ship` typed by hand — a user-typed slash command
   deliberately bypasses the hook). The prompt must name the skill and say it is an
   orchestrator. Decline: nothing loads. Accept: it loads, and the tree it announced
   (`implement`, `audit`) does not ask again.
3. **For `escalate`:** a child that fails its acceptance check, then a proposal. The
   prompt must name the ticket and carry Laya's probability. Decline: no `claude` process
   and an unchanged checkout. Accept: `claude -p` runs in the ticket's workdir.
4. **Then `escalation_mode(mode="local")`** and confirm a proposal is refused before Laya
   is asked.
5. **Record it where the claims are made:** `docs/issues/escalation/spec.md`'s outstanding
   list, and the README's Known Limit about the unproven TUI path. If a walk comes out
   badly, that is a bug ticket, not an edit to the limits list.

## Progress

- 2026-12-02: criterion 1 built. `tests/tui_gate_scenario.py` replays the pinned
  tui_gateway's live wiring in-process (the `HERMES_GATEWAY_SESSION` latch +
  `_wire_session_agent`'s notify callback -- the pinned rev has no `set_approval_callback`
  call) and dispatches the exact `request_tool_approval` the plugin gate makes;
  `tests/test_tui_gate.py` asserts the `approval` frame reaches the client and resolves with
  the client's choice. Skips cleanly under the sandbox's `make test`; `scripts/check.py`
  `check_tui_gate` runs it under `make check-offline` in the pinned venv, beside
  `check_approval_context` -- the two halves of the same question. Red-green demonstrated
  against a fake harness (removing `register_gateway_notify` fails it).
- 2026-12-16: the replay still answers the question against the current `hermes.rev`
  (`frames: ['approval']`, `result: {'approved': True}`), which is what justified merging
  this branch rather than dropping it. **Still outstanding: the walk itself** -- a human
  watching the real TUI answer a real prompt. The replay proves the wiring, not the screen.

## Acceptance criteria

- [ ] A model-chosen orchestrator prompts in the TUI; declining loads nothing, accepting
      loads it and covers its announced tree
- [ ] The same, in the desktop app
- [ ] `escalate` prompts in both, naming the ticket and carrying `p_beyond`; declining
      leaves no `claude` process and an unchanged checkout
- [ ] `escalation_mode(mode="local")` refuses before Laya is asked
- [ ] `decisions.jsonl` carries every decision, with `p_beyond`, `dirty` and the gate's
      answer — `p_beyond: null` for a run never judged
- [ ] `spec.md`'s outstanding list and the README's Known Limit reflect the outcome, with
      the stale probe and `/routing-mode` references gone

## Out of scope

- The gate's human-initiated bypasses (`/yolo`, `HERMES_YOLO_MODE`, `approvals.mode: off`).
  Deliberate, documented, and `make test` already refuses the last one.
- Sandboxing the escalated run: the widest blast radius in the stack, and its own work.
- The classic REPL (`--cli`). Its CLI-panel path is the one already verified, and the
  README now names it a fallback rather than a supported surface.

## Notes

Do not re-create a throwaway probe plugin. That is how this item came to be open twice:
once when the probe was never run, and once when deleting it left half a plugin behind.
The automated half is now a check that cannot be forgotten; what remains is deliberately
manual, because "a prompt appeared on a screen and I answered it" is not a property a test
can hold.
