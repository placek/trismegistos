# Claude Code as the rung above the local model

Status: done (2026-12-20: the `escalate` door described here was removed; the hand-off doors live on, see [../handoff/spec.md](../handoff/spec.md))

> **Superseded in part.** What was built here -- the failure-driven `escalate` tool with a Laya judge, `escalation_mode`, `escalation_status` -- is gone. Delegation is now a card for `claudius` first and `heavy` second (`claude_card`, `heavy_card`), always behind the user's yes. The run machinery, the gate, the lockout and the ledger from this spec are still in use.

## Problem Statement

`chore/qwen-only` reduced the stack to one local model with a reasoning-effort shim as its
only companion. That was the right direction and it went one step too far: it left
`SOUL.md` telling the agent there was *"nowhere to escalate: no stronger model, no paid
rung, nobody to hand the hard one to"*, so a task genuinely beyond a 27B at IQ3_S had
nowhere to go but back to the user.

The previous answer to this — a judged, ledgered three-rung ladder — was deleted in
`bedf95b` for good reasons: a judge nobody could calibrate, a SQLite ledger serving only
that judge, and Claude Code as the *default* worker rather than the exception.

## Solution

One rung above the local model, reached deliberately rather than routed to:

- The local `delegate_task` child always goes first. **A failed acceptance check is the
  only thing that makes escalation available.** Judging a failure that happened is a much
  easier question than predicting one from a brief, which is precisely what the deleted
  judge could never do reliably.
- Laya advises, via a second question on the effort shim's existing `POST /judge`. It does
  not decide.
- **The user decides**, through Hermes' human-approval gate — the same gate that guards
  Tier-2 dangerous shell commands, which the model cannot compute around or skip.
- `claude -p` then runs headless in the ticket's checkout, on the subscription, with a
  scoped shell and a timeout that keeps it inside Hermes' tool deadline.
- State is two files: a lockout, and an append-only decision log. No ledger.

## Decisions

| # | question | decision |
|---|---|---|
| 1 | What invokes Claude Code | `claude -p --output-format json --permission-mode dontAsk`, `cwd` = the checkout |
| 2 | Who decides to spend quota | Laya proposes, the user confirms through the approval gate. A refusal is final for that ticket |
| 3 | When escalation becomes available | Only after a local attempt failed its acceptance check; `failure` is a required argument |
| 4 | What is recorded | A limit lockout, and one JSONL line per decision. Not a ledger, not a report |
| 5 | What Claude Code is given | The `docs/issues/` ticket's path. It reads the file from its own cwd; nothing is inlined, nothing from the conversation |
| 6 | Where the gate lives | Hermes' `request_tool_approval`, not a token the plugin invents — a token is computable by a model with a shell |
| 7 | Sync or async handler | Synchronous, because `_run_async` caps an async handler at a hardcoded 300 s — below this plugin's own 380 s timeout. **Not** because of the thread-local callback: measured, the gate prompts from a worker thread too |
| 8 | How long a run may take | 380 s, under Hermes' 420 s tool deadline, because past it the subprocess is abandoned rather than killed |
| 9 | What shell it gets | Scoped `Bash(...)` rules. The run is on the host, unsandboxed, unlike everything the orchestrator runs itself |
| 10 | Session policy | `/routing-mode local` \| `auto` \| `claude`. No mode skips the user |

## What this is not

- Not a ladder. There is no chain, no next rung, and no retry policy: a refusal leaves the
  orchestrator with a tighter brief or the work inline, and it says which.
- Not automatic. Nothing escalates without a human answering a prompt.
- Not calibrated. `BEYOND_THRESHOLD` is a guess; the decision log is what retires it.

## Verification

Done: `make test` (88), `make check`, and `/judge` separating 0.476 (a typo fix that
failed) against 0.570 (a migration that ran out of context) — recorded in
`effort/README.md` with the caveat that 0.09 apart is weak.

Outstanding, all of it needing a live TUI session:

