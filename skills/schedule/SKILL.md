---
name: schedule
description: "Use for zaplanuj, poukładaj backlog: propose days for undated backlog items against the calendar."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Schedule

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `days` (optional, default 7, from 1 to 60): how many days ahead the Window reaches.

## Definitions
- "Window": the days from tomorrow to `days` days ahead. Today is not in it.
- "Inbox item": an item in the `Skrzynka` group: an unreviewed candidate (`intake`). Find it by group, not by tag: the app strips the tag when it files the item.
- "Undated item": a backlog task with no `due` that is not an Inbox item. A note takes no day (`diurnus`).
- "Load": what a day already holds: its calendar events, each `due` on it, each repeat rule that falls on it.
- "Full day": a day with an all-day event, or with a Load that you judge leaves no room. Its cause is the calendar or the backlog.
- "Proposal": one day for one Undated item. Only this skill proposes a day: `intake` and `journal` write one only when the material said it.
- "Restructure": a category for an item, a split of a vague item, or a merge of duplicates.
- "Yes": a reply from Paweł that accepts lines of the list, a Restructure, or both. A reply that only changes lines is not a Yes.
- "Accepted list": the lines and each Restructure that the Yes covers, with each change that the Yes states.

## Steps

### S1. Read the backlog, the calendar and today
- Pre: Paweł asked for this pass.
- Do:
  1. Load `diurnus`: it owns the journal's model.
  2. Call `diurnus_backlog(limit=50)`.
  3. Record the number of items returned, and `count`: the real total.
  4. Call `calendar_agenda(days=<days>)`.
  5. Call `diurnus_today()`.
- Constraints: In every step, you MUST NOT send backlog or calendar content to `heavy` or `claudius`: it is Paweł's own data (`private-data`).
- Post: Each of the three calls returned its data.
- Next: Post is true → S2. Anything else → STOP.

### S2. Set the Inbox items aside
- Pre: S1 Post is true.
- Do:
  1. Count the Inbox items.
  2. Record which items are Undated items.
- Constraints: You MUST NOT change an Inbox item or propose a day for it.
- Post: The count is recorded, and no Inbox item is recorded as an Undated item.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and at least one Undated item exists | S3 |
  | Post is true, and no Undated item exists | DONE |
  | Anything else | STOP |

### S3. Propose the days
- Pre: S2 Post is true, or S4 sent you here.
- Do (loose step):
  - Goal: give each Undated item one Proposal.
  - Criteria:
    1. The day is in the Window, and it is not a Full day.
    2. The Proposal is a day, not an hour: the grid is the app's (`diurnus`).
    3. If the item's own text states an hour (a meeting, an appointment), the Proposal carries that hour and no other.
    4. If every day in the Window is a Full day, the item gets no Proposal. No Full day is packed.
    5. Each change Paweł asked for in S4 is applied.
  - Output format: one line for each item: the item in Paweł's words, the day or "no free day", and a why of one clause („w czwartek masz wolne popołudnie", „piątek jest zajęty przeglądem"). A why that names a Full day names its cause.
- Post: Each Undated item has one line. No line names today or a day with an all-day event.
- Next: Post is true → S4. Anything else → STOP.

### S4. Show the list and get a Yes
- Pre: S3 Post is true.
- Do:
  1. Say the number of items read.
  2. If `count` is larger than that number, say `count` too.
  3. Say the number of Inbox items that wait.
  4. Show the S3 lines as one list.
  5. You MAY propose a Restructure in the conversation, with its items named.
  6. Wait for Paweł's reply.
- Constraints: You MUST NOT call `diurnus_edit`, `diurnus_note` or `diurnus_drop` before a Yes.
- Post: Paweł's reply is a Yes.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and the session has `diurnus_edit` | S5 |
  | Post is true, and the session has no `diurnus_edit` | DONE |
  | Paweł changed lines without a Yes, and S3 has run fewer than 3 times | S3 |
  | Anything else | STOP |

### S5. Write the accepted days
- Pre: S4 sent you here.
- Do:
  1. Call `diurnus_backlog(limit=50)` again: an identifier can move (`diurnus`).
  2. For each day on the Accepted list, call `diurnus_edit` once with the item's `id`, `expect` and `due`.
  3. If the tool refuses a call, record the refusal and do not repeat the call.
- Constraints:
  - You MUST NOT create an item with `diurnus_note`: a missing item is `journal`'s job or Paweł's.
  - You MUST NOT write into a day file.
- Post: The tool refused no call.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and the Accepted list holds a Restructure | S6 in [`RESTRUCTURE.md`](RESTRUCTURE.md) |
  | Post is true | DONE |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last tool call and its output, and each day already written.
2. Do not try another approach.
3. Wait for Paweł.

## DONE
Report each day written and each Restructure carried out, as the tool's answers state them, and each item with no free day.
- If S2 sent you here, say that no Undated item exists, and say the numbers of S4.1 to S4.3.
- If S4 sent you here, say that the session cannot change an item. Hand the Accepted list back, so that Paweł sets the days in the app.
