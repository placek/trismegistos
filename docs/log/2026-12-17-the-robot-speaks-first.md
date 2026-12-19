---
type: log
status: done
updated: 2026-12-17
---

# 2026-12-17 — the robot speaks first

Spec: [../issues/announce/spec.md](../issues/announce/spec.md). The robot could
only ever answer; now three things reach the room without being asked for.

## What changed

- `plugins/trismegistos/announce/` — a new plugin, one trigger per module.
  `work.py` is the `announce_done` tool plus the floor it is refused below
  (600 s and 25 tool calls in the current stretch, both required); `decisions.py`
  is the `on_human_input_request`/`on_human_input_resolved` pair, scheduled 20 s
  out and cancelled if the answer arrives first; `runs.py` is a watcher over
  `$HERMES_HOME/escalation/runs/` that announces a Claude Code hand-off which has
  stopped; `client.py` is the one socket out; `lines.py` is what gets said.
- `plugins/private/stackchan/announcer.py` — the robot's side: a cooldown, a
  dedupe key, and a turn in flight waited out rather than spoken over.
- `plugins/private/stackchan/http_api.py` — `POST /announce`, the way in. The
  firmware never calls it.
- `plugins/private/stackchan/audio.py` — `import json`, which was missing.
- `profile/config.yaml`, `scripts/stack.py`, `scripts/check.py` — the plugin
  enabled and both checks taught about it, tools and hooks.

## What was learned

**Every spoken line outside an auto-TTS reply was already broken.**
`audio.synthesize` parses the speech engine's answer with `json.loads` and the
module never imported `json`. The `NameError` escapes its own
`except (OSError, ValueError)`, so `stackchan_say` raised instead of speaking and
the adapter's fallback — "the one guarantee the old bridge made that Hermes does
not: a turn that produced words always produces speech" — raised inside `send`.
Found by reading the function this feature wanted to reuse, not by using it.

**The adapter is reachable from one process, and the work happens in the others.**
One gateway serves all five profiles, so an in-process call would have worked from
a Telegram session and from the robot itself. It would have been silent from the
TUI, from the desktop app's backend and from `hermes -p`, which is where most of
the long work actually runs. That is why the way in is a socket. The realisation
came from `gateway_state.json`'s `served_profiles` plus `ss -ltnp` showing 8701
owned by the gateway pid — one process, five profiles, and no way for a sixth to
join it.

**Hermes already had the hook this needed, under a name nothing in the repo used.**
`approval/human_input_hooks.py` fires at *every* point the agent blocks on a
person — the dangerous-command gate, this repo's own orchestrator gate, `clarify`,
sudo, MCP elicitation — with a matching `resolved` and the same `request_id`. The
delay-and-cancel behaviour the robot wanted is a direct consequence of having both
halves: without `resolved` there would have been no way to stay quiet about a
prompt somebody answered immediately.

**A finished background run cannot be recognised by its pid.** `background.py`
already documents why (a reaped child is a zombie that answers `kill 0` forever,
and an unreaped one is worse), so the watcher reads the transcript's `result`
envelope instead. The pid route would have looked right in every test and reported
every run as still working on the live gateway.

## What is not covered

Whether anybody is actually at the desk. The only liveness visible from here is
the `/commands` poll, and the poller is buddy's bridge, which keeps polling with
the figurine unplugged — so the check was left out rather than written to mean
something it does not. See [../state/known-limits.md](../state/known-limits.md).
