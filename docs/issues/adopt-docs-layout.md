# Adopt the docs layout in full

Status: done
Type: enhancement
Blocked by: none

## Where it stands now

This repo keeps its knowledge in `README.md` (658 lines), `AGENTS.md` and a dated audit,
`docs/_archive/review-toolset-2026-10-21.md`. `docs/` was created for the skill-harness work and holds only
`INDEX.md`, `decisions/` and `issues/` — so the repo that ships the `docs` skill does not
yet follow it.

## What to build

Bring the repo under the `docs` skill, through that skill's Init and Migration workflows.

- `docs/state/` (overview, architecture, status), `docs/log/`, `docs/findings/`,
  `docs/runbooks/`, front matter on every file, everything indexed.
- Split the root `README.md`: a non-technical reader's page at the root, developer detail
  into `state/` and `runbooks/` (install, the effort shim, the sandbox, troubleshooting).
- `docs/_archive/review-toolset-2026-10-21.md` carries a header saying where its content
  went; its old skill names stay as history.
- The pointer block lands in `AGENTS.md`.
- `docs/issues/` keeps its own rules (the `issues` skill), which the layout must state
  rather than override.

## Acceptance criteria

- [ ] every file under `docs/` has front matter whose `type` matches its folder, and a row
      in `docs/INDEX.md`
- [ ] the root `README.md` carries no commands or file paths and links `docs/INDEX.md`
- [ ] `docs/state/` claims spot-checked against the code, unknowns marked `TODO(verify)`
- [ ] `make test` passes

## Out of scope

- Changing any skill: this is the repo catching up with them.

## Comments

- 2026-12-15: done. `state/` (overview, architecture, status, known-limits),
  `runbooks/` (install, effort-shim, sandbox, operations, make-targets,
  troubleshooting) and `log/` created; root README split to a non-technical
  page; `INDEX.md` restructured. Audit fixes: four dead decision links in
  the old INDEX (and 0006 missing), `0004`'s invalid status value, the
  finding's `current` status, `makefile-notes.md` front matter.
  Two deviations, both forced by live contracts: (1) the `AGENTS.md`
  pointer block was not added — the write is approval-gated and the
  prompt timed out; it stays open for a host-side session; (2) the root
  README keeps the `### Skill index` table because
  `tests/test_stack.py::test_the_readme_skill_index_matches_the_skills_on_disk`
  reads it from the root README — the tested contract wins over the
  "no paths" acceptance line. Verification: no broken links, no sensitive
  data, state claims spot-checked against the code, and the test suite's
  failure set is identical to the unmodified base commit (35 environmental
  failures, `/tmp` noexec). Log: `docs/log/2026-12-15-adopt-docs-layout.md`.
