# 07: The second stage of the write surface — editing what is already there

Status: in-progress
Type: enhancement
Blocked by: 03, 05

## Where it stands now

The writer appends and nothing else. Reorganising the backlog — recategorising, splitting,
merging, re-dating, deleting what the inbox brought in and the operator does not want — is
possible only in the app, by hand. With the inbox filling from recordings (ticket 05), that
hand-work is the part that grows.

Stage one of the surface (ticket 03) deliberately stopped before this, so that the appending
path could be trusted before an editing path existed.

## What to build

A path that changes an existing entry in `BACKLOG.xit`, with the same guarantees the
appending path has.

- Addressed by the app's own `#id=`, which every item the app has touched already carries.
- Operations: change the text, the category, the date or the rule; merge items; split one
  into several; delete.
- The file is re-parsed after every change and rolled back before anything is committed —
  one bad line voids the whole file for the app.
- Every change is its own commit with what changed in the message, because this is the one
  path that can destroy something the operator wrote himself. Git is the undo.
- An item the app has never touched has no `#id=`; say so and refuse rather than matching
  on text.

## Acceptance criteria

- [x] An item's text, category, date, rule, description and steps can each be changed, and
      the result round-trips through the reader.
- [ ] … and the app reads it. **Needs the phone**, like ticket 03's app-side half.
- [x] A merge and a split leave the file parseable — both are compositions of `diurnus_edit`,
      `diurnus_drop` and `diurnus_note` rather than operations of their own (see Comments).
- [x] A delete is recoverable from git history, and its commit names what was deleted
      (`backlog: usunięte „…”`).
- [x] Any change that would leave the file unparseable is rolled back with nothing committed —
      the same compose-splice-reparse-or-refuse order the appending path uses.
- [x] An item the app has never touched is addressed by the identifier the READER gave it,
      not by text, and a mismatch between that identifier and the text the caller expected is
      a refusal. The ticket's assumption was wrong — see Comments.
- [x] `read_only: true` withholds this path entirely — live, in `make check`: buddy's session
      gets `diurnus_today` and `diurnus_backlog` and neither writer.
- [x] `make test` passes (529 passed, 1 skipped), and `make check` reports
      `private/diurnus: loaded, tools ['diurnus_backlog', 'diurnus_drop', 'diurnus_edit',
      'diurnus_note', 'diurnus_today']`.

## Out of scope

Touching day files (`YYYY-MM-DD.xit`). Deciding *what* should be reorganised — that is
`schedule`'s proposal and the operator's call.

## Comments

2026-12-18 — Built as **two primitives, not six operations**: `diurnus_edit` changes one
entry, `diurnus_drop` removes one. A merge is one item edited and the others dropped; a split
is the original edited plus `diurnus_note` for the rest. Each step is its own commit, which is
also each step's own undo.

**The ticket's addressing was wrong.** It assumed "`#id=`, which every item the app has
touched already carries". In the real journal **three of seven** backlog items carry one, and
all three are the recurring bills: `#id=` is the repeat PATTERN's identifier (`line.ts`:
„własny identyfikator wzorca"), and `#from=` names the pattern a copy came from. For
everything else the reader synthesises `BACKLOG.xit:<n>` — an ordinal among items, which moves
the moment anything above it is added or removed.

So the address is **the identifier plus the text it was read as**, both required. A mismatch
means the list moved under the caller, and that is a refusal rather than a write one line off.
It also catches the other half of the same mistake: a right identifier with the wrong item in
mind.

Three things that fell out of the format while implementing it:

- **An item goes back on its own lines.** The backlog groups by POSITION — an item inside a
  project group carries no tag of its own — so appending a changed item somewhere
  correct-looking would quietly move it out of its project.
- **A tag is only written back if it was on the line.** `Item.cat` cannot tell a tag from a
  group's title; the original head line can, so it is re-parsed to ask.
- **`#id=` and `#from=` are carried through an edit, never invented.** Losing an id would
  orphan every copy the app has already made from that pattern.

`Item` gained `line` and `lines` (where it sits, how far it spans) so a change can be spliced;
that is what made all of the above possible without a second parser.

The running gateway still has the three-tool version: these two reach a session at the next
`make reload-hermes`.
