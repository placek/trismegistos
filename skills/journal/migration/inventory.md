# journal: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. The skill has no reference file beside it, and gains none.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | Writing something into Paweł's journal — usually a few tasks, said in one sentence. | fact | definition | Definitions "Dictation", "List" |
| I3 | 12-13 | The journal is a separate repository in the `[x]it` format; | fact | delete | none: `diurnus` owns it (its line 15) and S1.1 loads `diurnus` |
| I4 | 13-14 | `diurnus_note` appends to its backlog, commits and pushes, so the entry is on his phone a minute later. | fact | definition | Definitions "Writer" |
| I5 | 16 | It starts when he asks („zapisz to", „dopisz do zadań", „zanotuj"), | condition | strict step | S1 Pre |
| I6 | 16-17 | never on your own initiative. | constraint | strict step | S1 Constraints |
| I7 | 19-20 | A write into somebody else's journal **cannot be reviewed**: no diff, no test, only what he said and what you understood. | fact | definition | intro line above the gate table |
| I8 | 20 | Everything below is that problem. | noise | delete | none: it points at the old layout |
| I9 | 22 | The shape of an item, the category table, what the app refuses: `diurnus`. | fact | definition | intro line below the gate table |
| I10 | 22 | Load it. | action | strict step | S1.1 |
| I11 | 24-28 | He dictated it: **Read the list back and wait for „tak".** | action | strict step | gate table; S3; Definitions "Yes" |
| I12 | 28 | This is the only place a mishearing is catchable | fact | definition | gate table |
| I13 | 29 | Extracted from material: `intake`'s job, not this one: | condition | strict step | gate table; S1.2; S1 Next; DONE |
| I14 | 29 | the items go to the `Skrzynka` inbox unconfirmed and his review in the app is the gate | fact | definition | gate table |
| I15 | 31 | A dictated list is short enough to repeat; | fact | delete | none: it is the reason for I11, and S3 holds the rule |
| I16 | 31 | a transcript does not come through here. | constraint | strict step | Definitions "Dictation"; S1.2 |
| I17 | 35 | Entries in the **backlog**, one line each. | fact | definition | Definitions "Item" |
| I18 | 35-36 | An entry may carry a term, a repeat rule, a description and steps | fact | definition | Definitions "Item" |
| I19 | 36 | — but only what he actually said. | constraint | strict step | Definitions "Item"; S2 Constraints; S2 Post |
| I20 | 36-37 | The app is where a thing gets its place in the day's grid, because only the app can refuse a collision. | fact | delete | none here: `diurnus` owns it (its lines 76-79); S2 Constraints cite `diurnus` |
| I21 | 39 | Ticking a task off and putting anything into today cannot be done this way. | constraint | strict step | S2 Constraints |
| I22 | 39-40 | Changing or removing an existing entry (`diurnus_edit` / `diurnus_drop`) is a different request: | condition | strict step | S2 Constraints; Definitions "Entry" |
| I23 | 40-41 | a dictated „zapisz" is not an instruction to rearrange anything else. | constraint | strict step | S2 Constraints |
| I24 | 43 | **A project's task is a ticket, not a journal line.** | constraint | strict step | S2 Constraints |
| I25 | 43-45 | When a dictated item is real work on a repository, it belongs in that repo's `docs/issues/` (the `issues` and `tickets` skills), written out in full. | condition | strict step | Definitions "Project item"; S2 Constraints |
| I26 | 45-46 | The journal gets one general line that points at it ("projekt X: zadanie o Y"), so it is not forgotten | action | strict step | S2.2 |
| I27 | 46 | — never the ticket's contents. | constraint | strict step | S2 Constraints |
| I28 | 50 | Short items, the way he would have written them (shape: `diurnus`), | judgment | strict step | S2.1 |
| I29 | 50-51 | taking nothing beyond what was said: a missing detail stays missing. | constraint | strict step | S2 Constraints; S2 Post |
| I30 | 53 | One call carries at most 12 items. | constraint | strict step (already enforced) | Definitions "Batch"; S2 Post |
| I31 | 53 | A longer list is no longer a note: split it, or ask. | condition | strict step | S2.4; S3.1 |
| I32 | 57 | Show him the list exactly as it will go, and wait for „tak". | action | strict step (enforcement candidate) | S3.1, S3.3; S3 Post |
| I33 | 57-58 | With one obvious item, repeating it in the confirming sentence is list enough. | condition | strict step | S3.2 |
| I34 | 62 | One call for the whole list: | action | strict step | S4.1 |
| I35 | 64-68 | `diurnus_note(items=[...], kind="task", category="zakupy")` | fact | definition | the call under S4 |
| I36 | 66 | `kind="task"` # or "note", when it is not a thing to do | condition | strict step | S2.3; the call under S4 |
| I37 | 67 | `category="zakupy"` # leave it out when no category was said | condition | strict step | S4.2; S2 Constraints; the call under S4 |
| I38 | 70 | Items of different kinds go in **separate calls**: `kind` applies to the whole list. | condition | strict step | Definitions "Batch"; S2.4; S4.1 |
| I39 | 70-71 | An item that carries its own term or category goes as an object rather than a string | condition | strict step | S4.3 |
| I40 | 71-72 | — `diurnus` holds what the writer accepts. | fact | definition | intro line below the gate table; S4.3 |
| I41 | 74-75 | The tool pulls before writing and rolls back a write that would leave the file unparseable (`diurnus`). | fact | definition | S4 Constraints |
| I42 | 75 | Do not go around it with `terminal()`: the `diurnus_*` tools are the only way in. | constraint | strict step (already enforced) | S4 Constraints |
| I43 | 79 | What the tool returned. | action | strict step | S4.4; DONE |
| I44 | 79-82 | The answer carries `spoken_confirmation` and three separate states: written and pushed (it is on his phone), written and not pushed (it is in the repository, not on the phone), not committed (it is nowhere, and the next pull will break on it). | fact | definition | Definitions "State"; DONE |
| I45 | 82 | "Saved" without the tool's answer is a claim without evidence (`verify`). | constraint | strict step | DONE |
| I46 | 84-85 | When `diurnus_note` is absent from the session — a profile that reads the journal read-only, as the robot does — say so and hand the list back in your answer, so he can write it himself. | condition | strict step (already enforced) | S2 Next; DONE |
| I47 | implicit | Decide which words are a Dictation and which are material before composing. | action | strict step | S1.2; S1 Post |
| I48 | implicit | Check that the session has `diurnus_note` before asking for a yes. | action | strict step | S2 Next |
| I49 | implicit | Show a corrected list again before writing it. | action | strict step | S3.4, S3.5 |
| I50 | implicit | Read each tool answer before the next call. | action | strict step | S4.4, S4.5 |

The section headings of the original (lines 24, 33, 48, 55, 60, 77) carry no statement of
their own. "Two origins, two gates" (line 24) stays as the sentence above the gate table,
because `docs/decisions/0007-the-corpus-the-inbox-and-the-write-surface.md` says that the
skill states the split by origin "in as many words".

Scripts (S6): none. The one deterministic action is one existing tool call, `diurnus_note`.

Enforcement candidates. No new hook is built. The constraint stays in its step.

| ID | Constraint | State today |
|---|---|---|
| I11, I32 | No `diurnus_note` call for a Dictation before the List was shown and Paweł gave a Yes. | Not enforced. A `pre_tool_call` approval on `diurnus_note` could enforce it, but `intake` must stay free to write unconfirmed. |
| I6 | The skill never starts on the agent's own initiative. | Not enforced. |
| I30 | At most 12 items in one call. | Enforced by the tool: `NOTE_MAX_ITEMS` in `plugins/private/diurnus/config.py`. |
| I42 | No access to the journal through `terminal()`. | Enforced by the mount mask: `test_the_journal_is_reachable_through_one_profile_and_no_shell` in `tests/test_stack.py`. |
| I46 | A read-only profile cannot write. | Enforced by the plugin: `read_only: true` in the profile's `diurnus.yaml` registers the readers only. |

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I11, I32 | R5: „tak" has no stated range | Which answers count as the yes? | (a) „tak" or another plain affirmative, given after the list was shown; (b) the literal word „tak" only | (a) **repo**: `skills/method/SKILL.md` line 94, "the user said yes" |
| M2 | I11, I32 | no "otherwise" branch | What if he does not say yes? | (a) write nothing, STOP and wait; (b) ask again; (c) drop the list | (a) |
| M3 | I32 | R9: a correction loop with no maximum ("exactly as it will go" makes each corrected list a new read-back) | How many correction rounds before STOP? | (a) 3; (b) 5; (c) no limit while he keeps correcting | (a), as in the pilot |
| M4 | I33 | R6: "one obvious item" is not testable | When is one sentence list enough? | (a) when the List is one Item, and the sentence repeats all of it; (b) when the one Item is also a plain string with no term or category | (a) |
| M5 | I25 | R6: "real work on a repository" | What makes an item a project's task? | (a) it asks for a change to the files of a repository; (b) it names a project; (c) ask him each time | (a) |
| M6 | I25, I26 | the statement says where the task belongs, not who writes the ticket | Does this skill write the ticket in `docs/issues/`? | (a) no: it writes the pointer line only and names `issues` and `tickets` as the home of the full text; (b) yes: load `issues` and `tickets` and write the ticket first | (a): one job per procedure (`skills/README.md`), and the pointer line carries no ticket ID |
| M7 | I31 | two valid answers, no test: "split it, or ask" | What happens to a list of more than 12 items? | (a) split it into calls of at most 12, and show every call in the read-back, so the yes covers the split; (b) always ask first how to split; (c) STOP, a list that long is material | (a) **repo**: `plugins/private/diurnus/tools.py`, the refusal says „Podziel to na mniejsze wpisy" |
| M8 | I13 | no stated action: "`intake`'s job, not this one" | What does the skill do with material? | (a) load `intake` in place of this skill and write nothing here; (b) say that material goes through `intake` and STOP | (a) **repo**: `skills/method/SKILL.md` line 30 routes material to `intake`; `skills/README.md` says `journal` refuses that path |
| M9 | I28 | R6: "short" | How short is an item? | (a) the shape `diurnus` gives (a verb and one thing, his words, the 280-character cap); (b) a limit stated here | (a) **repo**: `skills/diurnus/SKILL.md`, "What an item is". Cited, not restated |
| M10 | I36 | no "otherwise" branch | Which kind when it is not clear? | (a) `task`; (b) ask | (a) **repo**: `plugins/private/diurnus/schemas.py`, "If in doubt, task" |
| M11 | I38 | conflict with the tool schema, which lets an object item carry its own `kind` | One call with a `kind` on each item, or separate calls? | (a) separate calls, one kind each; (b) one call, `kind` on each item | (a): the skill's own rule, no behaviour change |
| M12 | I39 | incomplete list: "its own term or category" leaves out repeat rule, description and steps (I18) | When does an item go as an object? | (a) whenever it carries more than its text; (b) only for a term or a category | (a) **repo**: `plugins/private/diurnus/schemas.py`, "A plain string is an entry with nothing but its text" |
| M13 | I37 | no "otherwise" branch | What if only some items of the list have a category? | (a) `category` on the call only when he said one for the whole call; an item with its own category goes as an object; (b) one call per category | (a), from I39 |
| M14 | I43 | no "otherwise" branch: the tool can answer with an error (a refused category, a rule the app cannot parse) | What follows a refusal? | (a) report the answer, do not call again, STOP; (b) remove the refused field and call again; (c) ask him and call again | (a): "What the tool returned", and a second call is a write he did not see |
| M15 | I34, I44 | no "otherwise" branch once a list is several calls | What if one call fails and calls remain? | (a) after an error or "not committed", make no more calls and report each call so far; after "written and not pushed", continue; (b) always make every call | (a): the source says of "not committed" that "the next pull will break on it" |
| M16 | I46 | the order is not stated | When is the missing tool noticed, and is a yes still asked for? | (a) after composing, before the read-back: the list goes back in the answer and no yes is asked, because nothing is written; (b) read back, take the yes, then hand the list back | (a) |
| M17 | I21 | no "otherwise" branch | What if he asks to tick a task off or to put something into today? | (a) say that the tools cannot do it; (b) write it as a new backlog item | (a) **repo**: `skills/diurnus/SKILL.md` line 76, "say so rather than promise around it" |
| M18 | I17, I22 | R4: "entry", "item", "line" and "task" name two things | Which term for which thing? | (a) "Item" for a line to write, "Entry" for a line already in the journal; (b) one term for both | (a) |
| M19 | I44 | R5: the three states have no test | How is a state read from the answer? | (a) from the answer's `pushed` and `committed` fields, with the three names the source gives; (b) from the wording of `spoken_confirmation` | (a) **repo**: `plugins/private/diurnus/tools.py`, `_confirmation` |
| M20 | S2 of the plan | a skill of rules and prose sections, with the order only implied by its headings | Is the order compose, read back, write, report the one the owner means? | (a) yes; (b) the skill is a rule skill and stays flat | (a) **repo**: the front matter tag is `procedure`, and `skills/README.md` lists it under Procedures |

## Compact pass

- Sub-step numbers above are those of the long version; the step IDs are unchanged.
- The gate table is now a sentence at the top; the table itself is owned by `diurnus`.
- Deleted terms: "Dictation" (S1.2, S1 Post), "Item" (S2), "Entry" (S2), "Project item" (S2.2), "List", "Yes" (S3 Post), "Writer" (named as `diurnus_note`).
- M3, 3 correction rounds: carried by the loop default of `method`.
- I41, pull first and roll back: deleted, owned by `diurnus`, which S1.1 loads.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- it was unclear who writes the ticket a journal line points at
