# schedule: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. Destinations name `SKILL.md` unless they say `RESTRUCTURE.md`.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | A pass Paweł starts | condition | strict step | S1 Pre |
| I3 | 12-13 | read the backlog against the calendar and propose **which day** each undated item should fall on. | judgment | loose step | S3 Goal, Definitions "Undated item", "Proposal" |
| I4 | 13 | He accepts or changes the list | condition | strict step | S4 Post, S4 Next, Definitions "Yes", "Accepted list" |
| I5 | 13-14 | then it is written onto the items that are already there. | action | strict step | S5 |
| I6 | 16-17 | Proposing a date is right only here: `intake` and `journal` write one only when the material said it. | fact | definition | Definitions "Proposal" |
| I7 | 17 | The journal's model is `diurnus`'s; load it. | action | strict step | S1.1 |
| I8 | 19 | Read all three, and all of the backlog | action | strict step | S1 |
| I9 | 21 | `diurnus_backlog(limit=50)` | action | strict step | S1.2 |
| I10 | 21 | the default is 12 | fact | delete | none: S1.2 fixes `limit=50`, so the default is never used |
| I11 | 21 | the real total is in `count`. | fact | strict step | S1.3 |
| I12 | 21-22 | Say the number you worked from | action | strict step | S1.3, S4.1, DONE |
| I13 | 22 | if `count` is larger, say that too. | condition | strict step | S4.2 |
| I14 | 23 | `calendar_agenda(days=…)` | action | strict step | S1.4 |
| I15 | 23 | far enough ahead to cover the window you are proposing into. | condition | definition | Parameters `days`, Definitions "Window" |
| I16 | 24 | `diurnus_today()` | action | strict step | S1.5 |
| I17 | 24-25 | what today already holds, because today is the one day you never plan into. | constraint | definition | Definitions "Window", S3 Post |
| I18 | 27 | Leave the inbox alone | constraint | strict step | S2, S2 Constraints |
| I19 | 29 | Items in the **`Skrzynka`** group are unreviewed candidates (`intake`). | fact | definition | Definitions "Inbox item" |
| I20 | 29 | Skip them | action | strict step | S2.2, S2 Constraints, Definitions "Undated item" |
| I21 | 29-30 | say how many are waiting. | action | strict step | S2.1, S4.3, DONE |
| I22 | 30 | They are found by **group, not by tag** | constraint | definition | Definitions "Inbox item" |
| I23 | 30-31 | the app strips the tag when it files the item into the group. | fact | definition | Definitions "Inbox item" |
| I24 | 33, 35 | What makes a day full: Two things | fact | definition | Definitions "Load", "Full day" |
| I25 | 35 | the proposal names which one it used | action | loose step | S3 Output format, Definitions "Full day" |
| I26 | 37 | **the calendar** — meetings | fact | definition | Definitions "Load" |
| I27 | 37 | an all-day event is a whole day gone, not an hour of one | fact | definition | Definitions "Full day", S3 Post |
| I28 | 38-39 | **what the backlog already dates into that day** — a `due` on another item, and a repeat rule that falls there. | fact | definition | Definitions "Load" |
| I29 | 39 | A monthly bill on the 5th is not a suggestion. | noise | delete | none: an example of the repeat rule that "Load" already counts |
| I30 | 41 | When every day in the window is full, say so rather than packing one. | condition | loose step | S3 criterion 4, S3 Output format, DONE |
| I31 | 43, 45 | Days, never quarter-hours. Propose **a day**. | constraint | loose step | S3 criterion 2 |
| I32 | 45 | The grid is the app's (`diurnus`). | fact | loose step | S3 criterion 2 (cited, not restated) |
| I33 | 45-46 | An hour belongs in a proposal only when the material gave one (a meeting, an appointment) | condition | loose step | S3 criterion 3 |
| I34 | 46 | and then it is the hour that was given, not one you chose. | constraint | loose step | S3 criterion 3 |
| I35 | 48 | Today is never proposed into | constraint | definition | Definitions "Window", S3 criterion 1, S3 Post |
| I36 | 48 | nothing here writes into a day file. | constraint | strict step | S5 Constraints; `RESTRUCTURE.md` S6 Constraints |
| I37 | 50 | Show the list, get a yes | action | strict step | S4 |
| I38 | 52 | One list | constraint | strict step | S4.4 |
| I39 | 52 | in his words | constraint | loose step | S3 Output format |
| I40 | 52 | the item, the day you propose, and the half-sentence why | fact | loose step | S3 Output format |
| I41 | 52-53 | („w czwartek masz wolne popołudnie", „piątek jest zajęty przeglądem") | fact | loose step | S3 Output format |
| I42 | 53 | He changes what he wants to change. | condition | strict step | S4 Next row 3, S3 criterion 5, Definitions "Accepted list" |
| I43 | 55 | Nothing is written before that yes. | constraint | strict step (enforcement candidate) | S4 Constraints, S5 Pre |
| I44 | 57, 59 | Write what he accepted. A date lands on an item that **already exists** | constraint | strict step | S5, S5.2 |
| I45 | 59 | `diurnus_edit`, one call per item | action | strict step | S5.2 |
| I46 | 59-60 | taking the identifier the backlog gave you and the text you read it as. | action | strict step | S5.2 (`id`, `expect`) |
| I47 | 60-61 | Read the backlog again before writing a list you composed a while ago | action | strict step | S5.1 |
| I48 | 61-62 | an ordinal moves when anything above it changes | fact | strict step | S5.1 (cited: `diurnus` owns the identifier) |
| I49 | 62-63 | the tool refuses on text that no longer matches rather than dating the wrong item. | fact | strict step | S5.3, S5 Post, S5 Next |
| I50 | 65-66 | When the session has no tool that can change an entry (a profile that reads the journal read-only) | condition | strict step | S4 Next row 2 |
| I51 | 66-67 | say so and hand the accepted list back so he can set the dates in the app. | action | strict step | DONE |
| I52 | 69 | Create no items here | constraint | strict step | S5 Constraints |
| I53 | 69 | a missing one is `journal`'s job or his. | fact | strict step | S5 Constraints |
| I54 | 71 | What this does not do | noise | delete | none: a heading; nothing in the repository cites it |
| I55 | 73 | Categorising, splitting a vague item into real ones, merging duplicates | fact | definition | Definitions "Restructure" |
| I56 | 73-74 | propose them in the conversation with the items named | action | strict step | S4.5 |
| I57 | 74 | and do them only on his yes. | constraint | strict step (enforcement candidate) | S4 Constraints, Definitions "Yes"; `RESTRUCTURE.md` S6 Pre |
| I58 | 74-75 | A split is the original edited plus `diurnus_note` for the rest | fact | reference | `RESTRUCTURE.md` Facts, S6.3, S6.4 |
| I59 | 75 | a merge is one item edited and the others dropped. | fact | reference | `RESTRUCTURE.md` Facts, S6.5, S6.6 |
| I60 | 76 | Each step is its own commit | fact | reference | `RESTRUCTURE.md` Facts |
| I61 | 76 | `diurnus_drop` destroys something he wrote. | fact | reference (enforcement candidate) | `RESTRUCTURE.md` Facts, S6 Constraints |
| I62 | 78 | Nothing here reaches `heavy` or `claudius` | constraint | strict step (enforcement candidate) | S1 Constraints |
| I63 | 78-79 | the backlog and the calendar are his own data (`private-data`). | fact | strict step | S1 Constraints |
| I64 | implicit | Decide which backlog items are undated. | action | strict step | S2.2, Definitions "Undated item" |
| I65 | implicit | End the pass when no item is undated. | condition | strict step | S2 Next row 2, DONE |
| I66 | implicit | Change the category of an item that Paweł said yes to. | action | reference | `RESTRUCTURE.md` S6.2 |
| I67 | implicit | Read the backlog again after a call that moves the identifiers. | action | reference | `RESTRUCTURE.md` S6.1, S6.7 |
| I68 | implicit | Say what was written. | action | strict step | DONE, STOP 1 |

