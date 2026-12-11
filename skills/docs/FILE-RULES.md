# What a file carries, and how it ships

Reached from `docs` whenever a file under `docs/` is created or changed: the front matter
every file carries, what belongs in `README.md`, when a choice becomes an ADR, and the
commit shape documentation travels in.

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

### D. Decisions (ADRs)

When you notice a choice between real alternatives with lasting consequences, do not decide silently: apply the three-part test in [`domain/ADR-FORMAT.md`](../domain/ADR-FORMAT.md) and, if it passes, ask the user in one short question whether to record an ADR. If yes, create it from the template, link related docs both ways, update the index. An ADR that reverses an older one sets the old one to `superseded` with `superseded_by`; leave its body untouched. Also create ADRs on explicit request ("record this decision").

## Git rules

The `branching` skill owns commits, branches and merges; this section adds only what is specific to docs.

- **Docs get their own atomic commits**, subject `docs: <what changed>`, touching docs paths only. A change that needs docs lands as a code commit followed by its `docs:` commit on the same feature branch, so the merge carries both.
- Write the docs before the final check and merge, never after the merge as a follow-up.
- **Traceability:** a log entry cannot contain the hash of the commit that contains it. That commit is the one that adds the file: `git log --diff-filter=A -- docs/log/<file>`. In the entry's `Related` section list hashes of earlier related commits, plus PR and issue links when known; a PR link may be added after the merge.
- Before merging, check `git log` and `git status`: if significant work has no `docs:` commit yet, write the docs first.

## The self-check, after writing

- [ ] Front matter present, `type` matches the folder, `status` allowed for the type, `updated` is today
- [ ] Listed in `docs/INDEX.md` (new or renamed files)
- [ ] Relative links resolve
- [ ] No fact duplicated from another doc; link instead
- [ ] Nothing sensitive (invariant 8)
- [ ] No existing log entry or accepted ADR body was edited
