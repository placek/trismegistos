---
name: docs
description: "Keep a repo's docs/ navigable for humans and LLMs: state, decisions, task log, findings, runbooks. Use after significant work, to record a decision or discovery, set up docs, migrate notes, or audit."
---

# Docs

Maintain `docs/` as a small knowledge base where a developer or an LLM can answer "where is X?" in one hop. The skill is about discipline: each kind of knowledge has exactly one home and one update rule. Documentation changes ship on the same branch as the code they describe, as `docs: …` commits (see Git rules).

All documentation is written in **English**. Talk to the user in the language they use.

## Layout

```
README.md         # for non-technical readers: purpose + how it works, in plain words
docs/
  INDEX.md        # entry point for developers and LLMs: map of everything
  state/          # CURRENT truth, overwritten in place
    overview.md   #   scope, stack, how to run locally
    architecture.md
    status.md     #   in progress / next / blocked: one line per item, each linking its `.issues/` ticket
  decisions/      # ADRs: NNNN-short-title.md, never rewritten, only superseded
  log/            # append-only journal of significant work: YYYY-MM-DD-slug.md
  findings/       # discoveries and gotchas: slug.md
  runbooks/       # operational how-tos: deploy, restart, diagnose, recover
  _archive/       # migrated original notes (only exists after a migration)
CHANGELOG.md      # only if the repo keeps one; Keep a Changelog style
```

Add files under `state/` when a topic outgrows one file. Do not add new top-level folders without a strong reason.

## Invariants

1. **One home per fact.** Check whether a fact already lives somewhere; link instead of copying.
2. **State is overwritten, history is appended, decisions are superseded.** Never edit the body of a `log/` entry or an accepted ADR. Allowed exceptions: typo fixes, and adding a PR or issue link to a log entry's `Related` section.
3. **Code is the source of truth for state.** Verify against the repo before writing to `state/` or `runbooks/`. If you cannot verify, write `TODO(verify)` instead of guessing.
4. **Every doc under `docs/` is indexed and has front matter.** No orphans.
5. **Small, single-purpose files.** State files under ~150 lines, log entries under ~60. Split instead of growing.
6. **Two readers.** The first paragraph of every file is a standalone summary. Front matter, kebab-case names, descriptive titles and relative links make files greppable.
7. **Record the why, not the diff.** Git holds the diff. Docs hold intent, outcomes, surprises and rejected alternatives.
8. **Nothing sensitive, ever.** Docs carry only public-class content as defined in the `security` skill: no secrets, internal hostnames, IP addresses or URLs, customer data or personal data. Use placeholders such as `<db-host>` and point to where secrets are kept ("see the team password manager"). Environment variable names are fine, values are not. If you meet sensitive data in existing notes, do not copy it; tell the user.
9. **Docs travel with code.** A change and the documentation of that change land on the same branch and merge together (see Git rules).
10. **One home for tasks.** Tickets and specs live in `.issues/`; `state/status.md` only indexes them and holds no task text of its own.

## Front matter (all files under docs/)

```yaml
---
title: Short descriptive title
type: state | decision | log | finding | runbook | index
status: current | proposed | accepted | superseded | rejected | done | open | confirmed | obsolete
updated: YYYY-MM-DD
tags: [area, topic]
superseded_by: 0007-new-title.md   # decisions only, when superseded
---
```

Allowed `status` per type: state, runbook, index = current; decision = proposed/accepted/superseded/rejected; log = done; finding = open/confirmed/obsolete. The `type` must match the folder.

## README.md policy

`README.md` is for a non-technical reader: what the project is for, who uses it, and how it works in simple words (analogies welcome, no jargon, no commands, no file paths). Developer detail belongs in `docs/`; link to `docs/INDEX.md` from the bottom. Update the README when the project's purpose or externally visible behavior changes, not for internal changes.

## Workflows

### A. Init (no `docs/INDEX.md` yet)

