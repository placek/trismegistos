# 06: Plan — days proposed against the calendar

Status: ready-for-agent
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
      calendar holds, what is already dated there).
- [ ] An accepted proposal lands on the existing item, with no new item created.
- [ ] No proposal carries an hour, and nothing is written into the current day.
- [ ] A full day is skipped, and the run says what made it full.
- [ ] A refusal from the write surface (unparseable rule, unknown category) is reported, not
      worked around.
- [ ] `make test` passes; both indexes carry `plan`.

## Out of scope

Rewriting, merging or deleting items (ticket 07). Writing the day's grid, ever.
