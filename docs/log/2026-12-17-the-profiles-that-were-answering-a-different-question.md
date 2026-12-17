---
type: log
status: done
updated: 2026-12-17
---

# 2026-12-17 — the profiles that were answering a different question

Spec: [../issues/profiles/spec.md](../issues/profiles/spec.md). Decision: the
sixth amendment to
[../decisions/0006-a-profile-per-role-and-two-boards.md](../decisions/0006-a-profile-per-role-and-two-boards.md),
which withdraws that decision's central mechanism.

## What changed

- `plugins/private/diurnus/settings.py` — new: `read_only`, read from each
  profile's own `diurnus.yaml`. Under it `register` binds the two readers and
  not `diurnus_note`.
- `profile/config.yaml` — the three private plugins; `compression` local;
  `title_generation` off; the private extract root mounted; the dispatcher tick
  at 10 s.
- `profiles/buddy/config.yaml` — the three plugins read-only, `kanban` gone.
- `profiles/claudius/` — new: the leash on `claude -p`.
- `profiles/{mail,calendar,diurnus}/` — deleted, with their wrappers, the
  hand-picked skill sets and the `profile-skills` target.
- `plugins/trismegistos/escalate/` — `claude_card`, `approval_token.py`,
  `kanban_await`; `claude_task` consumes a token when it runs as a worker.
- `skills/delegate`, `skills/journal`, `profile/SOUL.md`, `skills/private-data`,
  `skills/tickets` — rewritten where they described mechanisms that are gone.

## What was learned

**The topology was defending a rule nobody was worried about.** Decision 0006
built three profiles so that mail and calendar tools would not be discoverable
from a profile with remote credentials. Asked directly what that was protecting
against, the answer was the robot writing something strange — not a remote model
reading. One question ("what exactly are you afraid of?") moved the whole design.

**Two of the three plugins cannot write, and the decision itself said so.** It is
in 0006's own consequences section: read-only by construction, the subcommand a
literal in the source. The fear therefore lived in exactly one tool,
`diurnus_note`, and a per-profile switch answers it — which was available all
along, because every one of these plugins already reads
`$HERMES_HOME/<name>.yaml` and a named profile's home **is** that file's
directory. The isolation that cost three profiles, three session stores and a
card per lookup could have been a line of YAML.

**A rule reversed twice in one day is a rule worth writing down carefully.**
`buddy` carried these capabilities until this morning, then asked for them by
card, and now carries them again read-only. The stack rule about its `kanban`
toolset went forbidden → required → forbidden in nine hours. Each test docstring
now says which way it used to read and why it turned; without that the next
reader would assume the current shape was always obvious.

**`claude -p` cannot be a kanban worker.** `_worker_argv` is hardcoded to
`hermes_cli.kanban_worker_client`, so a card's executor is always a Hermes
session. The `claudius` profile is that session with nothing else to do: read the
card, start the subprocess, watch it, write the report, close the card.

**A worker has nobody to ask, and the gate knows it.** `claude_task`'s approval
fails closed, which is correct and makes a card-driven run impossible — so the
yes is taken where a human is and carried as a one-time token bound to the
brief's digest and the workdir. The branch that decides which path applies reads
the environment, not an argument: a model cannot put itself on the worker side of
it.

**Waiting has a ceiling that belongs to Hermes.** 420 s per tool call, and a
plugin cannot join the exempt set — `escalate` has carried that comment since it
was written. So `kanban_await` caps at 380 s and a long run is waited for in
several calls; the last one marks the card, which is how the announcement path
built this morning becomes the backstop for a conversation that ends first.

## What is not covered

Leak path B, still, and now it is the only one: a brief for `heavy` or `claudius`
leaves the machine. The orchestrator's SOUL and `private-data` both say it in as
many words — a brief names a file and a question, never a quoted mail — and
nothing enforces it.

Nothing enforces the assignee matrix either. With two receivers and no workers
that write cards, it is prose; `kanban.dispatch_profiles` stays unset because its
failure mode (a profile added later and forgotten there has cards that never run,
silently) is worse than the mistake it would catch.
