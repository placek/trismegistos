# Out-of-Scope Knowledge Base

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

## When to check `docs/issues/out-of-scope/`

During triage (step 1), read all files in `docs/issues/out-of-scope/` and match the new issue by concept, not keyword ("night theme" matches `dark-mode.md`). On a match, surface it to the maintainer with the reason it was rejected and ask whether they still agree.

The maintainer may:

- **Confirm**: the new issue gets added to the existing file's "Prior requests" list, then set to `Status: wontfix`
- **Reconsider**: the out-of-scope file gets deleted or updated, and the issue proceeds through normal triage
- **Disagree**: the issues are related but distinct, proceed with normal triage

## When to write to `docs/issues/out-of-scope/`

Only when an **enhancement** (not a bug) is *rejected* as `wontfix`.

Not for a `wontfix` that is **already implemented**: that is a built feature, and recording it would poison the dedup checks. The `wontfix` comment points to where it lives.

The flow:

1. Maintainer decides a feature request is out of scope
2. Check if a matching `docs/issues/out-of-scope/` file already exists
3. If yes: append the new issue to the "Prior requests" list
4. If no: create a new file with the concept name, decision, reason, and first prior request
5. Append a comment to the issue file explaining the decision and mentioning the `docs/issues/out-of-scope/` file
6. Set the issue to `Status: wontfix`

## Updating or removing out-of-scope files

If the maintainer changes their mind about a previously rejected concept:

- Delete the `docs/issues/out-of-scope/` file
- The skill does not need to reopen old `wontfix` issues; they're historical records
- The new issue that triggered the reconsideration proceeds through normal triage
