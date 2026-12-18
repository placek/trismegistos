# 04: A rule skill for the journal's model, and the language rule

Status: done
Type: enhancement
Blocked by: 03

## Where it stands now

The journal's model is spread across the things that touch it: the category table lives in
the app's settings and is read by `journal.categories()`, what an item should look like is
in the `journal` skill's prose, what the app refuses is in `compose()`'s exceptions, and the
project-group convention is visible only in `BACKLOG.xit` itself. Three skills are about to
need all of it — `intake`, `schedule` and `journal` — and `skills/README.md`'s ownership table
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

- [x] `skills/diurnus/SKILL.md` exists, tagged `rule`, with `name` matching the directory
      (4.6 KB against the 6 KB body cap, description 158 bytes against 160).
- [x] It is the only home for the journal's model; `journal` cites it and no longer restates
      the category or item rules.
- [x] `authoring` states the language rule once — in `SKILL-MECHANICS.md`, which its body
      already points at for every skill it writes, because the body had 21 bytes of headroom.
- [x] Rows exist in both indexes and `make test` passes (501 passed, 1 skipped) — including
      the four stack rules that bind a new rule skill: the README index, `method`'s
      act-to-rule table, the category table, and exactly one category.
- [x] `skills list` shows it (`diurnus … enabled`, after `make reload-hermes` on
      2026-12-18), and the gate hook reads its tag — `trismegistos/gate: loaded, hooks
      ['on_session_end', 'post_tool_call', 'pre_tool_call']` in the same `make check`, over a
      skills tree whose tags `make test` holds to the category tables.

## Out of scope

Translating `journal` itself — that happens in ticket 05, where the file is open anyway.

## Comments

2026-12-18 — Built. `diurnus` owns the model: what an item is, the markers and why a backlog
note carries no date (the app's state for one has nowhere to put it, so a dated note is read
as undated rather than refused), the category table and its projects, the `Skrzynka` inbox,
the two origins and their two gates, what `diurnus_note` may now write, the two facts that
shape every answer (no future days, many items have no title), and the one bad line that
voids a whole file.

The language rule went to `authoring/SKILL-MECHANICS.md` rather than its body, and the body's
existing pointer now names it: "frontmatter, language, invocation and router skills". The
same sentence is the branch — it fires whenever the document being written is a skill.

`journal` keeps its ritual (show the list, the tool call, what to say back) and now cites
`diurnus` for the shape of an item. It is still in Polish; the translation is ticket 05,
where the file is open anyway.
