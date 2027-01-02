---
name: branching
description: "Use before touching a checkout: pin the base, cut a feature branch, atomic commits, merge with a summary."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [rule]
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

- **Commit early and often, one success step at a time.** A commit closes a step that
  worked: the tests went green, a step of the task is done, a component or method runs.
  The moment such a step is real, commit it; do not carry it into the next one. A
  tree of many finished steps and no commits is lost work and an unreviewable diff.
  Never commit a step that is still red, and never wait for "all done" to commit.
- One logical change per commit, in dependency order: each commit leaves the
  tree in a state that makes sense on its own (tests pass where they exist, no
  half-applied renames).
- Imperative subject (`Add the invoice endpoint`, not `Added` / `adding`),
  body explains **why** the change exists, not what the diff shows. The
  subject carries no type prefix; `docs:` is the one exception (below).
- Stage by name: `git add <paths>` or `git add -p`. A checkout carries other
  people's uncommitted and untracked work, and `git add -A` or `git add .`
  would sweep it into the commit.
- Write any message that is multi-line or carries a quote character to a file and
  `git commit -F <file>`, deleting the file after. Quoted inline, a non-ASCII opener
  (`„`) paired with an ASCII closer ends the shell string early and the next bare `(`
  breaks the command.
- If work happened without commits, make the atomic commits afterwards:
  split what is in the tree into its logical changes in order, committing each
  with `git add -p` where one hunk does not belong to the next commit.
- A commit is a unit a reviewer can accept or reject alone. If two changes
  cannot be rejected independently, they are one commit.
- **Docs are their own commits**, subject `docs: <what changed>` with a body
  that says why, touching docs paths only, placed after the code commit they
  describe on the same branch (what to write is the `docs` skill's business).
- **A commit-only request commits only.** When the user asks to commit named
  changes ("just commit X, lowest effort"), stage and commit exactly those files
  as-is: no check-suite runs, no extra edits to satisfy a check. A known failing
  check is reported in one line in the summary, not fixed unasked.
- Commit as part of the work on the feature branch. Push when the user or the
  task asks for it. Amending or rewriting commits is for unpublished commits
  only; published history stays as it is.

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
- Before merging and again on the merged result, run the `verify` gate; delete
  the branch only after the merged result passes.
- **The base moves forward by merge, never by rebase.** A merge that needs the
  feature rebased first is rebased on the feature branch; a base diverged from its
  remote takes the remote ref as a merge into itself.
- **Conflict in a tracked binary:** it is not mergeable by hand. If the local
  side's change came from a re-runnable import or build script, take the
  other side (`git checkout --theirs <file>`), re-run the script, and verify
  the result against the numbers recorded when the script first ran. A binary
  whose local change cannot be regenerated has no automatic resolution: ask
  the user which side wins.
- **Auto-merged files are not conflict-free:** for each file that merged
  cleanly, spot-check that the local edits survived — grep the merged file
  for a string only the local side wrote.

## 4. Scratch branches

Throwaway work (a prototype, a research capture, an experiment) lives on
`scratch/<slug>`, cut from the base like any feature branch. This is the branch rule only;
where a throwaway *file* lives is the `scratch` skill's. A scratch branch
is never merged: it is deleted when the work is done, or kept as a primary
source and named in the ticket or doc that cites it. The stop-and-ask check in
section 1 applies to feature branches only; whatever the scratch work proved is
carried onto a normal feature branch by new commits.

## 5. Multi-branch merge plans

Merging several branches in an order, or scripting merges, follows
[`MERGE-SCRIPTS.md`](MERGE-SCRIPTS.md): previewing conflicts, dry-running
against a throwaway clone, and which refs a script merges.

## 6. Session tags: where this session left off

So work can be picked up without the session's conversation, a session marks
the last place it worked: when it ends on a branch — merged or not — tag
the branch tip with its own session id:

```sh
git tag -f session/<session-id> <branch>
git push origin session/<session-id>
```

- `<session-id>` is this conversation's session id — the newest entry in
  `session_search` (e.g. `20261219_085200_967ef587`).
- Move the tag with `-f` each time the session lands another commit on the
  branch; it always marks that session's last work, nothing older.
- The tag is a pointer, not a decision: it says where the session stopped
  (check it out and continue from there); merging is still section 3's
  business, and a deleted branch takes its tag with it.
- A session that ends without touching a branch tags nothing.
