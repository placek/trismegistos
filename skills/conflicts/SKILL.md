---
name: conflicts
description: "Use when resolving an in-progress git merge or rebase conflict."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Conflicts

1. **See the current state** of the merge/rebase. Check git history, and the conflicting files.

2. **Find the primary sources** for each conflict. Understand deeply why each change was made, and what the original intent was. Read the commit messages, check the PRs, check original issues/tickets.

3. **Resolve each hunk.** Preserve both intents where possible. Where incompatible, pick the one matching the merge's stated goal and note the trade-off. Do **not** invent new behaviour. Always resolve; never `--abort`.

4. Run the project's **automated checks**: the `check` target (`setup`), or without one the typecheck, then tests, then format. Fix anything the merge broke.

5. **Finish the merge/rebase.** Stage the files you resolved by name (`branching`: never `git add -A`) and commit. If rebasing, continue the rebase process until all commits are rebased.
