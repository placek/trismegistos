---
type: state
status: current
updated: 2026-12-20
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
  +--> small, surgical edits: done inline, then verified ------+
  |                                                            |
  +--> anything bigger: a card, never a child process          |
  |      claudius first   claude_card  -> Claude Code on the   |
  |                       subscription, in the checkout        |
  |      heavy second     heavy_card   -> Claude on the        |
  |                       metered API, when claudius failed,   |
  |                       is locked out, or the work is        |
  |                       thinking over text                   |
  |    each card asks YOU first (one yes, one card);           |
  |    claude_card's yes travels to the worker as a            |
  |    one-time token, because a dispatched session has        |
  |    nobody to ask. kanban_await blocks the turn on it,      |
  |    380 s at a time; a card you stop waiting for is         |
  |    read out loud when it closes. claude_task is the        |
  |    same Claude Code run with no card, in the background.   |
  |                                                            |
  v                                                            v
verified work --> a docs/ entry (log, finding, spec) --> a commit
```

The receiver cuts the feature branch the brief names and commits its own work there; the
orchestrator re-runs the acceptance command and reads the diff, because a receiver's "done"
is a claim whichever door the work went out of. Nothing is judged by a classifier any more:
whether work leaves is the orchestrator's call and the user's yes. Why a card and not a
child: [../decisions/0006-a-profile-per-role-and-two-boards.md](../decisions/0006-a-profile-per-role-and-two-boards.md),
seventh amendment.

## Surfaces

The Desktop app is primary, Telegram secondary, the TUI occasional, the robot a read-only
voice. Every plugin tool registers into the `coding` toolset, which every surface keeps;
that is why `claude_card`, `heavy_card` and `kanban_await` are plugin tools, not Hermes'
own `kanban_*` tools, which sit in a toolset only the TUI's wrapper pin adds back.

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
the cards, and Paweł's own data — mail and the calendar (neither of which can
write), plus the journal, which it reads and writes (`diurnus_note` appends,
`diurnus_edit` and `diurnus_drop` change or remove an entry already there; ticking a task
off and putting one into today stay in the app). **`buddy`** is the robot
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

`graft` builds a code graph over the checkout the agent works in. The plugin provides
one tool, `graft_wire`; `graft map`, `ask`, `callers` and `skeleton` are the CLI inside the
sandbox. A new project gets wired by calling `graft_wire` before exploring the repo, on a
feature branch: the wiring commits only its own files, refuses to mix with uncommitted work,
and refuses outright on the base branch.

## Repositories

Repos live in `/srv/data/projects/<org>/<repo>`; a session works in one at a time, and its
folder is the session's cwd. `repo_select` (`/repo <words>`) scans that tree and moves the
session (and its Desktop Project) into a repo; the move lands when the turn ends. A session
that never selects one stands in the projects root, which is fine for questions, planning
and the journal and is not a place to edit. Repos elsewhere, nested deeper or symlinked are
not scanned. Spec: [../issues/repo/spec.md](../issues/repo/spec.md) (not yet run in a live
Desktop).

## Layout

| path | what it is |
|---|---|
| `Makefile` | the stack: router, shim, units, install, checks |
| `llama/` | the router: `presets.ini` (model settings), `start.sh` (startup env) |
| `effort/` | the shim: `server.py` (the OpenAI-compatible proxy), `laya_judge.py` (the classifier), `venv/` (its own venv) |
| `profile/` | the agent's profile: `config.yaml`, `SOUL.md`, `skills/`, `plugins/` |
| `profiles/` | the named roles: `heavy`, `buddy`, `claudius` |
| `skills/` | hand-authored skills (the agent's own live under `.curated/`) |
| `plugins/` | `announce`, `escalate`, `gate`, `graft` and `repo`, plus the private ones each named profile carries |
| `systemd/` | unit templates (`.in` files) for router and shim |
| `docs/` | decisions, log, findings, state, runbooks, issues |
| `tests/` | stack-consistency rules and plugin tests |
| `scripts/` | `stack.py` (the consistency rules) and friends |

## The sandbox

The agent's terminal runs in a docker container, not on the host. Mounted in: the projects
tree, the private extract root, read-only Downloads and Documents, the git config, and the
gpg-agent and ssh-agent sockets (so a commit is the operator's and signing works), with the
journal's path masked by an empty directory. The authoritative list is `docker_volumes` in
`profile/config.yaml`; the older three-exception wording lives on in decision 0005, whose
amendments carry the rest. Everything else the agent needs goes through the host. The decisions behind each exception:
[../decisions/0005-the-sandbox-with-named-exceptions.md](../decisions/0005-the-sandbox-with-named-exceptions.md);
operational notes: [../runbooks/sandbox.md](../runbooks/sandbox.md).
