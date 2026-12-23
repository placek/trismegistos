# Setting up, auditing, migrating — and the templates

Reached from `docs` for the three jobs that are not closing a task: **Init** (no
`docs/INDEX.md` yet), **Audit** (the checks and what to fix without asking), **Migration**
(chaotic notes into the layout). The file templates and the `AGENTS.md` pointer block are
here too, since a file is created in one of those jobs or in Close-a-task.

### A. Init (no `docs/INDEX.md` yet)

1. If `docs/INDEX.md` exists, run Audit instead; never overwrite.
2. Inspect the repo: README, manifests, directory tree, last ~30 commits, existing docs and notes.
3. Create the skeleton and fill `state/` and `README.md` from evidence. Mark unknowns `TODO(verify)`.
4. If chaotic notes exist, run Migration (F).
5. Add the pointer block (below) to `CLAUDE.md` and `AGENTS.md`, creating whichever is missing. This block is what makes future sessions follow the workflow, so do not skip it.
6. Report what was created and what needs the user's input. Init has no code change, so it may be committed on its own (see Git rules) when the user asks.

### E. Audit

Run the checks, then report findings grouped by severity. Apply purely mechanical fixes (index entries, missing front matter, broken links with an unambiguous target) directly; ask before anything that changes meaning.

- Missing front matter: `grep -rL '^type:' docs --include='*.md'`
- Unindexed files: `for f in $(find docs -name '*.md' ! -path docs/INDEX.md ! -path 'docs/_archive/*'); do grep -qF "${f#docs/}" docs/INDEX.md || echo "unindexed: $f"; done`
- Broken relative links: extract `](...)` targets from each file and test that they exist
- Type does not match folder, or status not allowed for the type
- Superseded ADRs without `superseded_by`, or pointing to a missing file
- Possible sensitive data: `grep -rniE '(password|passwd|secret|token|api[_-]?key|bearer)[a-z_]*\s*[:=]\s*[^ <$]{6,}|BEGIN [A-Z ]*PRIVATE KEY|[0-9]{1,3}(\.[0-9]{1,3}){3}' docs README.md` (ignore 127.0.0.1 and 0.0.0.0; also look by eye for hostnames and internal URLs). When reporting a hit, give the file and the kind of problem, never repeat the value.
- `state/` or `runbooks/` claims that contradict the code (spot-check commands, paths, versions, ports)
- Stale `updated` on state files compared with recent commits touching related code
- The same fact stated in more than one file
- `status.md` items that already appear as done in `log/`
- Recent commits that look significant (architecture, config, root-cause fixes) but touched nothing under `docs/` (`git log --stat -20`)
- README containing jargon, commands or paths
- Files over the size guideline

### F. Migration of chaotic notes

1. Inventory every note: path, topic, rough date, kind of content. Present the inventory and the proposed mapping to the user once.
2. Split each note by kind: current facts go to `state/` or `runbooks/`; choices and their reasons to `decisions/`; history to `log/` (date from git history when available); surprises and gotchas to `findings/`.
3. Verify every migrated claim against the code. Outdated claims are dropped or recorded as history, never copied into `state/`.
4. Omit sensitive data (invariant 8) and list for the user which notes contained any, without repeating the values.
5. Move each original to `docs/_archive/` and prepend a short header listing where its content went. Do not delete originals.
6. Update the index. Migration has no code change, so it is committed on its own when the user asks (see Git rules).

## Templates

**INDEX.md**
```markdown
---
title: Documentation index
type: index
status: current
updated: YYYY-MM-DD
tags: [index]
---
Start here. One line per doc, grouped by folder.

## How to find things
- What is true now -> state/
- Why we chose X -> decisions/
- What was done and when -> log/
- Gotchas and discoveries -> findings/
- How to operate it -> runbooks/
- Search: `grep -ril "keyword" docs/`
- Which commit introduced a doc: `git log --diff-filter=A -- <path>`

## State
- [Overview](state/overview.md) - one-line description
## Decisions
- [0001 Title](decisions/0001-title.md) - accepted - one-line description
## Log (newest first)
- [2026-01-01 slug](log/2026-01-01-slug.md) - one-line description
## Findings
- [slug](findings/slug.md) - open - one-line description
## Runbooks
- [slug](runbooks/slug.md) - one-line description
```

**status.md** sections: `## In progress`, `## Next`, `## Blocked`; one line per item, with a link to a log, decision or finding when relevant.

**ADR**
```markdown
# NNNN Title
Summary in 1-2 sentences.

## Context
## Decision
## Alternatives considered
## Consequences
```

**Log entry**
```markdown
# Title
Summary in 1-2 sentences.

## What and why
## How it was verified
## Areas touched
## Follow-ups
## Related
Earlier commits, PR and issue links. This entry ships on the same branch as the change it describes.
```

**Finding**
```markdown
# Title
Summary in 1-2 sentences.

## What was observed
## Why it matters / what to do about it
## Related
```

**Runbook**
```markdown
# Title
When to use this, in 1-2 sentences.

## Prerequisites
## Steps
## Verification
## Rollback / if it goes wrong
```

## Pointer block for CLAUDE.md and AGENTS.md

```markdown
## Project documentation
Docs live in `docs/`; start at `docs/INDEX.md` and `docs/state/status.md`.
- Current state: `docs/state/`; decisions: `docs/decisions/`; history: `docs/log/`; discoveries: `docs/findings/`; operations: `docs/runbooks/`
- When significant work is finished, use the docs skill to update the docs before merging; docs go in their own `docs: …` commits on the same branch as the code.
- Tasks live in `docs/issues/`; `docs/state/status.md` indexes them.
- Never put credentials, hostnames, IPs or customer/personal data in docs.
```

## The `AGENTS.md` pointer block is a protected write

`AGENTS.md` and `CLAUDE.md` are protected agent-instruction files, so writing the pointer
block goes through an approval gate. A timed-out prompt is silence, and silence is not
consent: when the write is blocked, report it as a left-over for the user to approve and
finish the rest of the docs rather than retrying the same edit. The user may approve one
of the two files only — a partial yes creates what was agreed, and the other file is a
left-over, not an inferred approval.
