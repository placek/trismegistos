# Skill categories in the harness

Status: done (eight tickets; `make test` 133 passed, full `make check` green on 2026-12-11 including the gate plugin's hooks, the router and the effort shim)

## Problem Statement

The skill tree grew to 35 skills with no stated shape. The same rule lived in two files,
two skills were duplicate entry points to one procedure, names were long and uneven, and
nothing in the harness told the difference between "load this reference" and "start a run
that will spend an hour and write to git". The agent learned which skill to use from six
sentences in `profile/config.yaml` — a file Hermes rewrites on its own, which detaches it
from this checkout.

## Solution

Every skill is a **rule**, a **procedure** or an **orchestrator**, the category lives in
its frontmatter, and the harness treats each shape differently: a rule binds always and
loads when its act arrives, a procedure starts itself, an orchestrator reaches the
human-approval gate before it can load. The reasoning and the rejected alternatives are
[ADR 0001](../../decisions/0001-skill-categories-in-the-harness.md); the ephemeral
workspace the skills share is [ADR 0002](../../decisions/0002-the-scratch-workspace.md).

## User Stories

1. As the user, I want an orchestrator to ask before it starts, so an hour of work and a
   branch are never spent on something I did not order.
2. As the user, I want `/ship` typed by me to start immediately, because asking me to
   confirm what I just typed is noise.
3. As the user, I want one yes to cover the whole tree an orchestrator announced, so I am
   not clicking through three prompts for one decision.
4. As the user, I want a resumed run to tell me where it stands and ask once more.
5. As the user, I want a procedure to run without asking, and to ask only for what it
   cannot decide itself.
6. As the user, I want the standing rules to bind in every session without spending an
   eighth of the context window before work starts.
7. As the user, I want every skill to say which shape it is in one place, so adding a
   skill cannot leave it uncategorised.
8. As the user, I want prose before every gate: what the skill will do, and why.
9. As the user, I want the plan and the decisions for this work under `docs/`.
10. As the agent, I want one home for temporary files and scripts, so nothing is left
    behind and nothing lands in a commit.
11. As the agent, I want a skill's text to cost as little context as it can while keeping
    every rule reachable.

## Implementation Decisions

- `method` is a new rule skill, pinned by `skills.auto_load` beside `verify` and
  `delegate`, carrying the three shapes, the *act -> rule* index, the entry gates and the
  short list of what never happens. `profile/config.yaml` keeps one pointer line.
- The category is `metadata.hermes.tags: [rule|procedure|orchestrator]`, which Hermes
  already parses and prefers over top-level `tags`. `make test` fails when a tag and the
  `skills/README.md` table disagree.
- The gate is a `pre_tool_call` hook in a new `plugins/trismegistos/gate/` plugin,
  returning `{"action": "approve", "message", "rule_key"}` for a `skill_view` of an
  orchestrator-tagged skill. A slash command the human types never reaches the hook, since
  `agent/skill_commands.py` calls `skill_view` as a function.
- Nesting: the hook passes a nested orchestrator when its parent was approved earlier in
  the session **and** the parent's own body names it; edges are derived from git-tracked
  skill bodies and cached per session.
- Work records moved from `.issues/` at the repo root to `docs/issues/`, governed by the `issues` skill
  (plain `Status:` lines, greppable, not individually indexed) while `docs` governs the
  rest of `docs/`. A `wayfinder` roadmap is an **epic** (`epic.md`); `destination`,
  `fog of war`, `frontier` and `decision ticket` keep their names.
- `scratch` is a new rule skill owning the ephemeral workspace:
  `$TRISMEGISTOS_SCRATCH`, defaulting to `/srv/data/projects/.scratch/<session>/` — above
  every checkout, identical on host and in the sandbox, and executable, which `/tmp` is
  not. `on_session_end` moves the session directory to `.scratch/.last/`, one generation.
- Compression runs to two caps: a description at most 160 bytes (paid every turn) and a
  `SKILL.md` at most 6144 bytes (paid per load), with the overflow disclosed into a
  reference file beside the skill rather than deleted. Vendor and `.curated/` skills are
  exempt.

## Security and Data

Assets: the user's Max quota (reachable only through `escalate`), the approval gate
itself, and the repo. Trust boundaries: the model proposes, the human approves; a hook
runs in Hermes' process with full rights. Data classes: none beyond public-class repo
text; the gate carries a skill name and a reason, never a secret.

Top threats and controls: (1) a gate the model can skip — the hook is dispatched by the
harness, not called by the agent, and a gate that errors, denies or times out blocks;
(2) a skill body that claims coverage of an orchestrator it does not own — coverage edges
are read only from git-tracked `skills/<name>/SKILL.md`, never from `.curated/` or
external dirs; (3) a scratch sweep that deletes a path it should not — the sweep touches
only a session-named directory under the scratch root and moves rather than deletes;
(4) a secret in a scratch file — `security`'s handover channels keep values out of the
context, and a secret-bearing file is shredded at once rather than swept.

## Testing Decisions

The seam is `make test` (`tests/test_stack.py` for the repo's consistency rules, a new
`tests/test_gate.py` for the hook). Rules under test: every skill carries exactly one
category tag matching its README row; both indexes match the directories on disk; the
caps hold; the hook asks for a model-dispatched orchestrator, stays silent for a
procedure, passes a nested child of an approved parent, asks again for an unrelated
orchestrator, and blocks when the gate denies. Prior art: `tests/test_escalate.py` fakes
the approval callback the same way.

## Out of Scope

- The full `docs` layout for this repo (`state/`, `log/`, `findings/`, `runbooks/`, the
  pointer block): its own task, [adopt-docs-layout](../adopt-docs-layout.md).
- Rewriting `docs/_archive/review-toolset-2026-10-21.md`, a dated audit kept as history.
- Any change to what a skill decides; this work moves and sizes text, and adds the gate.

## Further Notes

The whole design came out of a grilling session on 2026-12-11; the questions and the
answers that shaped it are in ADR 0001's *Alternatives considered*.
