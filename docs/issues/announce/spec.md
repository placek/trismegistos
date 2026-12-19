# Three things the robot says without being asked

Status: implemented (verify on alpha: the steps under Verification)

## Problem Statement

The robot on the desk is an answering machine. buddy's bridge posts a clip, Hermes
transcribes it, the agent answers, auto-TTS speaks the answer: one turn, started by a
person, every time. `stackchan_say` is the only line the agent can speak that is not an
answer, and it is only reachable from inside a turn the agent is already running —
"the agent's own `stackchan_say` needs a turn to run inside, and a turn needs somebody to
speak" (buddy `bridge/app.py:918`).

So everything the stack learns while nobody is talking to it stays on a screen. Three cases
are worth more than that, and each is worth it for a different reason:

1. **A long piece of work finished.** The person who asked for it left the keyboard,
   because that is what you do when something takes twenty minutes. Nothing tells them it
   is over.
2. **A decision is waiting.** The agent is blocked on a yes, or on a closed question, and
   the gate is drawn on a surface nobody is looking at. The work stops for as long as the
   person is away — which is the exact case where the robot being in the room is the only
   channel that reaches them.
3. **A Claude Code hand-off stopped working.** `claude_task` detaches on purpose: the call
   writes a record and returns, and the outcome waits for `claude_status`
   (`docs/issues/handoff/spec.md`). The consequence, stated plainly in
   `escalate/background.py`, is that **when the run ends, nothing happens**. No hook fires,
   no session wakes, no message is sent. An hour of Claude's work sits finished until
   somebody thinks to ask.

The uncomfortable half of this is restraint. A figurine that comments on every edit is
unplugged within a day, so the specification is as much about what must NOT be said.

## Solution

One plugin for the triggers and the wording (`plugins/trismegistos/announce/`), one module
on the robot's side for whether the room can take a sentence right now
(`plugins/private/stackchan/announcer.py`), and one socket between them.

### Decision 1 — the way out is HTTP, not a Python call

`POST /announce` on the `buddy` platform's own socket (`127.0.0.1:8701`), authenticated by
the same `X-Buddy-Token` as everything else the platform serves.

An in-process call into the adapter was the obvious design and it is wrong. One gateway
process serves all five profiles (`served_profiles` in `gateway_state.json`), so the
adapter is reachable from a Telegram session — but **a TUI session and the desktop app's
backend are other processes**, and so is a cron job, and so is `hermes -p`. That is where
most of the work worth announcing happens. A socket reaches the robot from every one of
them; an import reaches it from one.

Not the bridge's `/api/clip` on 8700, which also takes audio from anywhere: it wants a
finished WAV, it is documented there as the operator's diagnostic way in, and it bypasses
the platform's turn window — which is precisely the thing that decides whether speaking now
is rude.

### Decision 2 — the agent decides "done", the harness decides "long"

`announce_done(text)` carries the agent's own sentence, because nothing in the harness knows
a task is finished: a turn that ends is not a task that ended, and a tool that returned 0 is
not a check that passed. This is the same division `record_outcome` already rests on — "the
verdict exists only in the orchestrator's head" (`escalate/outcomes.py`).

But "a longer task" left to a model is whatever it feels like, so the tool is **refused below
a measured floor**: 600 s and 25 tool calls in the current stretch, both required. A long wait
with two calls in it is a model thinking; thirty greps in ninety seconds is a model searching.
The refusal reports the measurement and the floor, so an agent that tried early learns why.

A stretch begins at the first tool call after the session opened or after the last
announcement — deliberately not "a turn", because the work this is for (grill, tickets,
implement, verify) spans many turns, and a per-turn window would never reach the floor on the
turn that actually finishes.

### Decision 3 — a waiting decision is announced late, or not at all

`approval/human_input_hooks.py` already fires `on_human_input_request` immediately before
**every** point Hermes blocks on a person — the dangerous-command gate, this repo's
orchestrator gate, the agent's own `clarify` questions, a sudo password, an MCP elicitation —
and `on_human_input_resolved` exactly once when the wait ends, with the same `request_id`. No
model discipline is involved and no prompt can be missed.

