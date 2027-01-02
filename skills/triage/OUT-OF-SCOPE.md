# Out-of-Scope Knowledge Base

Reached from `triage` S3 and S7. The terms, STOP and DONE are those of
[SKILL.md](SKILL.md). The steps here are OS1 to OS3.

The `docs/issues/out-of-scope/` directory in a repo stores persistent records of rejected feature requests. It serves two purposes:

1. **Institutional memory**: why a feature was rejected
2. **Deduplication**: a new issue matching a prior rejection surfaces the previous decision instead of re-litigating it

## Directory structure

```
docs/issues/out-of-scope/
├── dark-mode.md
├── plugin-system.md
└── graphql-api.md
```

One file per **concept**, not per issue. Multiple issues requesting the same thing are grouped under one file.

## File format

Write it like a short design document, readable by someone meeting it for the first time.

```markdown
# Dark Mode

This project does not support dark mode or user-facing theming.

## Why this is out of scope

The rendering pipeline assumes a single color palette defined in
`ThemeConfig`. Supporting multiple themes would require:

- A theme context provider wrapping the entire component tree
- Per-component theme-aware style resolution
- A persistence layer for user theme preferences

This is a significant architectural change that doesn't align with the
project's focus on content authoring. Theming is a concern for downstream
consumers who embed or redistribute the output.

```ts
// The current ThemeConfig interface is not designed for runtime switching:
interface ThemeConfig {
  colors: ColorPalette; // single palette, resolved at build time
  fonts: FontStack;
}
```

## Prior requests

- `docs/issues/dark-mode.md`: "Add dark mode support"
- `docs/issues/night-theme.md`: "Night theme for accessibility"
```

### Naming the file

A short kebab-case name for the concept, recognisable without opening the file.

### Writing the reason

The reason is substantive and durable: project scope, a technical constraint, or a strategic decision. Temporary circumstances ("too busy right now") are deferrals, not rejections.

### OS1. Surface a prior rejection
- Pre: S3 recorded a file that matches by concept, not by keyword ("night theme" matches `dark-mode.md`).
1. Show the maintainer the matching file and the reason it gives for the rejection.
2. Ask whether the maintainer still agrees with that rejection.
- Post: the maintainer answered Confirm, Reconsider or Disagree.
- Next: Confirm, on a `bug` → S7, with the Outcome `wontfix`.
- Next: Confirm, on an `enhancement` → OS2.
- Next: Reconsider, the rejection no longer stands → OS3.
- Next: Disagree, the two requests are related but distinct → S4.

### OS2. Record a rejected enhancement
- Pre: the maintainer decided that an `enhancement` is out of scope, in OS1 or in S7.
1. Look for an out-of-scope file that matches the concept of the issue.
2. If a file matches, append the issue to its "Prior requests" list.
3. If no file matches, create one: the concept name, the decision, the reason, the first prior request.
4. Append a comment to the issue that explains the decision and names the out-of-scope file.
5. Set the issue's `Status:` line to `wontfix`, and its `Type:` line if the Outcome names a type.
- MUST NOT write to `docs/issues/out-of-scope/` for a `bug`.
- MUST NOT write there for a `wontfix` that is already implemented: a record of a built feature would poison the deduplication check.
- Post: one out-of-scope file lists the issue under "Prior requests"; `grep -c '^Status: wontfix' <file>` prints 1 for the issue; its last comment names that out-of-scope file.
- Next: Post is true → DONE.

### OS3. Reconsider a rejection
1. Ask the maintainer whether to delete the out-of-scope file or to change it, and to what.
2. Delete it, or edit it, as the maintainer stated.
- MUST NOT change the old `wontfix` issues that the file lists. They are historical records.
- Post: the file is deleted, or it holds the stated change.
- Next: Post is true → S4.
