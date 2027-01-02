# AGENTS.md

The trismegistos stack: llama.cpp router, pinned Hermes, the `trismegistos` profile, the
reasoning-effort shim, and five local plugins (`graft`, `repo`, `escalate`, `gate`, `announce`) --
plus the private ones the named profiles carry, among them the robot `stackchan` registers
as the `buddy` platform. See [README.md](./README.md) for how the parts fit.

## This checkout is live

`make install` symlinks the running agent's home straight into this repo:

| path | effect of editing it |
|---|---|
| `skills/` | the running agent's skills — a saved `SKILL.md` is live next time it loads |
| `plugins/` | Hermes loads these; a Python change needs a new session |
| `profile/config.yaml`, `profile/SOUL.md` | take effect **next session**, not this one |
| `llama/presets.ini` | read at router start; `make install` restarts a running router |

So a broken `SKILL.md`, `plugin.yaml` or plugin module breaks the agent editing
it. After touching any of them:

```sh
make test           # the graft plugin and the stack-consistency rules
make check-offline  # plugins load in the pinned Hermes, tools visible, profile wired
```

Couplings a change must keep in step:

- `llama/presets.ini` and `profile/config.yaml` agree on the context size,
  slot count, KV cache types, `--fit` placement, and that every `base_url`
  names the effort shim's port rather than llama.cpp's.
  `scripts/stack.py` holds the rules; `make test`
  runs them on the repo, `make check` on the install. A mismatch there fails
  only at runtime, often silently, so fix what they report rather than
  loosening a rule.
- Plugin tools register into the `coding` toolset. Under
  `agent.coding_context: focus` Hermes collapses tools to that toolset, so a
  tool registered anywhere else silently vanishes.
- **Hermes writes `config.yaml` too, and the write detaches this repo.**
  `hermes plugins enable/disable` and `hermes model` switches rewrite the file
  atomically (`pm/publication.py` → `durable_write_bytes`), which replaces the
  symlink with a regular file. Nothing breaks and nothing complains: the detached
  copy is valid, the agent keeps working, and every later edit in this repo does
  nothing. `make check` now fails on it; the fix is to port the change into
  `profile/config.yaml` by hand and `make install` to relink.
  Two consequences worth keeping in mind when editing that file:
  - **Put no comments inside `plugins.enabled` / `plugins.disabled`.** Those lists
    are rewritten as `sorted(selection)`, and a replaced sequence cannot carry
    comments that were attached to its items — notes between entries are deleted.
    They belong above the key, which is where they now are.
  - **Keep both lists in sorted order**, so a rewrite by Hermes is a no-op diff
    and the only thing left to port is the entry that actually changed.

## Writing a skill

`skills/<name>/SKILL.md`, YAML frontmatter with `name` (matching the directory)
and `description`; reference files sit beside it. Decide first which of the three
shapes it is — rule skill, procedure, orchestrator — and which concern it owns:
[`skills/README.md`](./skills/README.md) holds the categories and the ownership
table, and the new skill goes in both tables, plus the README's skill index.
Load `authoring` before writing one — it covers the description wording
that decides whether the skill ever fires, and `SKILL-MECHANICS.md` beside it
covers frontmatter. A skill with steps is written in the strict format
(`STRICT-FORMAT.md` there), and an existing one is converted by `MIGRATING.md`.

Two names to avoid: anything Hermes already owns as a built-in command (that is
why `handoff` became `handover`, and why `review`, `status` and `plan` became
`audit`, `recap` and `schedule`), and a name already in `skills/`. Aliases count
and a retired name stays reserved, so check rather than guess:
[docs/findings/a-skill-name-hermes-already-owns.md](./docs/findings/a-skill-name-hermes-already-owns.md).

That is the hand-authored path. The agent's own skills (`skill_manage`, and the
background review that writes as `actor: curator` in the ledger) land in
`skills/.curated/` instead: gitignored, absent from the README index, and aged
out by the curator. They are curator-managed because `skills/.usage.json` marks
them `created_by: agent`, not because of where they sit — so a skill promoted
out of `.curated/` into `skills/<name>/` needs `curator pin <name>` or the
curator archives it out of the checkout after 30 unused days.

## Discovery traps

Skill and plugin discovery do **not** behave the same way:

- **Skills** are found with `Path.rglob("**/SKILL.md")`, which refuses to
  descend into symlinked directories. A symlink *inside* a skills root finds
  nothing; only the root itself may be a link.
- **Plugins** are found with `iterdir()`, which follows symlinks fine.

A skill that does not appear in `skills list` is usually this, a `name` that
disagrees with its directory, or invalid frontmatter YAML.

## Conventions

Issues are markdown in `docs/issues/`, committed with the code (layout and states: the
`issues` skill); finishing one changes its `Status:` line rather than deleting the file. Commits use an imperative
subject and a body explaining why, not what.
