# The hand-off the user asks for

`claude_task(brief, workdir, ticket?, max_turns?)` — Claude Code on the Max subscription,
running natively on this machine, in the background. Started by the user's ask, not by a
failed check.

## The brief is the whole task

The receiver has none of this conversation and may have no ticket, so the brief carries what
a ticket would: what must be true afterwards, where, and the exact command that proves it.
The shape in `SKILL.md` §1 applies unchanged. Pass `ticket` as well when one exists — it is
named for the receiver to read from its own cwd, never inlined — and keep the user's own
words rather than paraphrasing them into your own.

The gate prompt shows the opening of the brief, the directory and the uncommitted-change
count. That is what the user is consenting to, so a brief that hides the real work behind
"do the thing" makes their yes meaningless.

## Getting `workdir` right

It must be under `escalate.workdir_roots`, and a guessed path only burns a refusal. When
the list is not already in context, read it from the plugin's `settings.py`, or from an
`escalate.yaml` beside the profile config if one exists.

**From the sandbox that file is not on disk.** Your terminal is a container; the plugin and
its settings live on the host. What you can see is the mount: a checkout under a
host-partition mount (`mount` shows `/srv/data/projects` as rw ext4) has the same path on
both sides, so it is a valid workdir as-is. Check the mount rather than guessing the path.

A bare checkout is a fine workdir even when the task is read-only and carries no ticket.

## While it runs

`claude_status(run)` gives turns taken, the tool it is in, and how long it has been going;
once the run is over, the same call collects the outcome and reports it. Poll it when the
user next writes or asks — not in a loop, and not as a way of waiting.

Nothing else may write to that checkout meanwhile. Two writers in one tree turn a
half-applied change into an unreadable one.

## What refuses, and why

| refusal | what it means |
|---|---|
| `in_flight` | a run is already going, in this session or another. Wait for it or say what is running |
| `uncollected` | a previous run finished and nobody read its outcome. `claude_status` first, report it, then hand this one over |
| `locked_out` | Claude Code is rate-limited. The reply carries the reset time; tell the user and continue locally |
| `refused` | the user said no at the gate, or the gate could not reach a human. Nothing launched, no quota spent. Take the work inline or hand it back — do not ask twice |
| `off` | the plugin is disabled in `escalate.yaml` |
| mode `local` | the whole rung is off for this session. Say so and name `escalation_mode(mode='auto')`; do not flip it for them |

## Stopping it

`claude_stop(run)` kills the run and its children, and only when the user asks for it.
Whatever it had already changed stays in the tree uncommitted: read `git status` and
`git diff` there before anything else, and tell the user what state it was left in.

A run past `background_timeout_s` (two hours by default) is killed by the next
`claude_status` instead, and reported with `subtype: timeout`. Nothing else is watching it.

## Afterwards

Exactly as for any other receiver: run the acceptance command yourself, read
`git diff --stat`, make the commits by name, and record the row with `receiver='claude'`.
A stronger model does not make its "done" evidence.
