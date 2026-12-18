# 07: The second stage of the write surface — editing what is already there

Status: ready-for-agent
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

- [ ] An item's text, category, date and rule can each be changed by id, and the app reads
      the result.
- [ ] A merge and a split both leave the file parseable and the app happy.
- [ ] A delete is recoverable from git history, and its commit names what was deleted.
- [ ] Any change that would leave the file unparseable is rolled back with nothing committed.
- [ ] An item without `#id=` is refused with the reason, and nothing is matched by text.
- [ ] `read_only: true` withholds this path entirely.
- [ ] `make test` passes.

## Out of scope

Touching day files (`YYYY-MM-DD.xit`). Deciding *what* should be reorganised — that is
`plan`'s proposal and the operator's call.
