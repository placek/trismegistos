# repo: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition. The skill has no reference file, and the new one adds none.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | A session works in one repository, and its working directory is that repository. | fact | definition | Definitions "Session folder" |
| I2 | 12-13 | Only `repo_select` can move it. | fact | definition | Definitions "Session folder" |
| I3 | 13 | `cd` in a terminal call moves nothing the session owns. | fact | strict step (enforcement candidate) | S1 Constraints |
| I4 | 15 | ## Steps | noise | unchanged | `## Steps` |
| I5 | 17 | Call `repo_select` with the user's words as `query` (`/repo acme api` → `"acme api"`). | action | strict step | S1.1, Parameters `query` |
| I6 | 18 | No words: call it with an empty query. | condition | parameter | Parameters `query` (default) |
| I7 | 18 | Show the list. | action | strict step | S2.2 |
| I8 | 19 | One match moves the session and says so. | fact | definition | Definitions "Result", "Moved"; S1 Next row 1 |
| I9 | 19 | Several or none move nothing. | fact | strict step | S1 Next row 3, S2 Pre |
| I10 | 19-20 | Show the `matches` as `<org>/<repo>`. | action | strict step | S2.2 |
| I11 | 20 | Let the user pick. | action | strict step | S2.4 |
| I12 | 20 | Then call again with that exact name. | action | strict step | S2.5, S2 Next |
| I13 | 21 | End the turn after a successful move. | constraint | strict step (enforcement candidate) | S3.2, S3 Constraints, S3 Post |
| I14 | 21-22 | On the desktop the move lands when the turn ends (`moved: "pending"`). | fact | definition | Definitions "Moved" |
| I15 | 22-23 | So anything run in the same turn still runs in the old folder. | fact | strict step | S3 Constraints |
| I16 | 23 | Say which repo the session is now in and stop. | action | strict step | S3.1, S3.2 |
| I17 | 23 | The next message starts there. | fact | strict step | DONE (after S3) |
| I18 | 24 | If `moved` is false, the session did not move (`not_moved_reason` says why). | condition | definition | Definitions "Not moved"; S1 Next row 2 |
| I19 | 24 | Say so. | action | strict step | S4.1 |
| I20 | 25 | Do not work as if it had. | constraint | strict step | S4 Constraints, STOP 2 |
| I21 | 25-26 | In a non-GUI session (e.g. Telegram) the move can never land (`no live GUI session owns this task`). | fact | definition | Definitions "Non-GUI session" |
| I22 | 26-27 | If the user confirms the repo anyway, continue with absolute paths and the `workdir` parameter against the listed path. | condition | strict step | S4.2, S4 Next, S5.1, S5.2, Definitions "Listed path" |
| I23 | 27-28 | The session's folder simply stays where it was. | fact | strict step | S5 Pre |
| I24 | 30 | ## Boundaries | noise | delete: a heading; I25 to I30 keep its content, and nothing cites it | none |
| I25 | 32 | Only `<org>/<repo>` under `/srv/data/projects` is offered: the sandbox mounts nothing else. | fact | definition | Definitions "Repository" |
| I26 | 33 | One repository per session. | fact | definition | Definitions "Session folder" |
| I27 | 33 | For work across repositories, open a session per repository. | condition | strict step | S1 Constraints (third) |
| I28 | 34 | Do not move this one back and forth mid-task. | constraint | strict step (enforcement candidate) | S1 Constraints (third) |
| I29 | 35 | This skill picks the folder and nothing more. | constraint | strict step | S1 Constraints (fourth) |
| I30 | 35-36 | Git state, branches and commits stay with `branching`. | fact | strict step | S1 Constraints (fourth) |
| I31 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I32 | implicit | Tell the user when the list of matches is cut (`truncated` in the result). | action | strict step | S2.3 |
| I33 | implicit | Stop when `repo_select` returns an `error` and no match list. | condition | strict step | S1 Next "Anything else" |
| I34 | implicit | Ask the user whether to work in the repository without a move. | action | strict step | S4.2 |

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I13 (no tool call after a move in the same turn), I3 (`cd` to change the repository),
I28 (no move to a second repository and back within one request), and the maximum of
3 `repo_select` calls from M4.

