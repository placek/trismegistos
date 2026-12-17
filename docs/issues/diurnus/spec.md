# The journal gets a profile, and loses its snapshot

Status: implemented (verify on alpha: the steps under Verification)

## Problem Statement

Paweł keeps his day in `diurnus-data`: a git repository of `[x]it` files, one per day, plus
`BACKLOG.xit`, synced with the phone through GitHub, with the Google calendar already imported
into it. The agent reached it through one path — a JSON snapshot that `buddy-diurnus.service`
exported every five minutes using the diurnus app's own parser, read by `private/diurnus` and
linked into the robot's profile.

**That path was dead and had been for a month.** `tools/buddy/` in the journal's repo lost
everything but `node_modules`, so the unit exited 254 on every tick; the last snapshot was
written at 06:11 on 2026-12-17 and says `today: 2026-12-15`, a day no longer in the checkout.
The `git pull` inside the same unit had been failing separately on every tick — a `--user` unit
inherits no agent socket. The tools answered "moje dane są nieaktualne" in a confident voice,
and decision 0006's fourth amendment had already recorded the breakage as "dead until it is
repaired… nothing in this repo can reach it".

Two further things were wrong independently of the breakage:

1. **Writing could only add a note to today**, queued as plain text for a host drainer that no
   longer exists. There was no way to put anything in the backlog, which is where the things
   somebody dictates actually belong.
2. **Everything could read the journal.** `private/diurnus` was linked into `buddy`, and every
   profile — `heavy` (Claude) included, read-write — mounts `/srv/data/projects`, inside which
   the journal lives. "Only X may read it" was never true of the bytes.

## Solution

A fifth profile, a plugin that reads the repository, and nothing left of the snapshot.

### Decision 1 — the tools are the access, and the files are mounted nowhere

`private/diurnus` is linked into `profiles/diurnus/` and no other home, as `mail` and
`calendar` are. On top of that, **the journal's checkout is mounted into no container at
all**, including diurnus's own: the plugin runs host-side in the gateway, so `terminal()` and
`read_file` — which follow the terminal backend — cannot reach the files however exactly the
path is spelled.

The other half is the mask. Every profile that mounts `/srv/data/projects` now mounts an empty
read-only directory over `…/placek/diurnus-data`; docker honours a mount over a subpath of
another mount whatever the order. `make check` fails on a profile that mounts the tree without
it. This is the only part of "sole access" that is enforced rather than promised, and it costs
the orchestrator its own shell access to that repository — deliberately.

### Decision 2 — `git pull --rebase` before every call, reported in every answer

Including reads. The journal is pushed from a phone; a checkout that last fetched this morning
answers Monday's question with Friday's list. A failed pull does **not** refuse the answer — that
is precisely what the dead snapshot did — it labels it: every payload carries `pull`, and the
profile's SOUL tells it to say so before the list.

The key is the operator's, in his gpg-agent, so the gateway's drop-in carries
`SSH_AUTH_SOCK=%t/gnupg/S.gpg-agent.ssh` — the same line the deleted unit carried, for the same
reason. `make check` asserts the variable *and* the socket's existence, because a path to an
agent that never started reads like a correct configuration.

### Decision 3 — the parser moves in, with the drift managed rather than denied

The old plugin's rule was "reading never parses `[x]it` here; a parser would drift from the
app's". Right, and it rested on something that no longer exists. `journal.py` is a faithful
subset of `.diurnus-app/src/lib/xit/line.ts` and `files.ts` — the tail-peeling loop, the
escapes, the four-space continuation, the group titles — and narrower on purpose: no RRULE
arithmetic (a recurring item's next date is already written on its line) and no state machine.

- **Reading is lenient**: an unreadable line is skipped and named in `unread`, because losing
  one line answers better than losing the journal.
- **Writing is strict**: `append_to_backlog` re-parses and rolls back if the write would add a
  single parse error. The app rejects a whole file over one bad line, and that same file feeds
  the calendar import.
- **Placement is advisory**: the app rewrites these files canonically on every save, so entries
  go at the end of the untitled head group with their category tag on them, and the app regroups
  them the next time somebody touches the journal.

### Decision 4 — three tools, and `diurnus_find` is gone

`diurnus_today`, `diurnus_backlog`, `diurnus_note(items[], kind, category)`. `find` searched
past days, which was not asked for, and a small interface is the point. Writing is tasks or
notes into the backlog — never a time, never a tick-off, never an edit; those belong in the app,
where the grid can refuse a collision.

### Decision 5 — the way in from everywhere else is a card

The tools live in one profile and no synchronous cross-profile call exists in Hermes, so
`skills/journal` composes the entries, confirms them, and writes a card on `personal` with
assignee `diurnus`. It does not claim the entry was saved: until the card closes, nothing is in
the journal.

### What came off the robot

`buddy` loses `private/mail`, `private/agenda` and `private/diurnus`; it keeps
`private/stackchan` and gains the `kanban` toolset. It asks by card now, and
`announce/cards.py` reads the finished card's summary out loud — which is what made the
stricter isolation affordable at all. See the fifth amendment to decision 0006.

### What was removed

The snapshot path, entirely: the four systemd units, `/srv/data/buddy-diurnus`, the note queue,
the orphaned `tools/buddy/node_modules`, and — in `placek/buddy`, on its own branch — the unit
templates, the plugin, the Makefile targets, the `.env.example` block, the unit check and the
tests. A second, broken road to the same files is worse than none.

## Verification

Offline, in this repo: `make test` and `make check-offline`.

On alpha, after `make profiles` and `make enable-gateway` (a Python change in a plugin needs a
new session):

1. `~/.local/bin/diurnus` → "co mam dziś" lists today's file with `pull: ok`. If `pull` is not
   ok, the gpg-agent is not giving the gateway a key — that is the failure this design makes
   visible rather than silent.
2. From a `trismegistos` session: the `journal` skill with two tasks → a card on `personal`, a
   worker comment, and a commit in `diurnus-data` adding two lines to `BACKLOG.xit`, pushed.
3. `git -C diurnus-data status` clean, and the app on the phone shows both entries.
4. `systemctl --user list-units 'buddy-*'` shows only `buddy-bridge.service`;
   `/srv/data/buddy-diurnus*` does not exist.
5. In a `diurnus` session: `terminal()` with `ls /srv/data/projects` and `read_file` on a
   journal file both fail — that is decision 1, not a fault.
6. In any other session: `ls /srv/data/projects/placek/diurnus-data` in the sandbox shows an
   empty directory — that is the mask.
7. To the robot: "co mam w mailu" → it says it will check, writes a `buddy:` card, and speaks
   the answer itself when the card closes.

## Settings

`$HERMES_HOME/announce.yaml` (the card watcher) and the plugin's own environment:
`DIURNUS_REPO`, `DIURNUS_NOTE_MAX`, `DIURNUS_NOTE_MAX_ITEMS`. Defaults and the reasoning behind
each live in `plugins/private/diurnus/config.py`.
