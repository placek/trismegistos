---
name: repo
description: "Use with /repo, or work in acme/api: choose the repo this session works in and move the working directory there."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Repo

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `query` (optional, default: the empty string): the user's words for the Repository (`/repo acme api` → `"acme api"`).

## Definitions
- "Repository": a folder `<org>/<repo>` under `/srv/data/projects`. `repo_select` offers no other folder: the sandbox mounts nothing else.
- "Session folder": the session's working directory. A session works in one Repository, and the Session folder is that Repository. Only `repo_select` moves it.
- "Result": the JSON that `repo_select` returns.
- "Moved": the Result has a `selected` value, and `moved` is `true` or `"pending"`. On the desktop, `moved: "pending"` means that the session moves when the turn ends.
- "Not moved": the Result has a `selected` value, and `moved` is `false`. `not_moved_reason` states why.
- "Non-GUI session": a session whose `not_moved_reason` contains `no live GUI session` (in full: `no live GUI session owns this task`). Telegram is one. Such a session can never move.
- "Listed path": the `path` value of the Result.

## Steps

### S1. Call `repo_select`
- Pre: The user asked for a Repository: with `/repo`, or by its name.
- Do:
  1. Call `repo_select` with `query`.
- Constraints:
  - You MUST NOT use `cd` to change the Repository: `cd` in a terminal call moves nothing the session owns.
  - You MUST NOT call `repo_select` more than 3 times for one user request.
  - You MUST NOT move the session to a second Repository and back within one user request. If a request needs several Repositories, tell the user to open one session per Repository.
  - You MUST NOT change git state, branches or commits: they stay with `branching`.
- Post: `repo_select` returned a Result.
- Next:
  | Result | Go to |
  |---|---|
  | Moved | S3 |
  | Not moved | S4 |
  | The Result has `matches` | S2 |
  | Anything else | STOP |

### S2. Let the user pick
- Pre: The Result has `matches`. The session did not move.
- Do:
  1. If `matches` is empty, say that no Repository matches.
  2. If `matches` is not empty, show each match as `<org>/<repo>`.
  3. If `truncated` is true, say that the list is cut.
  4. Ask the user for one `<org>/<repo>` from the list, or for other words.
  5. If the user picks from the list, set `query` to that exact `<org>/<repo>`.
  6. If the user gives other words, set `query` to those words.
- Post: `query` holds the user's answer.
- Next: Post is true and S1 has run fewer than 3 times → S1. Anything else → STOP.

### S3. End the turn
- Pre: The Result is Moved.
- Do:
  1. Say which Repository the session is now in (`selected`).
  2. End the turn.
- Constraints: You MUST NOT make a tool call after `repo_select` in this turn: it still runs in the old Session folder.
- Post: The message names `selected`, and no tool call follows `repo_select` in this turn.
- Next: Post is true → DONE. Anything else → STOP.

### S4. Report that the session did not move
- Pre: The Result is Not moved.
- Do:
  1. Say that the session did not move, and give `not_moved_reason`.
  2. If this is a Non-GUI session, ask the user to confirm work in `selected` without a move.
- Constraints: You MUST NOT work as if the session had moved.
- Post: The message states that the session did not move, with `not_moved_reason`.
- Next: Non-GUI session, and the user confirms the Repository → S5. Anything else → STOP.

### S5. Work without a move
- Pre: S4 sent you here. The Session folder stays where it was.
- Do:
  1. Name each file by its absolute path under the Listed path.
  2. Set the `workdir` parameter of each terminal call to the Listed path.
- Post: Each call after this step carries the Listed path: as `workdir`, or as the start of a file path.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach. Do not work in a Repository that the session is not in.
3. Wait for the user.

## DONE
- After S3: the S3 message is the report. The next message starts in the Repository.
- After S5: report `selected` and the Listed path that the work uses.
