# A hand-off the user asks for, run in the background

Status: implemented (verify on alpha: the steps under Verification)

## Problem Statement

`escalate` already runs Claude Code natively on this host, in a project checkout, on the
Max subscription, with a scoped shell — but only down one road: a `delegate_task` child
must have failed its acceptance check first, because `failure` is a required argument
(`docs/issues/escalation/spec.md`, decision 3). That precondition is right for an
*escalation*, where the question being judged is "is this beyond the local model", and
judging an observed failure is much easier than predicting one.

It is wrong for the case the user actually has: **"hand this to Claude Code, locally, in
that directory, and tell me how it went."** There is no failure to show, nothing for Laya
to weigh in on, and no ticket needed before the work can start. Today the only way to get
there is to fake a failure or to run `claude` from the terminal — which `profile/config.yaml`
forbids for good reasons (metered billing, no lockout, no decision log).

`docs/decisions/0003-claude-code-as-a-worker.md` already accepted the inversion this needs;
nothing implemented it.

The second problem is time. `escalate` is synchronous and capped at 380 s because Hermes
abandons a sequential tool call at 420 s and does **not** kill the subprocess
(`docs/issues/escalation/01-non-blocking-escalation.md`). Six minutes is enough for a
ticket the local model nearly finished; it is not enough for work handed over whole.

## Solution

A second entry point to the same instrument, launched in the background:

- `claude_task(brief, workdir, ticket?, max_turns?)` — the brief is the user's own words,
  passed through. A ticket is optional, not required.
- Laya is not asked. Nobody is predicting difficulty here: the user decided.
- **The user still confirms**, through the same `request_tool_approval` gate, before
  anything is launched. The prompt names the workdir, the uncommitted-change count and the
  opening of the brief, so consent is informed about what is being handed over and where.
- `claude -p --output-format stream-json` is started with `Popen`, detached into its own
  session, stdout appended to a file under `$HERMES_HOME/escalation/runs/`. The call
  returns a handle immediately.
- `claude_status(run?)` reports progress while it runs (turns taken, the last tool it
  used) and collects the outcome once it exits. `claude_stop(run?)` kills it.
- The existing lockout, run-lock and decision log carry over unchanged in meaning.

## Decisions

| # | question | decision |
|---|---|---|
| 1 | Where it lives | The `escalate` plugin, as `background.py` + `handoff.py`. It is the same instrument: the same stripped environment, workdir roots, lockout, run-lock and decision log |
| 2 | What the task may be | A free-text brief, or a ticket path, or both. A brief is what the user dictated; a ticket is read by Claude Code from its own cwd, as in `escalate` |
| 3 | Who decides | The user, through the approval gate, every launch. Laya is not consulted — there is no failure to judge and no prediction to make |
| 4 | Blocking or not | Non-blocking. `Popen`, `start_new_session=True`, output to a file, handle back at once. The 380 s cap exists only to beat Hermes' tool deadline, and a backgrounded run is not subject to it |
| 5 | Output format | `stream-json`, so a long run has observable progress. `runner.parse`'s reverse line scan already finds the final `result` envelope in JSONL, unchanged |
| 6 | Who holds the run-lock | The `claude` pid, not Hermes'. The lock then dies with the run it names, so a crashed run is taken over rather than wedging the rung |
| 7 | Surviving the session | A run outlives the Hermes session that started it, deliberately. The run record is on disk, so a later session collects it; `claude_stop` is how it is ended. This is where it departs from `escalation/01`, whose criterion was "no claude outlives Hermes" — that criterion assumed a run short enough to wait for |
| 8 | Session policy | `escalation_mode: local` refuses a hand-off too, with the flip named. One switch turns the whole rung off, whichever door the work came through |
| 9 | How many decision lines | Two per run, joined by `run`: `launched` when the gate answered, `ran` when the outcome is known. `escalate`'s one-line-per-decision invariant is untouched |
| 10 | Concurrency | One Claude Code run at a time across both doors, enforced by the existing run-lock. Two of them in one checkout is the failure that makes a half-applied change unreadable |

## What this is not

- Not unattended. Nothing launches without a human answering the gate.
- Not a replacement for `escalate`. The failure-driven door keeps its judge and its
  blocking call; `escalation/01` still decides whether that one goes background too, and
  still wants evidence from `decisions.jsonl` before it does.
- Not a progress stream into the TUI. Progress is a file read on demand — the ceiling
  `0003` already recorded.
- Not sandboxed. The run is a subprocess on the host with the user's privileges, bounded
  by `allowed_tools` and the workdir roots, exactly as `escalate` is.

## Verification

- `make test` — the hand-off tests under `tests/test_handoff.py`.
- `make check-offline` — the plugin loads in the pinned Hermes and registers the three
  tools into the `coding` toolset.
- On alpha, once: ask for a hand-off, decline at the gate, confirm nothing launched; ask
  again, accept, confirm `claude` is running in the right directory
  (`claude_status` shows turns), then collect the outcome and read `git diff --stat`.
- `cat $HERMES_HOME/escalation/decisions.jsonl` — a `launched` and a `ran` line sharing
  one `run` id.