1. Confirm the TUI sets the approval callback on the thread a plugin tool is dispatched
   on. The throwaway probe this used to name (`plugins/trismegistos/probe/`) was deleted
   on 2026-10-21 with this item still open, so it is now
   `02-prove-the-tui-gate.md`, which asks for a test rather than another throwaway.
2. Walk the path once: a ticket a 27B will fail, let the child fail, decline the proposal
   and confirm nothing ran, then accept and confirm `claude -p` executes in the right
   directory.
3. `cat $HERMES_HOME/escalation/decisions.jsonl` — both decisions present, with
   `p_beyond`, `dirty` and the gate's answer.
4. `escalation_mode(mode="local")` — the `/routing-mode` skill that used to set this is
   gone — then confirm a proposal refuses before Laya is asked.

## Verified against the real gate (headless, 2026-10-21)

Driven outside the TUI with the real `request_tool_approval` and the real `/judge`, with
`bin` pointed at a fake `claude` so no quota could be spent either way:

- **Fail-closed is real, not assumed.** With no interactive context the gate logged
  *"no interactive user/gateway present; BLOCKED (fail-closed)"*, `escalate` returned
  `refused`, and the fake binary was invoked **zero** times. So the failure mode when the
  gate cannot reach anyone is "escalation never works", not "escalation runs unasked".
- **The thread does not matter; the 300 s cap does.** `_presence()` reports no approval
  callback on either the main thread or a worker, yet the gate prompts from both —
  `_is_interactive_cli()` reads stdin directly rather than going through the thread-local.
  So the original argument for synchronous handlers was wrong. The surviving one is
  `model_tools._run_async`'s hardcoded `future.result(timeout=300)`, which would abandon an
  async handler before its 380 s subprocess finished.
- **The prompt renders, from a plugin tool, in a synchronous handler.** With
  `HERMES_INTERACTIVE=1` the CLI gate drew its card:

      ⚠️  DANGEROUS COMMAND: Run Claude Code on the Max subscription for ticket
      docs/issues/f/01-trivial.md, which the local model already failed. It gets an
      unsandboxed shell in that checkout. Laya puts P(beyond the local model) at
      0.55, at or above the 0.50 threshold. The checkout has 1 uncommitted
      change(s) it may edit on top of. Failing check: FAILED tests/test_x.py::test_y
          <escalate> (plugin approval rule)
          [o]nce  |  [s]ession  |  [a]lways  |  [d]eny

  All four pieces of consent information are there: which ticket, that the shell is
  unsandboxed, Laya's number against its threshold, and the dirty-tree count. With no TTY
  it took the default — **deny** — and again nothing ran.
- **The rule_key is per-ticket**, as intended: `plugin_rule:escalate:docs/issues/f/01-trivial.md`.
  One `[a]lways` cannot blanket-authorise every future escalation.
- **`/routing-mode local` refuses before Laya is asked** — the decision line for that run
  has `p_beyond: null`, which is the proof it was never consulted.
- **The decision log records what it should**: `p_beyond` 0.548, `threshold` 0.5, `dirty` 1,
  and the commit sha.

**What this does not prove.** This reached the *CLI* prompt renderer. The profile runs
`display.interface: tui`, which routes through `tui_gateway`, and whether that sets the
approval callback on the thread that later dispatches a plugin tool is still untested. The
probe that was to answer it in one session was deleted before it ever ran, so this is
still open: `02-prove-the-tui-gate.md`. It remains a low-stakes confirmation rather than
the thing the design rests on — `escalate` fails closed, so an unreachable gate means
escalation refuses rather than runs.

## Further notes

The one thing the first real limit hit buys is the wording: `LIMIT_PATTERN` and the reset
shapes were written against the interactive CLI and the `-p` wording is undocumented.
`lockout.json` keeps the raw text for exactly that repair.

`01-non-blocking-escalation.md` is the only follow-up, and it is deliberately not started:
the six-minute cap is a real limit but the evidence that it binds has to come from the
decision log first.
