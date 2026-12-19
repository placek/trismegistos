---
type: state
status: current
updated: 2026-12-17
---

# Architecture

How a turn of work moves through the stack, and where each part lives.

## How work flows

```
you: a loose idea
  |
  v
the agent (27B, local) -- grills the idea into a spec, cuts tickets
  |
  +--> small, surgical edits ----------------------------+
  |                                                      |
  +--> anything bigger: one delegate_task child at a     |
       time, a ticket, a clean context, this same model  |
  |                                                      |
  +--> the child fails its check: the Laya classifier    |
       (421M, typed-decisions) reads the failure, asks   |
       how far past a child the work is, and the answer  |
       reaches the user as a gate. A yes spends Claude   |
       Code on the user's subscription. Never decided    |
       by the agent, never by a prediction.              |
  |                                                      |
  +--> you ask for Claude Code yourself: claude_card    |
       hands it a brief as a card for the `claudius`     |
       profile, still your yes at the gate -- carried to |
       the worker as a one-time token, because a         |
       dispatched session has nobody to ask. kanban_await|
       blocks the turn on it, 380s at a time, and a card |
       you stop waiting for is read out loud when it     |
       closes. claude_task is the same run with no card. |
  |                                                      |
  v                                                      v
verified work --> a docs/ entry (log, finding, spec) --> a commit
```

Every rung is the same model except the Claude Code runs, and every rung's
"done" is a claim until the acceptance command has been run and read -- by the
agent itself, whichever door the work went out of.

## What comes back out loud

The robot on the desk (`buddy`, a gateway platform) answers questions. Three
things go the other way, without being asked for: a long piece of work that
finished, a decision that has been waiting twenty seconds for an answer, and a
Claude Code hand-off that has stopped working -- which nothing else notices until
`claude_status` is polled. Each leaves as one spoken sentence through
`POST /announce` on the platform's own socket, so it works from the gateway, the
TUI and the desktop app alike; whether the robot may say it right now is decided
on the robot's side. Spec:
[../issues/announce/spec.md](../issues/announce/spec.md).

## Two entrypoints

You reach this stack through two profiles. **`trismegistos`** is the work: code,
the kanban, and Paweł's own data — mail and the calendar (neither of which can
write), plus the journal, which it both reads and writes. **`buddy`** is the robot
at the desk: the same three capabilities, read-only, answering out loud in about
two seconds.

The difference between them is one switch, not a topology: `read_only: true` in
buddy's own `diurnus.yaml` means `diurnus_note` is never registered there. A model
running with `enable_thinking: false` can say what is on today; it cannot write
into the day.

The journal itself is a git repository of `[x]it` files synced with a phone. Its
checkout is mounted into **no** container, and every container has an empty
directory mounted over the path: the plugin runs host-side in the gateway, so the
tools are the access and a shell is not.

Spec: [../issues/profiles/spec.md](../issues/profiles/spec.md); the journal's own
reader and writer: [../issues/diurnus/spec.md](../issues/diurnus/spec.md).

## The effort shim

The profile's `base_url` names the shim (8090), not llama.cpp (8088). The shim
forwards every request to the model and, per request, asks Laya to score the
turn; the score sets the reasoning effort (medium or xhigh). The per-request
`P(hard)` is logged to the journal, not a file. Thresholds are environment
knobs (calibrated manually from the journal); Laya itself is static — it does
not learn. Tuning: [../runbooks/effort-shim.md](../runbooks/effort-shim.md).

## Graft

`graft` builds a code graph over the checkout the agent works in and exposes
`graft map`, `ask`, `callers` and `skeleton` as tools. A new project gets
wired by calling `graft_wire` before exploring the repo; the wiring commits
only its own files and refuses to mix with uncommitted work. Committed
2026-12-11 as `8851885` (MTP enabled for the router; see the Make targets
runbook for the pinning procedure).

## Layout

| path | what it is |
|---|---|
| `Makefile` | the stack: router, shim, units, install, checks |
| `llama/` | the router: `presets.ini` (model settings), `start.sh` (startup env) |
| `effort/` | the shim: `server.py` (the OpenAI-compatible proxy), `laya_judge.py` (the classifier), `venv/` (its own venv) |
| `profile/` | the agent's profile: `config.yaml`, `SOUL.md`, `skills/`, `plugins/` |
| `profiles/` | the named roles: `heavy`, `buddy`, `claudius` |
| `skills/` | hand-authored skills (the agent's own live under `.curated/`) |
| `plugins/` | `announce`, `escalate`, `gate` and `graft`, plus the private ones each named profile carries |
| `systemd/` | unit templates (`.in` files) for router and shim |
| `docs/` | decisions, log, findings, state, runbooks, issues |
| `tests/` | stack-consistency rules and plugin tests |
| `scripts/` | `stack.py` (the consistency rules) and friends |

## The sandbox

The agent's terminal runs in a docker container, not on the host. Three named
exceptions are mounted in (a writable `/tmp`, the per-user runtime dir, and
the systemd private dir); everything else the agent needs goes through the
host. The decisions behind each exception:
[../decisions/0005-the-sandbox-with-named-exceptions.md](../decisions/0005-the-sandbox-with-named-exceptions.md);
operational notes: [../runbooks/sandbox.md](../runbooks/sandbox.md).
