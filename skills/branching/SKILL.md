---
name: branching
description: "Git branch discipline for any change in any repo. Use before making changes in a git checkout: verify the base branch, cut a feature branch, commit frequently with atomic commits, and merge only as a merge commit with a work summary."
---

# Branching

The rules for how work moves through git in this stack: from a clean base, on a
feature branch, in commits that read as a history, back to the base as a merge
commit.

## 1. Before any change: pin the base

1. Find the base branch: `main` or `master` (some repos name their trunk
   differently — the one `git remote show origin` reports as the push target).
2. **On the base branch:** cut the feature branch from it —
   `git checkout -b feature/<slug>`. The base is never edited directly.
3. **On a different branch with unmerged work:** stop and ask the user whether
   that branch is to be merged into the base first. Do not stack a new branch
   on top of unmerged work without that decision; it bakes the lower branch's
   scope into this one.
4. **Already on the right feature branch:** continue; do not re-cut it.

## 2. During the work: commit frequently

- One logical change per commit, in dependency order: each commit leaves the
  tree in a state that makes sense on its own (tests pass where they exist, no
  half-applied renames).
- Imperative subject (`Add the invoice endpoint`, not `Added` / `adding`),
  body explains **why** the change exists, not what the diff shows.
- If work happened without commits, make the atomic commits afterwards:
  split what is in the tree into its logical changes in order, committing each
  with `git add -p` where one hunk does not belong to the next commit.
- A commit is a unit a reviewer can accept or reject alone. If two changes
  cannot be rejected independently, they are one commit.

## 3. Merging: always a merge commit, with a summary

- Merges are `git merge --no-ff` — never a fast-forward, so the branch's
  existence is visible in the graph.
- The merge commit message carries the **summary of the work**: what changed,
  what proves it works (the check and its result), and what is left. Not the
  default "Merge branch '…'" line.
  ```sh
  git merge --no-ff feature/<slug> -m "Merge feature/<slug>: <one-line summary>

  <what changed, the verification and its result, what is left>"
  ```
- **If the merge would be a fast-forward** (the base has not moved since the
  branch cut), add an empty summary commit to the feature branch first —
  `git commit --allow-empty -m "<the same summary>"` — then merge with
  `--no-ff`. The summary then exists as a real commit on the branch, and the
  merge commit records it.
- Before merging: run the project's full checks on the final tree, with
  evidence in this session. After merging: run the checks on the merged result
  before deleting the branch.
- Never rewrite the base's history. A merge that needs rebasing the feature
  first is done on the feature branch, not the base.

## 4. Previewing and dry-running merge sequences

For multi-step merge plans (branch → branch → base, several branches in an
order):

- **Map conflicts before merging**: `git merge-tree --write-tree <base> <branch>`
  (git ≥ 2.38) prints the merged tree and any conflicts without touching the
  worktree. For sequential merges, chain: take the tree hash, make a dangling
  preview parent with `git commit-tree <tree> -p <base> -p <branch>`, and
  merge-tree the next branch against it. Dangling commits are harmless.
- **Dry-run the script before the real remote**: build a throwaway local
  clone — `git clone --bare <repo> /tmp/x/origin.git`,
  `git clone /tmp/x/origin.git /tmp/x/clone`, push a synthetic placeholder
  branch (empty commit) for any remote-only branch the script merges, run the
  script, then verify the final `git log --oneline --graph` shape and each
  merge's message. Use a fresh temp dir per run; `rm -rf` of the old one gets
  blocked by the approval gate, a new path does not.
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
