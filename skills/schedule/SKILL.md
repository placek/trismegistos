---
name: schedule
description: "Propose days for undated backlog items, against the calendar and what is already dated there. Use for „zaplanuj”, „poukładaj backlog”."
metadata:
  hermes:
    tags: [procedure]
---

# Schedule

A pass Paweł starts: read the backlog against the calendar and propose **which day** each
undated item should fall on. He accepts or changes the list; then it is written onto the
items that are already there.

This skill proposes dates. That is the one place where proposing one is right — `intake`
writes a date only when the material said one, precisely so that the rest of the backlog
arrives here undated rather than pre-guessed.

The journal's model is `diurnus`'s. Load it: what a category is, what the app refuses, and
why a dated item in the backlog never touches the day's grid all belong there.

## 1. Read all three, and all of the backlog

- `diurnus_backlog(limit=50)` — the default is 12 and the real total is in `count`. Planning
  from the first page and calling it the backlog is the failure mode here: say the number you
  worked from, and if `count` is larger, say that too.
- `calendar_agenda(days=…)` — far enough ahead to cover the window you are proposing into.
- `diurnus_today()` — what today already holds, because today is the one day you never plan
  into.

## 2. Leave the inbox alone

Items in the **`Skrzynka`** group are candidates he has not reviewed (`intake` put them
there). Planning one puts something unconfirmed into his week. Skip them, and say how many
are waiting — a full inbox is a reason to review, not to schedule.

They are found by **group, not by tag**: the app strips a project's tag from the line when it
files the item into the group, so inbox membership is positional once the app has saved.

## 3. What makes a day full

Two things, both of which you can see, and the proposal names which one it used:

- **the calendar** — meetings, and an all-day event is a whole day gone, not an hour of one;
- **what the backlog already dates into that day** — a `due` on another item, and a repeat
  rule that falls there. A monthly bill on the 5th is not a suggestion.

A day that holds a four-hour meeting is not a day to put three errands in. When every day in
the window is full, say so rather than packing one.

## 4. Days, never quarter-hours

Propose **a day**. The grid is the app's: it is the only thing that can refuse a collision,
and it brings a dated item to the day itself at dawn — a day later when the hour it carries
is taken. An hour belongs in a proposal only when the material gave one (a meeting, an
appointment), and then it is the hour that was given, not one you chose.

Today is never proposed into, and nothing here writes into a day file.

## 5. Show the list, get a yes

One list, in his words: the item, the day you propose, and the half-sentence why („w czwartek
masz wolne popołudnie", „piątek jest zajęty przeglądem"). He changes what he wants to change.

Nothing is written before that yes. A proposal is cheap; a date on his phone is a commitment
he did not make.

## 6. Write what he accepted

A date lands on an item that **already exists**: `diurnus_edit`, one call per item, taking
the identifier the backlog gave you and the text you read it as. Read the backlog again
before writing a list you composed a while ago — an ordinal moves when anything above it
changes, and the tool refuses on text that no longer matches rather than dating the wrong
item.

When the session has no tool that can change an entry (a profile that reads the journal
read-only), say so plainly and hand the accepted list back so he can set the dates in the
app. A list he has approved and you cannot write is still worth handing over; pretending it
was written is not.

Create no items here. An item that turns out to be missing is `journal`'s job or his, and a
new item invented inside a planning pass is one he never asked for.

## What this does not do

Categorising, splitting a vague item into real ones, merging duplicates: propose them in the
conversation with the items named, and do them only on his yes. A split is the original
edited plus `diurnus_note` for the rest; a merge is one item edited and the others dropped.
Each step is its own commit, and `diurnus_drop` destroys something he wrote — so a tidy-up
nobody asked for is not a thing to start.

Nothing here reaches `heavy` or `claudius`: the backlog and the calendar are his own data
(`private-data`).
