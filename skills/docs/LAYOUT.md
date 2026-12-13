# docs/ folder layout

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
