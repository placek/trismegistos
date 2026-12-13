# Adopt the docs layout in full

Status: ready-for-agent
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
