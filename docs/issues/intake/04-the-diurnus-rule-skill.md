# 04: A rule skill for the journal's model, and the language rule

Status: ready-for-agent
Type: enhancement
Blocked by: 03

## Where it stands now

The journal's model is spread across the things that touch it: the category table lives in
the app's settings and is read by `journal.categories()`, what an item should look like is
in the `journal` skill's prose, what the app refuses is in `compose()`'s exceptions, and the
project-group convention is visible only in `BACKLOG.xit` itself. Three skills are about to
need all of it — `intake`, `plan` and `journal` — and `skills/README.md`'s ownership table
has no row for it.

Separately: `journal/SKILL.md` is written in Polish. The rule that skills are written in
English while the content they produce is in the operator's language is now settled, and
`authoring` is where it belongs — it already owns how a document an agent reads is written.
`docs` carries the matching rule for documentation and is not the home for this one.

## What to build

- **`skills/diurnus/SKILL.md`**, tagged `metadata.hermes.tags: [rule]`, owning:
  - what an item is (verb first, one thing per item, his words not the agent's),
  - the category table: that it is the app's, how a name resolves, and that a wrong category
    is worse than none,
  - what the app refuses (no `[x]` in the backlog, a category outside the table, a line that
    does not parse — and that one bad line voids the whole file),
  - project groups, and the `Skrzynka` group as the inbox (ticket 05 fills it),
  - what the write surface can and cannot do after ticket 03, pointing at the plugin rather
    than restating its limits,
  - the division of labour: dictated items are confirmed, extracted items are reviewed in the
    app.
- **`authoring`** gains the language rule in one place: skills in English, their output in
  the operator's language.
- **Both indexes**: the category table in `skills/README.md` and the row in the root
  `README.md` skill index — `tests/test_stack.py` parses that table and fails on a skill
  without a row.
- **The ownership table** in `skills/README.md` gains "the journal's model → `diurnus`", and
  `journal` cites it instead of restating the model.

## Acceptance criteria

- [ ] `skills/diurnus/SKILL.md` exists, tagged `rule`, with `name` matching the directory.
- [ ] It is the only home for the journal's model; `journal` cites it and no longer restates
      the category or item rules.
- [ ] `authoring` states the language rule once.
- [ ] Rows exist in both indexes and `make test` passes.
- [ ] `skills list` shows it, and the gate hook reads its tag (an untagged skill silently
      disables gating).

## Out of scope

Translating `journal` itself — that happens in ticket 05, where the file is open anyway.
