# Updating an existing agent-instruction file

When the task is a merge into an existing `AGENTS.md` / `CLAUDE.md` rather than a fresh write:

- **Read the current file in full, in this task, immediately before writing.** The write tool refuses to overwrite a file whose last full read is an older turn — and it should: a stale conversation copy silently drops any edits made in the meantime. A prior-turn read does not count; re-read after any intervening change.
- **One file owns each section.** If both `AGENTS.md` and `CLAUDE.md` exist and both carry the same rules, keep one copy and make the other a pointer to it. Two copies of one section drift, and the drift stays invisible until an agent follows the stale copy.
- **Budget the lines before finishing.** An `AGENTS.md` loads every session, so every line spends context: target under ~100 lines total, and trim to the budget as the final step, not as an afterthought.
- **Preserve the user's wording.** Merge in only what is missing or verifiably stale; minimal surgical edits over rewrites, even when the file is below the bar.
