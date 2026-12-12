---
name: docs
description: "Keep docs/ navigable: state, decisions, log, findings, runbooks. Use after significant work, to record a decision, or to set up, migrate or audit docs."
metadata:
  hermes:
    tags: [rule]
---

# Docs

Maintain `docs/` as a small knowledge base where a developer or an LLM answers "where is X?" in one hop. Each kind of knowledge has exactly one home and one update rule.

All documentation is written in **English**. Talk to the user in the language they use.

## Layout

```
README.md         # for non-technical readers: purpose + how it works, in plain words
docs/
  INDEX.md        # entry point for developers and LLMs: map of everything
  state/          # CURRENT truth, overwritten in place
    overview.md   #   scope, stack, how to run locally
    architecture.md
    status.md     #   in progress / next / blocked: one line per item, each linking its `docs/issues/` ticket
  decisions/      # ADRs: NNNN-short-title.md, never rewritten, only superseded
  log/            # append-only journal of significant work: YYYY-MM-DD-slug.md
  findings/       # discoveries and gotchas: slug.md
  runbooks/       # operational how-tos: deploy, restart, diagnose, recover
  _archive/       # migrated original notes (only exists after a migration)
  issues/         # tasks, features, epics: the `issues` skill's tree, not this one's
CHANGELOG.md      # only if the repo keeps one; Keep a Changelog style
```

Add files under `state/` when a topic outgrows one file; a new top-level folder needs a strong reason.

## Invariants

1. **One home per fact.** Check whether a fact already lives somewhere; link instead of copying.
2. **State is overwritten, history is appended, decisions are superseded.** Never edit the body of a `log/` entry or an accepted ADR. Allowed exceptions: typo fixes, and adding a PR or issue link to a log entry's `Related` section.
3. **Code is the source of truth for state.** Verify against the repo before writing to `state/` or `runbooks/`. If you cannot verify, write `TODO(verify)` instead of guessing.
4. **Every doc under `docs/` is indexed and has front matter.** No orphans. The one
   exception is `docs/issues/`, which belongs to the `issues` skill in full: work items
   carry plain `Status:` lines rather than front matter, and are not indexed one by one.
5. **Small, single-purpose files.** State files under ~150 lines, log entries under ~60. Split instead of growing.
6. **Two readers.** Every file opens with a standalone summary; kebab-case names, descriptive titles and relative links keep it greppable. Archived originals in `docs/_archive/` are preserved as-is: their pre-migration link targets are reported, not fixed.
7. **Record the why, not the diff.** Git holds the diff. Docs hold intent, outcomes, surprises and rejected alternatives.
8. **Nothing sensitive, ever.** Docs carry public-class content only, as `security` defines it: placeholders such as `<db-host>` rather than hosts, IPs or internal URLs, variable names rather than values, and a pointer to where a secret is kept. Sensitive data met in existing notes is handled by kind: overwritable docs (state/, runbooks/) get the value masked to a placeholder as a mechanical fix, while append-only docs (log/, decisions/) are reported to the user, never edited.
9. **Docs travel with code.** A change and the documentation of that change land on the same branch and merge together (see Git rules).
10. **One home for tasks.** Tickets and specs live in `docs/issues/`; `state/status.md` only indexes them and holds no task text of its own.

## Front matter, README policy, ADRs, commits

Every file under `docs/` carries front matter whose `type` matches its folder, `README.md`
is for a non-technical reader, a choice between real alternatives may deserve an ADR, and
docs ship as their own `docs: …` commits on the branch of the code they describe. The
rules: [`FILE-RULES.md`](FILE-RULES.md).

## Workflows

### A. Init, E. Audit, F. Migration

Setting `docs/` up, auditing it, or migrating loose notes into it, plus every file
template and the `AGENTS.md` pointer block: [`SETUP.md`](SETUP.md). Init refuses to
overwrite an existing `docs/INDEX.md` — run Audit instead.

### B. Start of a task

Read `docs/INDEX.md`, then `docs/state/status.md`. Search `decisions/`, `findings/` and `runbooks/` by tag or keyword for the task's topic (`grep -ril "keyword" docs/`). Do not read all of `docs/`.

### C. Close a task (the main loop)

Run this automatically when significant work is finished or a work session ends, **before the branch is merged**, so that docs and code merge together. Do not wait to be asked.

**Significant** means at least one of: change of architecture or behavior; bug with a non-obvious root cause; configuration or infrastructure change; research or spike; non-obvious behavior discovered inside a feature; an unexpected turn in implementation assumptions; an environment constraint that forced a different approach. Trivial work (typos, formatting, routine edits) gets no entry.

Route each outcome to its home:

| What happened | Where it goes |
|---|---|
| Significant task completed | New `log/YYYY-MM-DD-slug.md`: what and why, how it was verified, areas touched, follow-ups, related commits and links. This is the durable record; a plain-language report (`report`) links to it and does not replace it |
| Project state changed | Edit the relevant `state/*.md` in place, bump `updated` |
| Work item started, finished or blocked | Update the ticket's `Status:` in `docs/issues/`, then the matching line in `state/status.md`: open items only; finished work lives in `log/` |
| Surprise, gotcha, discovered behavior, wrong assumption, environment limit | New `findings/slug.md`, or update the existing finding on the same topic |
| Operational procedure created or changed | `runbooks/` file |
| Purpose or externally visible behavior changed | `README.md` |
| User-visible change (if CHANGELOG.md exists) | One line under `## Unreleased` |
| A choice between alternatives with lasting consequences | **Ask the user** whether to record it as an ADR (see below) |

Then run the six-point self-check on every file you created or changed
([`FILE-RULES.md`](FILE-RULES.md)): front matter, index entry, links, no duplicated
fact, nothing sensitive, no edited history.

Commit the docs as `docs: <what changed>` (see Git rules).

