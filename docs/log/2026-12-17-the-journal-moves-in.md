---
type: log
status: done
updated: 2026-12-17
---

# 2026-12-17 — the journal moves in, and the robot gives three back

Spec: [../issues/diurnus/spec.md](../issues/diurnus/spec.md). Decision:
the fifth amendment to
[../decisions/0006-a-profile-per-role-and-two-boards.md](../decisions/0006-a-profile-per-role-and-two-boards.md).

## What changed

- `plugins/private/diurnus/` — rewritten. `journal.py` reads and writes the
  `[x]it` format, `git.py` pulls before every call and pushes what is written,
  `tools.py` is three tools (`diurnus_today`, `diurnus_backlog`,
  `diurnus_note`). `snapshot.py` and `diurnus_find` are gone.
- `profiles/diurnus/` — a sixth profile with the mail/calendar posture and one
  addition: it mounts no part of the projects tree, so its own shell cannot
  reach what its tools reach.
- Every other profile masks the journal out of its container with an empty
  read-only directory, the orchestrator included.
- `profiles/buddy/` — `private/mail`, `private/agenda` and `private/diurnus`
  removed; `kanban` added. It asks by card now.
- `skills/journal/` — composes entries from what was said and hands them to the
  `diurnus` profile as a card.
- `plugins/trismegistos/announce/cards.py` — the return path: a finished
  `buddy:` card is read out loud.
- Gone from the host: `buddy-diurnus.timer`, `buddy-diurnus.service`,
  `buddy-diurnus-note.{path,service}`, `/srv/data/buddy-diurnus`, the note
  queue, and the orphaned `tools/buddy/node_modules` in the journal's repo.
- Gone from `placek/buddy` (branch `retire/diurnus`): the unit templates, the
  plugin, four Makefile targets, the `.env.example` block, the unit check and
  the tests.

## What was learned

**The snapshot had been dead for a month and said so in a confident voice.**
`journal.json` was last written at 06:11 today with `today: 2026-12-15` — a day
no longer in the checkout — and the exporter's own directory had been emptied at
06:34. The plugin reported "moje dane są nieaktualne" correctly all month; what
nobody noticed is that the thing it was waiting for had been deleted. A cache
whose producer is gone is worse than no cache: it keeps answering.

**The pull in that unit had been failing separately, on every tick.** Every run
logged `buddy-diurnus: pull nie wyszedł, zrzut z lokalnego stanu` and carried on.
That is the failure mode this stack now refuses to repeat: the pull's result
rides in every tool payload, and the profile's SOUL tells it to say so before the
list. A degraded answer that announces itself is worth having; a silent one is
not. The same socket (`SSH_AUTH_SOCK=%t/gnupg/S.gpg-agent.ssh`) is on the
gateway's drop-in now, and `make check` asserts the socket EXISTS rather than
just being named — a path to an agent that never started reads exactly like a
correct configuration.

**"Only one profile may read it" is two claims, and the easy one was already
true.** The plugin link closes discovery. It does nothing about the bytes: every
profile mounts `/srv/data/projects`, and the journal lives inside it, so `heavy`
— Claude, read-write — could `cat` the whole of somebody's day with no tool
involved. The answer is a mount over a mount, which docker honours whatever the
order. It took asking "what exactly does *access* mean here" to see it at all.

**The parser rule was right and its premise expired.** `__init__.py` said
reading must never parse `[x]it` here, because a parser would drift from the
app's. True — and it assumed a host-side exporter that no longer exists. The
replacement manages the drift instead of denying it: lenient reading (an
unreadable line is named, not guessed), strict writing (a write that would add a
parse error is rolled back), and the app's own files cited line by line in the
module that mirrors them.

**The fourth amendment was reversible because something else shipped.** buddy
carried mail, agenda and diurnus because a card costs a dispatcher tick and a
voice turn answers in two seconds. The announcement path built this morning gave
the robot a way to speak outside a turn, which is exactly what a late answer
needs. The isolation did not become more important; it became affordable.

## What is not covered

The mask is a mount, not a permission: anything running as the operator outside
a container reads the journal normally. And a `mail` worker can still put a
summary in a card, where the robot speaks it in the room — leak path B, open as
ever. See [../state/known-limits.md](../state/known-limits.md).