Scripts (S6): none. The one deterministic action is a single tool call, `repo_select`.

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I3 | a fact with no stated action | What must the agent not do? | (a) it MUST NOT use `cd` to change the repository; (b) keep the fact and state no rule | (a) **repo**: `profile/SOUL.md` ("Never `cd` to change repo.") |
| M2 | I6, I7 | no "otherwise" branch: "show the list" ends the sentence | After the full list, is the user asked to pick? | (a) yes, as for several matches (I10 to I12); (b) show the list and stop | (a) **repo**: `plugins/trismegistos/repo/tool.py` (the note "ask the user which one, then call repo_select again") |
| M3 | I9, I11 | conflict: "none" has nothing to pick from | What does the agent do with no match? | (a) say that no repository matches and ask for other words; (b) call again with an empty query and show every repository; (c) STOP | (a) **repo**: `plugins/trismegistos/repo/tool.py` (the note "no repository matches") |
| M4 | I12 | R9: "call again" is a loop with no maximum | How many `repo_select` calls for one request? | (a) 3; (b) 2; (c) 5 | (a) |
| M5 | I11 | no "otherwise" branch | What if the user picks nothing? | (a) STOP: the session stays where it is; (b) DONE with no move | (a) |
| M6 | I8 | no "otherwise" branch: the result can hold `error` (outside the roots, not inside Hermes, the project was not created) | What does the agent do with an `error`? | (a) STOP and report it; (b) call once more | (a) |
| M7 | I13 | R5: "a successful move" has no test | Which result is a successful move? | (a) `selected` has a value and `moved` is `true` or `"pending"`; (b) `moved` is `"pending"` only | (a) **repo**: `tests/test_repo.py` (`pending` and `False`); `true` comes from Hermes `tools/project_tools.py`, `_apply_workspace` |
| M8 | I21 | R5 and R6: "a non-GUI session (e.g. Telegram)" has no test | What marks a non-GUI session? | (a) `not_moved_reason` contains `no live GUI session`; (b) the reason is exactly `no live GUI session owns this task`; (c) the platform name | (a) **repo**: `tests/test_repo.py` ("no live GUI session"). Hermes has a second reason that starts with the same words, for CLI and messaging |
| M9 | I22 | "if the user confirms" names no question | Does the agent ask for the confirmation? | (a) yes, in the message that says the session did not move; (b) no: it waits until the user raises it | (a), as I34 |
| M10 | I22 | no "otherwise" branch | What if the user does not confirm, or `moved` is false in a GUI session? | (a) STOP: no work in the repository; (b) call `repo_select` again | (a) **repo**: I20 |
| M11 | I28 | R5: "mid-task" has no test | When is a second move refused? | (a) within one user request: no move to a second repository and back; a new `/repo` from the user still runs; (b) after the first move, always; (c) the agent asks before each second move | (a) **repo**: `docs/issues/repo/spec.md` ("moving mid-session is allowed but not encouraged") |
| M12 | I32 | implicit action: the result can be `truncated` | What does the agent say about a cut list? | (a) it says that the list is cut; the user can answer with other words; (b) nothing | (a) **repo**: `plugins/trismegistos/repo/settings.py` (`list_limit`: "lists the first ones and asks for a longer query") |
| M13 | I13, I16 | R4: "end the turn" and "stop" name one action | Which term? | (a) "end the turn"; (b) "stop" | (a): STOP is the skeleton's own section |
| M14 | I14, I21 | R4: "the move lands" and "moves" name one event; "folder", "working directory" and "the listed path" are not defined | Which terms? | (a) "move", "Session folder", "Listed path"; (b) keep all | (a) |
| M15 | I29 | R6: "nothing more" has no test | What may this skill not do? | (a) change git state, branches or commits (I30, the same sentence); (b) make any other tool call | (a) |

## Compact pass

- Sub-step numbers above are those of the long version; the step IDs are unchanged.
- Deleted terms: "Repository" and "Session folder" (the opening lines), "Result", "Moved" and "Not moved" (S1 Next), "Non-GUI session" (S4.2), "Listed path" (S5.1).
- M4, 3 `repo_select` calls for one request: S2 Next alone, the only way back to S1.
- M6: an answer with `error` reaches STOP through S1 Post and the last S1 Next line.
