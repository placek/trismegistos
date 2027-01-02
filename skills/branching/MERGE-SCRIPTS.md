# Previewing and dry-running merge sequences

For multi-step merge plans (branch → branch → base, several branches in an
order):

- **Map conflicts before merging**: `git merge-tree --write-tree <base> <branch>`
  (git ≥ 2.38) prints the merged tree and any conflicts without touching the
  worktree. For sequential merges, chain: take the tree hash, make a dangling
  preview parent with `git commit-tree <tree> -p <base> -p <branch>`, and
  merge-tree the next branch against it. Dangling commits are harmless.
- **Dry-run the script before the real remote**: build a throwaway local
  clone — `git clone --bare <repo> $S/origin.git`,
  `git clone $S/origin.git $S/clone` under the scratch root (`scratch`), push a placeholder
  branch (empty commit) for any remote-only branch the script merges, run the
  script, then verify the final `git log --oneline --graph` shape and each
  merge's message. Use a fresh scratch directory per run.
- **Merges inside scripts target `origin/<branch>` refs, not local branch
  names** — a checkout may lack the local branch and `git merge <name>` dies
  with "not something we can merge"; the origin ref is the state on the remote,
  which is what you want to merge. Fetch the branch list first, and let
  checkout fall back to `git checkout -b <name> origin/<name>`.
- A clone of a bare repo has only the default branch locally; create the other
  branches from `origin/<name>` refs, not bare names.
- `bash -n` plus the dry-run is the full verification available for a merge
  script when the real remote is unreachable — say so plainly. A dry-run does
  not cover the real remote's state, nor the real content of any branch you
  replaced with a placeholder.

## Conflicts that need care

- **Conflict in a tracked binary:** it is not mergeable by hand. If the local
  side's change came from a re-runnable import or build script, take the
  other side (`git checkout --theirs <file>`), re-run the script, and verify
  the result against the numbers recorded when the script first ran. A binary
  whose local change cannot be regenerated has no automatic resolution: ask
  the user which side wins.
- **Auto-merged files are not conflict-free:** for each file that merged
  cleanly, spot-check that the local edits survived — grep the merged file
  for a string only the local side wrote.