The line is scheduled **20 seconds out and cancelled if the answer arrives first**. Announcing
on open would speak over every approval answered in two seconds by somebody already watching
the screen, which is most of them. What survives the delay is, by definition, a prompt sitting
unnoticed.

The wording says what KIND of answer is wanted and nothing about the question. `prompt` is
force-redacted upstream and is not read here anyway: a command read aloud in a room is a
different privacy decision from a command drawn on the screen of the person who typed it.

A session on the `buddy` platform is skipped: the gateway already draws that prompt through
this same speaker.

### Decision 4 — a finished hand-off is found in the files, never by its pid

A watcher thread in the gateway reads `$HERMES_HOME/escalation/runs/*.json` every 20 s.

- **Finished** means the transcript's last JSON object is the `result` envelope — the same
  envelope `runner.parse` reads, whose `is_error` also says how it went. A run killed before
  it printed one is never announced, which is honest: there is no evidence it finished, and
  `claude_status` says so better than a robot can.
- **Never the pid.** `background.py` documents the trap: a child this process launched stays a
  zombie until its `Popen` is reaped, and a zombie answers `os.kill(pid, 0)` forever. A run
  would read as working for as long as Hermes lived.
- **A claim file per run, `O_EXCL`.** The plugin loads in every process that uses the profile,
  so a TUI session could start a second watcher; the claim makes that harmless instead of
  duplicated, and it survives a restart.
- **Stale runs are claimed in silence** (`stale_s`, 1 h). Otherwise enabling the plugin, or a
  gateway that was down all afternoon, walks into the room and recites history.

### Decision 5 — the robot's side owns "not now"

Everything about *whether a sentence may be said at this moment* is decided in the gateway,
where the robot is: a cooldown (45 s), a dedupe key, and a turn in flight — which it **waits
out** for up to 30 s rather than speaking over, because Hermes may be answering somebody
through this same speaker. Past the wait it speaks anyway: a turn can hold the window for its
whole `turn_ttl_s`, and news nobody hears is worse than news that arrives in a gap.

Every refusal is a `200` with a reason, not a 4xx. The caller is a trigger with no retry loop,
and "cooldown" is the policy working.

### What is deliberately not done

**No check that anybody is at the desk.** The only liveness this process can see is the
`/commands` poll, and the poller is buddy's bridge, which keeps polling with the figurine
unplugged. A check on it would read as "the robot is away" and mean "the bridge is up" — the
kind of check that silently disables a feature for a week. What reaches an empty room is one
clip, and clips are one-shot and bounded.

**No summary of what Claude did.** The announcement says a run finished and whether it ended
well. The outcome is collected by `claude_status`, which is where a verdict belongs; a robot
summarising a transcript it has not read would be the one unverified claim in the stack.

## Verification

On alpha, after `make install` and a gateway restart (a Python plugin change needs a new
session):

1. `curl -s -X POST localhost:8701/announce -H 'Content-Type: application/json' -d
   '{"text":"Test, jeden dwa trzy.","kind":"manual"}'` → `{"spoken": true, ...}` and the
   robot says it.
2. Repeat within 45 s → `{"spoken": false, "reason": "cooldown", "wait_s": ...}`.
3. Ask the agent for something gated (`/ship`, or any command behind the approval gate) and
   do not answer it. After 20 s the robot says `Czekam na twoją zgodę.`; answering inside
   20 s leaves it silent.
4. `claude_task` a short brief, then wait. Within ~20 s of the run finishing the robot says
   `Claude skończył pracę nad …`, and a claim file appears in `$HERMES_HOME/announce/`.
5. `announce_done` early in a session is refused with the measurement and the floor in the
   answer.

Offline, in the repo: `make test` (the policy, the floors, the watcher, the wording, and the
socket contract against a real `DeviceAPI` on an ephemeral port) and `make check-offline`
(the plugin loads in the pinned Hermes, `announce_done` is in the `coding` toolset, all four
hooks registered).

## Settings

`$HERMES_HOME/announce.yaml` (the triggers) and the `announce:` block of
`$HERMES_HOME/stackchan.yaml` (when the robot may speak). Defaults and the reasoning behind
each number live in `announce/settings.py` and `stackchan/announcer.py` respectively.
