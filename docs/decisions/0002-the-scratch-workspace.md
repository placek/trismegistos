---
title: The scratch workspace
type: decision
status: accepted
updated: 2026-12-11
tags: [skills, sandbox, hygiene]
amended-by: 0004-the-terminal-runs-on-the-host.md
---

# 0002 The scratch workspace

Everything temporary lives under one session-named root on the shared mount
(`$TRISMEGISTOS_SCRATCH`, default `/srv/data/projects/.scratch/<session>/`), and a
session-end hook moves that directory to `.last/`, keeping exactly one generation.

> **Amended by [0004](0004-the-terminal-runs-on-the-host.md).** The decision below
> stands; two of the three facts it rests on do not. `terminal.backend` is now `local`,
> so there is no mount to be on both sides of, and `/tmp` is the host's — executable,
> on the same filesystem as everything else, not the container's `noexec` tmpfs. What
> still decides the root is that it sits above every checkout and has a sweep; `/tmp`
> has neither. `$HERMES_HOME/scratch/` is no longer invisible, but it is also still not
> above the checkouts.

## Context

Five skills each named their own temporary location and none of them agreed: `$TMPDIR`,
the OS temp dir, beside the production code, a debug-tagged harness, a `scratch/` git
branch. Three facts about this stack decide what a shared answer can be:

- The sandbox mounts exactly `/srv/data/projects:/srv/data/projects`, as the host user.
  `$HERMES_HOME` is not mounted, so nothing the agent writes from a terminal can land
  there.
- `/tmp` inside the sandbox is `noexec` — a venv built there fails on the first C
  extension — and the container is long-lived (`docker_persist_across_processes`), so
  `/tmp` leftovers survive sessions where nobody looks.
- Skills interpolate `${HERMES_SESSION_ID}` (`skills.template_vars`), and plugins can
  register an `on_session_end` hook.

## Decision

One root, above every checkout, identical on both sides of the mount, executable, and
session-scoped: `/srv/data/projects/.scratch/${HERMES_SESSION_ID}/`, overridable with
`$TRISMEGISTOS_SCRATCH`. The `scratch` rule skill owns what goes there, how it is named,
and when it dies — capture the answer in a commit, a ticket, a finding or a `scratch/`
branch, then delete the working file. `on_session_end` moves the session directory to
`<root>/.last/`, replacing whatever generation was there.

## Alternatives considered

- **`/tmp`,** the obvious choice: `noexec` in the sandbox and persistent across sessions,
  so scripts cannot run and rubbish accumulates unseen.
- **Inside the repo** (like `graft/`): needs a `.gitignore` line per repo and can still be
  staged by a careless `git add -A`. Above every checkout, there is nothing to ignore.
- **`$HERMES_HOME/scratch/`:** invisible from the sandbox, which is where the terminal
  runs.
- **Deleting at session end:** a session that dies mid-run takes the work with it. Moving
  one generation leaves no trace after two sessions and loses nothing after one.
- **No sweep at all:** the trace is the thing this decision exists to remove.

## Consequences

- A crashed session's scratch survives exactly one further session, in `.last/`.
- A secret-bearing file is not a sweep's business: `security` shreds it at once.
- The default path names this machine's layout; `$TRISMEGISTOS_SCRATCH` is how another
  host or profile moves it.
