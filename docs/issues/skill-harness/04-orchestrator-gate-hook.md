# 04: The orchestrator gate hook

Status: done
Type: enhancement
Blocked by: 02

## What to build

A plugin that puts an orchestrator behind the human-approval gate, so the model cannot
start one on the user's behalf.

`plugins/trismegistos/gate/` registers a `pre_tool_call` hook:

- It fires on `skill_view` (and the stacked/aliased forms the loader uses), reads the
  target skill's frontmatter tag from the git-tracked `skills/` tree, and returns
  `{"action": "approve", "message": <one line on what the skill will do>, "rule_key":
  "orchestrator:<name>"}` for an `orchestrator`. Anything else returns nothing.
- **Nesting:** a nested orchestrator passes without a gate when its parent was approved
  earlier in this session *and* the parent's `SKILL.md` body names it. Edges are read from
  `skills/<name>/SKILL.md` only — never `.curated/` or external dirs — and cached per
  session.
- **Resume:** approval is per session, so a run resumed in a new session asks again.
- The gate's own machinery does the rest: `once`/`session`/`always`/`deny`, the
  `[a]lways` allowlist grain from `rule_key`, fail-closed where no human can answer.
- Settings in `gate.yaml` beside `config.yaml`: the tag that gates (`orchestrator`), and
  an off switch.

## Key interfaces

- `hermes_cli.plugins.PluginContext.register_hook("pre_tool_call", cb)`; the callback
  receives `tool_name`, `args`, `session_id`, `turn_id`, `tool_call_id`, `task_id`.
- A `{"action": "approve", ...}` directive routes to `tools.approval.request_tool_approval`
  and a denial, timeout or gate error blocks the call with a message.

## Acceptance criteria

- [x] a model-dispatched `skill_view` of an orchestrator asks the gate; a denial blocks
      the load with a message the agent can act on
- [x] a procedure or rule skill never reaches the gate
- [x] a nested orchestrator named by an approved parent loads without a second gate
- [x] an orchestrator not named by the approved parent asks
- [x] a tag read from `.curated/` or an external dir grants no coverage
- [x] `tests/test_gate.py` covers each of the above with a faked approval callback
- [x] `make test` passes

## Out of scope

- Gating anything other than loading an orchestrator: dangerous commands, writes and
  escalation already have their gates.
- Making the hook ask prettily: the prose before the gate is the agent's job, stated in
  `method`.

## Comments

Built as `plugins/trismegistos/gate/`: `hook.py` (the gate), `sweep.py` (ticket 06's
session-end sweep, registered here because it is the same plugin), `settings.py`
(`gate.yaml`). Enabled in `profile/config.yaml` and added to `scripts/stack.py`'s
`REQUIRED_PLUGINS`, so a gate that is on disk but not enabled now fails `make test`.

Two things worth knowing that the ticket did not say:

- **The yes is observed, not predicted.** A `pre_tool_call` hook never learns the gate's
  answer, so coverage is marked in `post_tool_call`: a call that was blocked never gets
  there, which makes execution itself the evidence of approval.
- **It fails open on a missing skills root.** An absent tree reads every skill as untagged
  and would disable the gate silently; blocking every skill load instead would be worse, so
  it warns once per process (`gate: skills root ... does not exist`) and lets the call
  through. `tests/test_gate.py` holds that behaviour, warning included.

`scripts/check.py` grew a `REQUIRED_HOOK_PLUGINS` loop for it: a plugin that registers no
tools passed the old tool-counting loop whatever state it was in, which for this plugin
would mean the gate quietly not existing. `make check-offline` now reports
`trismegistos/gate: loaded, hooks ['on_session_end', 'post_tool_call', 'pre_tool_call']`.

A skill the user types (`/ship`) bypasses the hook entirely, so its nested orchestrators
ask once; answering `session` at the prompt covers the rest of that run.
