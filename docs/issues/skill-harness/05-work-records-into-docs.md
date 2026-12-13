# 05: Work records into docs/

Status: done
Type: enhancement
Blocked by: 03

## What to build

Move the work tree from `.issues/` at the repo root to `docs/issues/`, and settle who
governs it.

- `git mv .issues docs/issues`, and `.out-of-scope/` becomes `docs/issues/out-of-scope/`
  (no leading dot: it is inside `docs/` now).
- Three shapes under `docs/issues/`: a **task** as `<slug>.md`, a **feature** as
  `<slug>/spec.md` plus `NN-*.md` tickets, an **epic** as `<slug>/epic.md` plus its
  decision tickets.
- **Vocabulary:** a `wayfinder` roadmap is an epic and its file is `epic.md`; the word
  *map* leaves `wayfinder`, `issues` and both indexes, while `destination`, `fog of war`,
  `frontier` and `decision ticket` stay.
- **The boundary**, stated in both skills: `docs` governs `docs/` except `docs/issues/`,
  which is `issues`' in full — plain `Status:`/`Type:`/`Blocked by:` lines rather than
  front matter, so `grep` finds work; individual tickets are not indexed in
  `docs/INDEX.md`, and `docs/state/status.md` indexes what is open.
- Every reference follows: `issues`, `triage`, `tickets`, `spec`, `wayfinder`,
  `implement`, `delegate`, `ship`, `review`, `report`, `headless`, `docs`, both READMEs,
  `AGENTS.md`, `profile/config.yaml`, and the three `escalate` description strings.

## Acceptance criteria

- [x] no `.issues` directory, and no file outside `docs/_archive/review-toolset-2026-10-21.md` references one
- [x] the three shapes and the boundary are stated in `issues`, and `docs` names the
      exception
- [x] `wayfinder` and `issues` say *epic*, and no file says *map* for that artefact
- [x] `grep -rl '^Status: ready-for-agent' docs/issues` finds work
- [x] `make test` passes

## Out of scope

- `docs/state/`, `docs/log/`, `docs/findings/`, `docs/runbooks/` and the `AGENTS.md`
  pointer block: [adopt-docs-layout](../adopt-docs-layout.md).
- `docs/_archive/review-toolset-2026-10-21.md`: a dated audit, kept as history with its old paths.

## Comments

One correction to the plan: the sweep that rewrote every `.issues/` reference also rewrote
the historical ones in ADR 0001, this spec and this ticket, turning "moved from `.issues/`"
into "moved from `docs/issues/`". Restored by hand — a record of a move has to keep the old
path or it stops being a record. `docs/_archive/review-toolset-2026-10-21.md` keeps its old paths on purpose.
