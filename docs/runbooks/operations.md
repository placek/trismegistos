---
type: runbook
status: current
updated: 2026-12-15
---

# Day-to-day operations

Where to launch things, how to get a change made, and how the live checkout
behaves.

## Where to launch it

- **The agent itself** — talk to it on Telegram (the connected platform) or
  from a local session. It runs from the pinned Hermes with the
  `trismegistos` profile.
- **Hermes Desktop** — the desktop app is driven through `hermesctl`
  (gateway RPC, deep links, synthetic key events). Measured surfaces and
  verdicts per action:
  [../findings/hermes-desktop-control-surfaces.md](../findings/hermes-desktop-control-surfaces.md).
- **The router and shim** — systemd units, installed by `make install`;
  start/stop them from a host shell, not from the sandbox.

## Getting a change made

The house pipeline (the `ship` orchestrator, started through the approval
gate):

1. **Grill** — the idea is grilled into a spec (`docs/issues/<name>/spec.md`).
2. **Tickets** — the spec is cut into tracer-bullet tickets, each with an
   exact acceptance command.
3. **Implement** — small, surgical edits inline; anything bigger goes to one
   `delegate_task` child at a time, handed the ticket path.
4. **Verify** — the acceptance command is run and read by the parent; the
   child's "done" is a claim.
5. **Document** — a `docs:` commit (log entry, finding, status update).

A failed child check parks the work (`git stash`), then one of: a tighter
brief, the work inline, or a proposed escalation (the gate decides; the
agent never takes the rung itself).

## Using graft

Before exploring a repo, wire it: call `graft_wire` (it commits only its own
files — `AGENTS.md` graft section and `.mcp.json` — and refuses to mix with
uncommitted work). Then read the code through the graph: `graft map`
(orientation), `ask` (a question), `callers` (who calls this), `skeleton`
(the shape of a module). Hand re-exploration is the fallback, not the
default.

## Changing a skill, plugin or profile

The checkout is live ([../../AGENTS.md](../../AGENTS.md)):

- `skills/<name>/SKILL.md` — live next time the agent loads it. Load the
  `authoring` skill before writing one.
- `plugins/` — a Python change needs a new session.
- `profile/config.yaml`, `profile/SOUL.md` — effective next session.
- `llama/presets.ini` — read at router start; `make install` restarts a
  running router.

After touching any of them: `make test` and `make check-offline`.

**The detached-config trap:** Hermes rewrites `config.yaml` atomically on
plugin/model changes, replacing the symlink with a regular file. Nothing
breaks and nothing complains — later edits in the repo do nothing. `make
check` fails on it; the fix is to port the change by hand and `make
install` to relink. Keep the `plugins.enabled`/`plugins.disabled` lists
sorted and comment-free (Hermes rewrites them as a sorted set).

## Tuning the model

Model settings live in `llama/presets.ini` (context size, slot count, KV
cache types, `--fit` placement). The stack-consistency rules
(`scripts/stack.py`) require `presets.ini` and `profile/config.yaml` to
agree on context size and slot count, and every `base_url` to name 8090.
A mismatch fails only at runtime, often silently — fix what the rules
report rather than loosening a rule.

Context budget: the model is 27B with 128k context. Keep working sets under
roughly 20% of context when a task can be cut; work that does not fit is
ticketed, not stuffed.
