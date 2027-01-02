---
name: schedule
description: "Use for zaplanuj, poukładaj backlog: propose days for undated backlog items against the calendar."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Schedule

Numbered steps; `method` holds the defaults.

- `days` (default 7, from 1 to 59): how many days ahead to plan.
- "Window": the days from tomorrow to `days` days ahead. Today is never in it.
- "Inbox item": an unreviewed candidate (`intake`) in the `Skrzynka` group. Find it by group, not by tag: the app strips the tag.
- "Undated item": a backlog task, not a note, with no `due`, that is not an inbox item.
- "Full day": a day with an all-day event, or one that you judge has no room left. Count its calendar events, each `due` on it and each repeat rule that falls on it.
- "Restructure": a category for an item, a split of a vague item, or a merge of duplicates.
- "Yes": a reply from Paweł that accepts lines of the list, a Restructure, or both. A reply that only changes lines is not a Yes.
- "Accepted list": the lines and each Restructure that the Yes covers, with the changes it states.

### S1. Read the backlog, the calendar and today
- Pre: Paweł asked for this pass.
1. Load `diurnus`.
2. Call `diurnus_backlog(limit=50)`. Record the number of items returned, and `count`, the real total.
3. Call `calendar_agenda(days=<days + 1>)`: its answer ends at the midnight that starts the last day.
4. Call `diurnus_today()`.
- In every step, MUST NOT send backlog or calendar content to `heavy` or `claudius` (`private-data`).
- Post: each of the three calls returned its data.

### S2. Set the inbox items aside
1. Count the inbox items.
2. List the undated items.
- MUST NOT change an inbox item or propose a day for it.
- Post: the count is recorded, and the list holds no inbox item.
- Next: the list is empty → DONE.

### S3. Propose the days
- Goal: one day for each undated item.
- Criteria:
  - The day is in the window and is not a full day. If every day is full, propose none rather than pack one.
  - It is a day, not an hour: the grid is the app's (`diurnus`). Only an hour the item's own text states (a meeting, an appointment) goes with it.
  - Each change Paweł asked for in S4 is applied.
- Output: one line for each item: the item in his words, the day or "no free day", and a why of one clause („w czwartek masz wolne popołudnie", „piątek jest zajęty przeglądem"). A why that names a full day says what fills it: the calendar or the backlog.
- Post: each undated item has one line. No line names today or a day with an all-day event.

### S4. Show the list and get a Yes
1. Say how many items you read. If `count` is larger, say `count` too.
2. Say how many inbox items wait.
3. Show the S3 lines as one list.
4. You MAY propose a Restructure, with its items named.
5. Wait for his reply.
- MUST NOT call `diurnus_edit`, `diurnus_note` or `diurnus_drop` before a Yes.
- Post: his reply is a Yes.
- Next: a Yes, but the session has no `diurnus_edit` → DONE.
- Next: he changed lines without a Yes, and S3 has run fewer than 3 times → S3.

### S5. Write the accepted days
1. Call `diurnus_backlog(limit=50)` again: an identifier can move (`diurnus`).
2. For each accepted day, call `diurnus_edit` once with the item's `id`, `expect` and `due`.
- MUST NOT create an item (`journal`'s job or Paweł's) or write into a day file.
- MUST NOT repeat a refused call, or make another call after it.
- Post: each answer has `committed: true`.
- Next: Post is true, and the Accepted list holds a Restructure → S6 in [`RESTRUCTURE.md`](RESTRUCTURE.md).

## STOP
Report each day and each part of a Restructure already written, and the refusal or the answer without `committed: true`.

## DONE
Report each day written and each Restructure carried out, as the tool's answers state them, and each item with no free day.
- From S2: say that no undated item is among those you read, with the numbers that S4 says.
- From S4: say that the session cannot change an item, and hand the Accepted list back, so that he sets the days in the app.
