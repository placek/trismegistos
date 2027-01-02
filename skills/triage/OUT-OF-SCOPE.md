# Out-of-Scope Knowledge Base

Reached from `triage` steps S3 and S7 ([SKILL.md](SKILL.md)). Terms in capitals, STOP and
DONE are defined in `SKILL.md`. The steps here are OS1 to OS3.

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

## Steps

### OS1. Surface a prior rejection
- Pre: S3 recorded an out-of-scope file that matches the Issue by concept, not by keyword ("night theme" matches `dark-mode.md`).
- Do:
  1. Show the maintainer the matching file and the reason it gives for the rejection.
  2. Ask whether the maintainer still agrees with that rejection.
- Post: The maintainer answered Confirm, Reconsider or Disagree.
- Next:
  | The maintainer's answer | Go to |
  |---|---|
  | Confirm: the rejection stands | OS2 |
  | Reconsider: the rejection no longer stands | OS3 |
  | Disagree: the two requests are related but distinct | S4 |
  | Anything else | STOP |

### OS2. Record a rejected enhancement
- Pre: The maintainer decided that an `enhancement` is out of scope: OS1 answered Confirm, or S7 found the row "rejected enhancement".
- Do:
  1. Look for an out-of-scope file that matches the concept of the Issue.
  2. If a file matches, append the Issue to its "Prior requests" list.
  3. If no file matches, create one: the concept name, the decision, the reason, the first prior request.
  4. Append a comment to the Issue that explains the decision and names the out-of-scope file.
  5. Set the `Status:` line of the Issue to `wontfix`.
  6. If the Outcome names a type, set the `Type:` line of the Issue to it.
- Constraints:
  - You MUST NOT write to `docs/issues/out-of-scope/` for a `bug`.
  - You MUST NOT write there for a `wontfix` that is already implemented. That is a built feature, and a record of it would poison the deduplication check. Its comment points to where the implementation lives ([OUTCOMES.md](OUTCOMES.md)).
- Post: One out-of-scope file lists the Issue under "Prior requests"; `grep -c '^Status: wontfix' <file>` prints 1 for the Issue; the last comment of the Issue names that out-of-scope file.
- Next: Post is true → DONE. Anything else → STOP.

### OS3. Reconsider a rejection
- Pre: OS1 answered Reconsider.
- Do:
  1. Ask the maintainer whether to delete the out-of-scope file or to change it, and to what.
  2. If the answer is to delete, delete the file.
  3. If the answer is a change, edit the file as the maintainer stated.
- Constraints: You MUST NOT change the old `wontfix` Issues that the file lists. They are historical records.
- Post: The file is deleted, or it holds the stated change.
- Next: Post is true → S4. Anything else → STOP.
