# 06: The scratch workspace

Status: done
Type: enhancement
Blocked by: 02

## Where it stands now

Five skills legislate temporary artefacts, each differently: `deepen` writes its report to
`$TMPDIR`, `handover` to "the temporary directory of the user's OS", `prototype` puts
throwaway code beside the real code under a warning name, `diagnose` stands up a harness
and tags its logs `[DEBUG-…]` for a grep-and-delete pass, `branching` keeps `scratch/`
branches, and `sources` has one sentence about ephemeral extracts. Meanwhile `/tmp` in the
sandbox is mounted `noexec`, and the container is long-lived, so `/tmp` leftovers survive
sessions invisibly.

## What to build

A rule skill that owns the ephemeral workspace, and a sweep that leaves no trace.

- `skills/scratch/SKILL.md`, tagged `rule`: the root (`$TRISMEGISTOS_SCRATCH`, default
  `/srv/data/projects/.scratch/<session>/` — above every checkout, identical on host and
  in the sandbox, and executable, which `/tmp` is not); what belongs there (throwaway
  scripts, extracts, converted copies, harnesses, reports) against what does not (a
  committed artefact, a regenerable cache with its own ignore rule, build output with a
  make target); naming so a leftover is identifiable; the lifecycle — **capture, then
  delete**, where captured means a commit, a ticket, a finding or a `scratch/` branch
  holds the answer, never the script; a secret-bearing file shredded at once rather than
  swept; data pulled from a source redacted per `security` before it is shown or kept.
- The sweep: `on_session_end` in the gate plugin moves `<root>/<session>/` to
  `<root>/.last/`, replacing the previous generation. Zero traces after two sessions,
  zero loss after one.
- `deepen`, `handover`, `prototype`, `diagnose` and `sources` cite `scratch` instead of
  each naming its own temp location; `branching` keeps the `scratch/` branch rule and
  points at it for files.
- [ADR 0002](../../decisions/0002-the-scratch-workspace.md) records why not `/tmp` and why
  move rather than delete.

## Acceptance criteria

- [x] `skills/scratch/SKILL.md` exists, tagged `rule`, rows in both indexes
- [x] the five skills name `scratch` and state no competing location of their own
- [x] the sweep moves one generation and never touches a path outside the scratch root
- [x] a test covers the sweep's path discipline
- [x] `make test` passes

## Out of scope

- Creating the root at install time: the skill creates it on first use.
- Sweeping anything the agent wrote outside the scratch root; that is the rule's job, not
  the hook's.

## Comments

The sweep lives in `plugins/trismegistos/gate/sweep.py` rather than in a plugin of its own:
it is the same `on_session_end` registration the gate already needed, and two plugins for
one session hook would be two places to enable. `tests/test_gate.py` covers the three
rules that matter — one generation kept, an empty directory leaving none, and a session id
that tries to name anything outside the root being refused (`../precious`, `/etc`, `.last`,
`a/b`, empty).

Two reference files also carried their own temp policy and now cite the skill:
`deepen/HTML-REPORT.md` and `branching/MERGE-SCRIPTS.md`.