1. If `docs/INDEX.md` exists, run Audit instead; never overwrite.
2. Inspect the repo: README, manifests, directory tree, last ~30 commits, existing docs and notes.
3. Create the skeleton and fill `state/` and `README.md` from evidence. Mark unknowns `TODO(verify)`.
4. If chaotic notes exist, run Migration (F).
5. Add the pointer block (below) to `CLAUDE.md` and `AGENTS.md`, creating whichever is missing. This block is what makes future sessions follow the workflow, so do not skip it.
6. Report what was created and what needs the user's input. Init has no code change, so it may be committed on its own (see Git rules) when the user asks.

### B. Start of a task

Read `docs/INDEX.md`, then `docs/state/status.md`. Search `decisions/`, `findings/` and `runbooks/` by tag or keyword for the task's topic (`grep -ril "keyword" docs/`). Do not read all of `docs/`.

### C. Close a task (the main loop)

Run this automatically when significant work is finished or a work session ends, **before the branch is merged**, so that docs and code merge together. Do not wait to be asked.

**Significant** means at least one of: change of architecture or behavior; bug with a non-obvious root cause; configuration or infrastructure change; research or spike; non-obvious behavior discovered inside a feature; an unexpected turn in implementation assumptions; an environment constraint that forced a different approach. Trivial work (typos, formatting, routine edits) gets no entry.

Route each outcome to its home:

| What happened | Where it goes |
|---|---|
| Significant task completed | New `log/YYYY-MM-DD-slug.md`: what and why, how it was verified, areas touched, follow-ups, related commits and links. This is the durable record; a plain-language report (`to-report`) links to it and does not replace it |
| Project state changed | Edit the relevant `state/*.md` in place, bump `updated` |
| Work item started, finished or blocked | Update the ticket's `Status:` in `.issues/`, then the matching line in `state/status.md`: open items only; finished work lives in `log/` |
| Surprise, gotcha, discovered behavior, wrong assumption, environment limit | New `findings/slug.md`, or update the existing finding on the same topic |
| Operational procedure created or changed | `runbooks/` file |
| Purpose or externally visible behavior changed | `README.md` |
| User-visible change (if CHANGELOG.md exists) | One line under `## Unreleased` |
| A choice between alternatives with lasting consequences | **Ask the user** whether to record it as an ADR (see below) |

Then run this self-check on every file you created or changed:

- [ ] Front matter present, `type` matches the folder, `status` allowed for the type, `updated` is today
- [ ] Listed in `docs/INDEX.md` (new or renamed files)
- [ ] Relative links resolve
- [ ] No fact duplicated from another doc; link instead
- [ ] Nothing sensitive (invariant 8)
- [ ] No existing log entry or accepted ADR body was edited

Commit the docs as `docs: <what changed>` (see Git rules).

### D. Decisions (ADRs)

When you notice a choice between real alternatives with lasting consequences, do not decide silently: apply the three-part test in [`domain-modeling/ADR-FORMAT.md`](../domain-modeling/ADR-FORMAT.md) and, if it passes, ask the user in one short question whether to record an ADR. If yes, create it from the template, link related docs both ways, update the index. An ADR that reverses an older one sets the old one to `superseded` with `superseded_by`; leave its body untouched. Also create ADRs on explicit request ("record this decision").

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

## Git rules

The `branching` skill owns commits, branches and merges; this section adds only what is specific to docs.

- **Docs get their own atomic commits**, subject `docs: <what changed>`, touching docs paths only. A change that needs docs lands as a code commit followed by its `docs:` commit on the same feature branch, so the merge carries both.
- Write the docs before the final check and merge, never after the merge as a follow-up.
- **Traceability:** a log entry cannot contain the hash of the commit that contains it. That commit is the one that adds the file: `git log --diff-filter=A -- docs/log/<file>`. In the entry's `Related` section list hashes of earlier related commits, plus PR and issue links when known; a PR link may be added after the merge.
- Before merging, check `git log` and `git status`: if significant work has no `docs:` commit yet, write the docs first.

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
- Tasks live in `.issues/`; `docs/state/status.md` indexes them.
- Never put credentials, hostnames, IPs or customer/personal data in docs.
```
