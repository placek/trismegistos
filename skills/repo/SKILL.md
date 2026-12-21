---
name: repo
description: "Choose the repo this session works in: /repo, or 'work in acme/api'. Moves the session's working directory so the terminal, git status and diff run there."
metadata:
  hermes:
    tags: [procedure]
---

# Repo

A session works in one repository, and its working directory is that repository. Only
`repo_select` can move it: `cd` in a terminal call moves nothing the session owns, and the
Desktop's branch and diff follow the session's directory, not a shell's.

## Steps

1. **Call `repo_select` with the user's words** as `query` (`/repo acme api` → `"acme api"`).
   No words: call it with an empty query and show the list.
2. **One match** moves the session and says so. **Several or none** move nothing: show the
   `matches` as `<org>/<repo>`, let the user pick, then call again with that exact name.
3. **End the turn after a successful move.** On the desktop the move lands when the turn
   ends (`moved: "pending"`), so anything run in the same turn still runs in the old
   folder. Say which repo the session is now in and stop; the next message starts there.
4. **If `moved` is false**, the session did not move (`not_moved_reason` says why). Say so
   and do not work as if it had. In a non-GUI session (e.g. Telegram) the move can never
   land (`no live GUI session owns this task`); if the user confirms the repo anyway,
   continue with absolute paths and the `workdir` parameter against the listed path — the
   session's folder simply stays where it was.

## Boundaries

- Only `<org>/<repo>` under `/srv/data/projects` is offered: the sandbox mounts that tree
  and nothing else, so a directory outside it would silently be `/root` in the container.
- One repository per session. For work across repositories, open a session per repository;
  do not move this one back and forth mid-task.
- This skill picks the folder and nothing more: git state, branches and commits stay with
  `branching`.
