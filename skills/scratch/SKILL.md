---
name: scratch
description: "Use before writing any throwaway file: where temporary scripts, extracts, harnesses live, and when they die."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [rule]
---

# Scratch

Work leaves traces: a script that pulled a CSV apart, a converted PDF, a harness that
reproduced a bug, an HTML report. They belong in one place, under one lifecycle, so the
repo stays clean and nothing survives that nobody meant to keep.

## The root

`$TRISMEGISTOS_SCRATCH/<session>/`, defaulting to
`/srv/data/projects/.scratch/${HERMES_SESSION_ID}/`. Create it on first use (`mkdir -p`).

It sits **above every checkout**, so there is no `.gitignore` line to add and no way for
`git add` to sweep it in; it is the **same path on the host and in the sandbox**, which
only the mounted tree is; it is **session-scoped with a sweep**, so what you leave behind
dies one session later (`on_session_end` moves it to `.last/`); and it is **executable**,
which `/tmp` in the sandbox is not — `/tmp` is mounted `noexec`, so a venv built there
dies on its first C extension, and the container is long-lived, so what you leave in
`/tmp` outlives the session unseen.

`/tmp` is for a file nothing will execute and nobody will look for twice. Everything else
goes under the root.

## What lives there

| Belongs in scratch | Belongs elsewhere |
|---|---|
| a script written to answer one question | a script worth keeping: a make target and a home in the repo |
| an extract, a dump, a converted document | a regenerable cache with its own ignore rule (`graft/`) |
| a reproduction harness, a timing rig | build output: a make target that cleans up after itself |
| a report rendered for one reading | a finding, a decision, a ticket — those are records (`docs`) |

A prototype is the deliberate exception: it lives beside the code it prototypes, under a
name that says so, and is captured on a `scratch/<slug>` branch (`prototype`, `branching`).

## Running it

An unattended turn — one started by a background delegation result or a scheduled run, with
no user present to approve — blocks script execution via shell heredoc as a dangerous
command. Write the script to a scratch file with `write_file` and run the file; the same
script, unblocked.

## Naming

A leftover has to be identifiable without opening it: prefix a throwaway script with the
question it answers (`why-utf8-fails.py`), a dataset with where it came from and when
(`orders-export-2026-12-11.csv`), and a scratch database or namespace with the word
`PROTOTYPE`. Temporary instrumentation in real code carries a unique tag (`[DEBUG-a4f2]`)
so cleanup is one grep rather than a reading pass.

## Capture, then delete

The answer is the thing worth keeping, never the script that found it. A scratch file dies
when its answer lives in a commit, a ticket, a `docs/findings/` entry or a `scratch/`
branch — and the work is not done while the answer exists only in a file nobody will find.

- Delete your own leftovers as you finish with them; say what you kept and where.
- At session end the sweep moves `<root>/<session>/` to `<root>/.last/`, replacing the
  previous generation (`plugins/trismegistos/gate/sweep.py`). So a session that died has
  one session's grace, and nothing survives two.
- A file holding a secret is not the sweep's business: `shred -u` it the moment it has
  done its job (`security`).
- Data pulled from a source is redacted before it is shown, saved or handed on, and
  personal data never lands in scratch at all (`security`).
- Nothing from scratch is ever staged. Commit by name (`branching`), never `git add -A`.
