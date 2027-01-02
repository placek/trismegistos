---
name: diurnus
description: "Use before reading or writing the journal: items, categories, what the app refuses, what goes in the backlog."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [rule]
---

# Diurnus

Paweł's day runs on this journal, so what is in it has to be what he would have written
himself. This skill is the one home for its model — the shape of an item, the categories,
what the app refuses, and what the write surface can and cannot do. `journal`, `intake` and
`schedule` cite it; none of them restates it.

The journal is a git repository in the `[x]it` format, read and written through five tools
and no other path: `diurnus_today` and `diurnus_backlog` read; `diurnus_note` appends,
`diurnus_edit` changes and `diurnus_drop` removes an entry already there. Marking a task done
and putting one into today are the app's, by design. The checkout is
mounted into no container.

## What an item is

**A verb and one thing.** „Kupić baterie do wagi", „Oddzwonić do przychodni". „Załatwić
sprawy" is a heading, not an item.

**His words.** Names, numbers and abbreviations stay as they were said — `NIU`, `PLAY`, „u
mamy". Nothing is translated into something tidier, and nothing is added that was not said:
a missing detail is missing, not inferred.

**Short.** 280 characters is the cap and well past the point where an item has become a plan.

## Markers, categories, projects

- **`[ ]` is a task, `[?]` is a note** — something to remember rather than to do. The backlog
  takes those two. `[x]` done and `[~]` abandoned live in a day, and the app refuses them
  here.
- **A note carries no date, no repeat rule and no steps.** The app's state for a backlog note
  has nowhere to put them, so a dated note is not refused — it is read as undated, which is
  worse.
- **The category table is the app's**, in `.diurnus.toml`, and a tag resolves by its slug or
  its display name (`zakupy`, „Zakupy"). A category that is not in the table is refused.
  **A wrong category is worse than none**: leave it out when the material did not say one.
- **A project is a category marked as one**, and in `BACKLOG.xit` it is a group with the
  project's name as its title. Items written without a group land at the end of the first,
  untitled group — which is where everything that is not in a project belongs.
- **`Skrzynka` is the inbox**: the group `intake` appends candidates to. His review in the
  app is what moves them out.

## Dictated or extracted

The two origins carry different gates, and the difference is the whole reason `intake` may
write without asking:

| Origin | Gate |
|---|---|
| He dictated it | Show the list before writing it. A mishearing is only catchable here |
| Extracted from material | Append to `Skrzynka` unconfirmed; his review in the app is the gate |

## What the writer may put in the backlog

`diurnus_note` appends a new item carrying a term (`-> 2027-01-13`, or with a full
quarter-hour, `-> 2027-01-13T14:15`), a repeat rule (`#repeat="FREQ=MONTHLY;BYMONTHDAY=5"`),
description lines and steps. A rule the app cannot parse is refused with the reason before
the file is touched.

**A date goes in when the material said one.** „W czwartek", „do piątego", „co miesiąc" are
dates. Nothing said about a date means no date: an invented one arrives on his phone looking
exactly like one he set himself. Proposing a date is `schedule`'s job, after his yes.

`diurnus_edit` changes an entry that is already there and `diurnus_drop` removes one. Both
take **the identifier the reader gave you plus the text you read**, and the pair is the point:
for a recurring item the identifier is the app's own `#id=`, and for everything else it is
`BACKLOG.xit:<n>` — a POSITION among the items, which moves the moment anything above it is
added or removed. Text that no longer matches means the list moved under you: that is a
refusal, not a write one line off. On an edit, a field you leave out stays as it was and an
empty one is cleared; a removal is the only destructive call here, and its commit is the only
undo.

Two things the tools still cannot do, to be said plainly rather than promised around: tick
anything off, and put anything into **today**. A dated item waits in the backlog and the app
brings it to the day at dawn, a day later when its hour is taken — the grid, and its refusal
of a collision, belong to the app alone.

## Two facts that shape every answer

- **There are no future days.** A day's file appears at the app's midnight rollover, so
  „jutro" has no file. What recurs is still answerable: its rule and next date are in the
  backlog.
- **Many items have no title.** `[ ] -> 13:00 #sila` is the gym at one, and the category is
  all that names it. Every item carries `spoken`, already resolved — read that, not `text`.

## One bad line

The app refuses a **whole file** over one unparseable line, and that same file feeds the
calendar import. The writer composes first, re-parses after appending and rolls back before
committing; the cost of getting it wrong is the journal and the calendar, not one item. That
is also why `terminal()` is not a way in: the checkout is mounted nowhere.

## The app's sync

When the app pauses sync and names day files, read those days with
`diurnus_today`: with `pull: "ok"` the reader fetched fresh from the remote, so
what you read IS the repository's state — even when this session's checkout of
the repo is empty or unreachable. A day that comes back missing has no file in
the repo; a day that reads clean exists and parses, so the app's flag on it is a
content conflict between the phone's copy and the repo's, not a broken file.

Day files are not writable from here — the tools stop at the backlog — so
resolving the conflict is the app's sync UI and his decision: which side
overwrites which. Before he picks an overwrite, read the side that would be
replaced out loud: that is exactly what the choice loses.

Material the items came from — a recording, a mail, a pasted conversation — stays where it
is, and what may travel with an item is `private-data`'s rule.
