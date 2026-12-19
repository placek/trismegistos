# 02: Category tags in frontmatter

Status: done
Type: enhancement
Blocked by: none

## What to build

Make a skill's category machine-readable, in one home.

- Every hand-authored skill carries `metadata.hermes.tags` with exactly one of `rule`,
  `procedure`, `orchestrator`. Hermes reads `metadata.hermes.*` before top-level `tags`,
  so that is where it goes.
- `tests/test_stack.py` asserts: every skill directory has a tag; the tag matches the
  category table that names the skill in `skills/README.md`; no skill is named by two
  tables.
- `skills/README.md` says the tag is the category's one home, and that the hook and the
  test both read it.

## Acceptance criteria

- [x] every `skills/*/SKILL.md` has exactly one category tag
- [x] the tag of each skill equals the category table it appears under
- [x] a tag changed by hand without its table fails `make test`
- [x] `make test` passes

## Out of scope

- Vendor (`autonomous-ai-agents/`) and agent-authored (`.curated/`) skills: not ours to
  categorise.
