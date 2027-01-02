---
name: schedule
description: "Use for zaplanuj, poukładaj backlog: propose days for undated backlog items against the calendar."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Schedule

A pass Paweł starts: read the backlog against the calendar and propose **which day** each
undated item should fall on. He accepts or changes the list; then it is written onto the
items that are already there.

Proposing a date is right only here: `intake` and `journal` write one only when the material
said it. The journal's model is `diurnus`'s; load it.

## 1. Read all three, and all of the backlog

- `diurnus_backlog(limit=50)` — the default is 12 and the real total is in `count`. Say the
  number you worked from, and if `count` is larger, say that too.
- `calendar_agenda(days=…)` — far enough ahead to cover the window you are proposing into.
- `diurnus_today()` — what today already holds, because today is the one day you never plan
  into.

## 2. Leave the inbox alone

Items in the **`Skrzynka`** group are unreviewed candidates (`intake`). Skip them, and say
how many are waiting. They are found by **group, not by tag**: the app strips the tag when
it files the item into the group.

## 3. What makes a day full

Two things; the proposal names which one it used:

- **the calendar** — meetings, and an all-day event is a whole day gone, not an hour of one;
- **what the backlog already dates into that day** — a `due` on another item, and a repeat
  rule that falls there. A monthly bill on the 5th is not a suggestion.

When every day in the window is full, say so rather than packing one.

## 4. Days, never quarter-hours

Propose **a day**. The grid is the app's (`diurnus`). An hour belongs in a proposal only when the material gave one (a meeting, an
appointment), and then it is the hour that was given, not one you chose.

Today is never proposed into, and nothing here writes into a day file.

## 5. Show the list, get a yes

One list, in his words: the item, the day you propose, and the half-sentence why („w czwartek
masz wolne popołudnie", „piątek jest zajęty przeglądem"). He changes what he wants to change.

Nothing is written before that yes.

## 6. Write what he accepted

A date lands on an item that **already exists**: `diurnus_edit`, one call per item, taking
the identifier the backlog gave you and the text you read it as. Read the backlog again
before writing a list you composed a while ago — an ordinal moves when anything above it
changes, and the tool refuses on text that no longer matches rather than dating the wrong
item.

When the session has no tool that can change an entry (a profile that reads the journal
read-only), say so and hand the accepted list back so he can set the dates in the
app.

Create no items here; a missing one is `journal`'s job or his.

## What this does not do

Categorising, splitting a vague item into real ones, merging duplicates: propose them in the
conversation with the items named, and do them only on his yes. A split is the original
edited plus `diurnus_note` for the rest; a merge is one item edited and the others dropped.
Each step is its own commit, and `diurnus_drop` destroys something he wrote.

Nothing here reaches `heavy` or `claudius`: the backlog and the calendar are his own data
(`private-data`).
