# Generated artifacts and whitelists

Generated files are ignored as patterns; the hand-maintained ones among them are
un-ignored by name. The negation mechanics cost real time, so prove each one landed
rather than assuming it did.

## Reading `git check-ignore -v`

- Run it on the path after writing the pattern: `git check-ignore -v <path>`.
- Read the **deciding pattern**, not the exit code. A line whose pattern starts
  with `!` is a negation, which means the file is NOT ignored.
- The ground truth is `git status --porcelain`: the `??` line for the path. Stage with
  `git add <dir>` and read that output — a silent add that staged nothing means the
  whitelist missed, and the exit code alone does not say so.

## Negation matches the path at every level

- `!docs/` un-ignores the directory only. Files inside it still match the blanket
  pattern and need a negation of their own.
- `!docs/*.md` reaches one level. Files in subdirectories need `!docs/**/*.md`.
- Write the deepest pattern first, then check one file in **each** subdirectory, not
  only the top one.
