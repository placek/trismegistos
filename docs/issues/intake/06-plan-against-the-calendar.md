# 06: Plan — days proposed against the calendar

Status: in-progress
Type: enhancement
Blocked by: 03, 04

## Where it stands now

The backlog grows from two directions now: dictated items and the inbox (ticket 05). Nothing
reads it against the calendar, and `calendar_agenda` (read-only, `plugins/private/agenda`)
and `diurnus_today` are already in the same session as the backlog, so no card and no
dispatch is involved.

## What to build

**`skills/plan/SKILL.md`**, tagged `procedure`: a pass the operator starts, which reads
`diurnus_backlog`, `calendar_agenda` and `diurnus_today`, and proposes **days** for items
that have none.

- It writes an accepted date onto an **existing** backlog item. It creates no items.
- It never touches the current day, and never proposes an hour-level slot: the grid, and its
  refusal of collisions, belong to the app.
- It avoids days that are already full — a day's calendar events and the items already dated
  into it are what "full" means; say which it used.
- Categorisation, splitting and merging are proposals it makes in conversation; carrying them
  out needs ticket 07 and until then they are handed to the operator as a list.
- The journal's model is `diurnus`'s (ticket 04) and is cited, not restated.

## Acceptance criteria

- [ ] A run proposes a day for each undated backlog item, naming why that day (what the
      calendar holds, what is already dated there). **Needs a live run.**
- [ ] An accepted proposal lands on the existing item, with no new item created. **Blocked by
      ticket 07**: the writer appends and nothing changes an existing entry — see Comments.
      Until then the skill hands the accepted list back rather than claiming a write.
- [ ] No proposal carries an hour, and nothing is written into the current day. **Needs a
      live run.**
- [ ] A full day is skipped, and the run says what made it full. **Needs a live run.**
- [ ] A refusal from the write surface is reported, not worked around. **Blocked by 07** for
      the same reason.
- [x] `make test` passes (511 passed, 1 skipped); both indexes carry it.

## Out of scope

Rewriting, merging or deleting items (ticket 07). Writing the day's grid, ever.

## Comments

2026-12-18 — `skills/plan/SKILL.md` written (procedure, 4.1 KB). What it holds beyond the
ticket:

**The inbox is skipped.** Items in `Skrzynka` are candidates he has not reviewed, and
planning one puts something unconfirmed into his week. They are found by **group, not by
tag** — the app strips a project's tag when it files an item into the group, so membership is
positional once the app has saved (recorded in ticket 05).

**A day is full for two visible reasons**, and the proposal says which: the calendar (an
all-day event is a whole day, not an hour of one) and what the backlog already dates there,
including a repeat rule that falls on it.

**The whole backlog, not the first page.** `diurnus_backlog` defaults to 12 items with the
real total in `count`; a pass that plans from the first page and calls it the backlog is this
skill's own failure mode, so the run says the number it worked from.

**The write half is ticket 07's, and the ticket assumed otherwise.** `diurnus_note` appends;
nothing in the journal's writer changes an existing entry, so "writes the accepted date onto
an existing item" cannot happen until the edit path exists. The skill handles that the way
`journal` handles a read-only profile: when no tool can change an entry, say so and hand the
accepted list back for the app. A list he approved and you cannot write is still worth
handing over; pretending it was written is not.

2026-12-18, later — ticket 07 landed, so the write half exists: the skill writes an accepted date
with `diurnus_edit`, one call per item, taking the identifier the backlog gave it plus the text
it read. The skill says to re-read the backlog before writing a list composed a while ago,
because that identifier is an ordinal for every item the app has not touched. Splitting and
merging are now possible too, and the skill carries the one rule that matters there: only on
his yes, because `diurnus_drop` destroys something he wrote.

2026-12-18, renamed — the skill is **`schedule`**, not `plan`. Hermes owns `/plan` as a
built-in, and `skills list` says so in as many words: `/plan unavailable — name taken by
built-in`. The same trap that turned `handoff` into `handover`; this ticket keeps its path, as
every issue does. Two older skills still carry it — `review` and `status` — and were left
alone.