No statement is a script: each call is one existing tool, and the model decides between the
calls.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I43 (no write before a Yes), I57 and I61 (`diurnus_drop` only on an item that the Yes names),
I62 (nothing reaches `heavy` or `claudius`). I36 needs none: the tools cannot write a day file
(`diurnus`).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I15 | R5, R6: "far enough ahead" and "the window" have no size | How many days is the window? | (a) 7, the agenda's own default; (b) 14; (c) ask Paweł on each run | (a), as parameter `days`, from 1 to 60. **repo**: `plugins/private/agenda/settings.py` (`days: 7`, `max_days: 60`) |
| M2 | I24, I26, I28 | R5: "full" has no threshold | When is a day full? | (a) always with an all-day event; in other cases the model judges from the Load and names the cause; (b) with an all-day event, or with 3 or more entries in the Load; (c) with any event or any dated item | (a): the original gives no number, so a number would be new behaviour |
| M3 | I25 | R5: "names which one it used" has no place | Where is the cause named? | (a) in the why of each line that names a Full day; (b) in a separate line for each Full day of the Window | (a) |
| M4 | I30 | the condition has no result for the item | What happens to an item when every day is full? | (a) its line says "no free day", nothing is written for it, the pass continues; (b) STOP; (c) a longer Window | (a) |
| M5 | I33 | R5: "the material" has no source | Where must the hour be stated? | (a) in the item's own text; (b) in a calendar event about the same thing; (c) in either | (a): the narrowest, so the fewest hours are written |
| M6 | I12, I21 | R5: "say" has no place | Where are the numbers said? | (a) with the list in S4, and in DONE when the pass ends before S4; (b) in the final report only | (a) |
| M7 | I8, I13 | conflict: "all of the backlog" and a read of 50 | What if `count` is over 50? | (a) work from the 50 and say both numbers; (b) read the rest | (a). **repo**: `plugins/private/diurnus/tools.py` clamps `limit` to 50 |
| M8 | I4, I42, I43 | R5: "that yes" has no meaning for a reply that only changes lines | Is a reply that only changes lines a yes? | (a) no: apply the change, show the list again, wait; (b) yes: write the changed list | (a): line 55 allows no write without a yes |
| M9 | I42 | R9: the change loop has no maximum | How many times may S3 run? | (a) 3; (b) 1; (c) 5 | (a), as the pilot |
| M10 | I4 | no "otherwise" branch | What if Paweł accepts a part of the list? | (a) write the lines that he accepted; (b) treat the reply as no yes | (a) |
| M11 | I47 | R6: "a while ago" is not testable | When is the backlog read again? | (a) always, as the first action of S5; (b) only when a turn or a tool call came between; (c) after a fixed number of minutes | (a): the Yes always arrives in a later turn than the first read |
| M12 | I49 | no "otherwise" branch | What follows a refusal? | (a) record it, do not repeat the call, write the other lines, then STOP and report; (b) STOP at the first refusal; (c) read again and repeat the call once | (a). **repo**: `docs/issues/intake/06-plan-against-the-calendar.md` ("A refusal from the write surface is reported, not worked around") |
| M13 | I52, I58 | conflict: "Create no items here" and a split that calls `diurnus_note` | May a split create items? | (a) the ban covers S1 to S5; a split that Paweł said yes to calls `diurnus_note` for the rest; (b) no split in this skill | (a). **repo**: `docs/issues/intake/07-the-edit-path.md`, Comments |
| M14 | I3 | R5: "undated item" | Does it include a note? | (a) tasks only; (b) tasks and notes | (a). **repo**: `skills/diurnus/SKILL.md` ("A note carries no date") |
| M15 | I3 | no "otherwise" branch | What if no item is undated? | (a) say so and end at DONE; (b) STOP | (a) |
| M16 | I50 | R5: "no tool that can change an entry" has no test | How is it detected? | (a) `diurnus_edit` is not among the session's tools; (b) a call fails | (a) |
| M17 | I56 | no modal verb | Is a proposal to categorise, split or merge required? | (a) MAY: the section is titled "What this does not do"; (b) MUST, for each item | (a) |
| M18 | I55-I59 | no order between the days and a split or merge | When is an accepted split, merge or category carried out? | (a) after the days are written, in its own step S6; (b) before the days | (a): a drop moves the identifiers, so it comes last |
| M19 | I40 | R6: "half-sentence" | How long is the why? | (a) one clause; (b) a word limit | (a) |
| M20 | I2 | R5: "starts" | What starts the pass? | (a) Paweł asks for it in the session; (b) a scheduled job may start it | (a) |
| M21 | I3, I44, I50 and others | R4: "item" and "entry"; "date" and "day"; "he" and "Paweł"; "the inbox" and "the `Skrzynka` group" | Which term stays? | one of each pair | "item", "day" (`due` for the field), "Paweł", "Inbox item" |

## Compact pass

- Sub-step numbers above are those of the long version; the step IDs are unchanged.
- Deleted terms: "Load" (folded into "Full day"), "Proposal" (S3 Goal). I6, only this skill proposes a day: owned by `diurnus`, which S1.1 loads.
- M9, 3 runs of S3: still written in S4 Next, because it counts runs and not repeats.
- `RESTRUCTURE.md` stays (one branch reads it). Its split and merge facts, I58 and I59, are now S6.3 to S6.6 alone.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- the backlog gave no `id`, so no day could be written: corrected in the plugin
- a Restructure went on after a refused call, which could lose text: note first, stop at the first refusal
- an uncommitted write counted as a success
- the last day of the window always looked free
- more than 50 items: "no undated item" was not proven
