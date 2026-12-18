# 03: A backlog item can carry a date, a rule, a description and steps

Status: ready-for-agent
Type: enhancement
Blocked by: none

## Where it stands now

`diurnus_note` composes one line per item and appends it to the head group of `BACKLOG.xit`:
an open task (`[ ]`) or a note (`[-]`), optional category from the app's own table, at most
280 characters (`NOTE_MAX_CHARS`) and 12 items per call (`NOTE_MAX_ITEMS`). The order is
compose → append → re-parse → commit → push, and an entry that would leave the file
unparseable is rolled back before anything is committed, because the app refuses a whole file
over one bad line and that same file feeds the calendar import.

`journal.compose()` refuses everything else, with the reason written into its docstring:
*"No date, no hour, no steps — this plugin writes what somebody dictated, and anything with a
time belongs in the app where the grid can refuse a collision."*

The format itself carries all of it already — `BACKLOG.xit` holds lines like
`[ ] PLAY -> 2027-01-05 #repeat="FREQ=MONTHLY;BYMONTHDAY=5" #id=…`, indented description
lines, and indented `[ ]` steps — and `journal.parse_items()` reads every one of those back.
Only the writer is narrow.

## What to build

The writing half of what the reader already understands, on **new** items only.

- `due`: a date, optionally with an hour, written in the app's notation (`-> YYYY-MM-DD`,
  `-> YYYY-MM-DD HH:MM`).
- `repeat`: an RRULE string, validated as the app's reader would read it, refused rather
  than guessed at when it does not parse.
- A description: one or more indented lines under the item.
- Steps: indented `[ ]` lines under the description.
- Everything keeps the existing guarantees: compose first so a bad entry never touches the
  file, re-parse after appending, roll back before committing, then commit and push, and
  report the three states (`written` / `committed` / `pushed`) the tool already reports.
- Decision [0007](../../decisions/0007-the-corpus-the-inbox-and-the-write-surface.md)
  reverses `compose()`'s stated reason: an item with a date never touches the day's grid — it
  waits in the backlog and arrives at dawn, waiting a day longer when its hour is taken. Replace
  the docstring's claim rather than leaving a comment that contradicts the code.

## Acceptance criteria

- [ ] An item written with a date appears in `BACKLOG.xit` in the app's notation and the app
      brings it to the day at dawn on that date.
- [ ] An item with a date and an hour arrives with that hour, and when the hour is taken it
      waits a day rather than colliding.
- [ ] A repeat rule the app's reader cannot parse is refused, naming the rule, and the file
      is untouched.
- [ ] A description and steps round-trip: written by the plugin, read back by
      `journal.parse_items()`, shown by the app.
- [ ] A write that would leave the file unparseable is still rolled back before any commit.
- [ ] `read_only: true` still withholds the writer entirely (buddy's profile).
- [ ] `make test` passes.

## Out of scope

Editing, moving, merging or deleting an item that already exists — ticket 07. Choosing what
the date should be: this ticket only makes a date writable.
