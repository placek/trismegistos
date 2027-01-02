---
name: repo
description: "Use with /repo, or work in acme/api: choose the repo this session works in and move the working directory there."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Repo

Numbered steps; `method` holds the defaults.

A session works in one repository: a folder `<org>/<repo>` under `/srv/data/projects`, the only ones the sandbox mounts. Only `repo_select` moves it.

- `query` (default: the empty string): the user's words for the repository (`/repo acme api` → `"acme api"`).

### S1. Call `repo_select`
- Pre: the user asked for a repository, with `/repo` or by its name.
1. Call `repo_select` with `query`.
- MUST NOT use `cd` to change the repository: it moves nothing the session owns.
- MUST NOT move to a second repository and back within one request. If it needs several, tell the user to open one session per repository.
- MUST NOT change git state, branches or commits: they stay with `branching`.
- Post: the answer holds `selected` with a value, or `matches`.
- Next: `moved` is `true` or `"pending"` → S3.
- Next: `moved` is `false` → S4.
- Next: the answer holds `matches` → S2. Anything else → STOP.

### S2. Let the user pick
1. Show each match as `<org>/<repo>`. If there is none, say that no repository matches.
2. If `truncated` is true, say that the list is cut.
3. Ask the user for one `<org>/<repo>` from the list, or for other words.
4. Set `query` to the exact `<org>/<repo>` picked, or to the other words.
- Post: `query` holds the user's answer.
- Next: Post is true and S1 has run fewer than 3 times → S1. Anything else → STOP.

### S3. End the turn
1. Say which repository the session is now in (`selected`).
2. End the turn. A `"pending"` move lands only then.
- MUST NOT make a tool call after `repo_select` in this turn: it still runs in the old folder.
- Post: the message names `selected`, and no tool call follows `repo_select`.
- Next: Post is true → DONE.

### S4. Report that the session did not move
1. Say that the session did not move, and give `not_moved_reason`.
2. If the reason contains `no live GUI session` (Telegram, for example), the session can never move. Ask the user to confirm work in `selected` without a move.
- MUST NOT work as if the session had moved.
- Post: the message gives `not_moved_reason`.
- Next: you asked in sub-step 2, and the user confirms → S5. Anything else → STOP.

### S5. Work without a move
1. Name each file by its absolute path under the `path` of the answer.
2. Set the `workdir` parameter of each terminal call to that `path`.
- Post: each later call carries that `path`.

## STOP
Do not work in a repository that the session is not in.

## DONE
- After S3: its message is the report. The next message starts in the repository.
- After S5: report `selected` and the `path` that the work uses.
