# 02: The corpus plugin, and the rules for what leaves it

Status: done
Type: enhancement
Blocked by: 01

## Where it stands now

Ticket 01 leaves transcripts on disk that nothing can read but `terminal()`. The three
private plugins in `plugins/private/` are the pattern to copy: `mail` and `agenda` are
read-only *by construction* — no writing subcommand is reachable from any code path — each
reads its settings from `<name>.yaml` beside `config.yaml`, and each is listed in
`profile/config.yaml` under `plugins.enabled`, which is kept sorted because Hermes rewrites
that list sorted.

`private-data` is the rule skill that already owns what may leave a profile holding the
operator's own data: the reference-not-content rule, the private extract root, and naming a
file for what it is rather than what it contains.

## What to build

- **`plugins/private/corpus`** with two tools and no third:
  - `corpus_search(query, …)` — matches over the transcripts' text, returning each hit's
    identifier, header and the matching lines, never a whole record.
  - `corpus_show(id)` — one record, the identifier being its recording start time
    (`20261218-1430`).
  - Read-only by construction: no code path writes, renames or deletes under `~/.corpus`.
    The pipeline is the only writer.
  - No index. ripgrep over dated directories is the implementation until it measurably
    stops being enough; `~/.mail`'s notmuch is a precedent for the store's shape, not an
    instruction to build a second index.
- **Settings** in `corpus.yaml` beside `config.yaml`: the store's root and the search
  result caps.
- **Registration** in `profile/config.yaml` (`plugins.enabled`, sorted) with the comment
  block above the list, as the other private plugins have.
- **The rules, appended to `private-data`**: a transcript never leaves the corpus; what
  reaches the journal is the operator's own wording plus `src: corpus:<id>`, never a quote;
  a record is named for what it is; nothing from the corpus ever reaches `heavy` or
  `claudius` — not as a card, not as a reference, not as "just the relevant line".

## Acceptance criteria

- [x] `corpus_search` finds a record by a phrase from its transcript and returns its
      identifier and header without the full text — case and Polish diacritics folded, every
      term required.
- [x] `corpus_show` returns one record by identifier, and refuses an identifier outside the
      store root (no `..`, no symlink out) — the path is derived from the identifier's digits
      rather than taken from it, and resolved against the root afterwards.
- [x] No code path in the plugin writes, renames or deletes anything under the store —
      asserted over the AST, so a future edit that adds one has to delete the test.
- [x] A missing or empty store answers with an explanation rather than an exception, and the
      two cases say different things.
- [x] `make test` passes, including the stack-consistency rules in `tests/test_stack.py`
      (501 passed, 1 skipped, 2026-12-18).
- [x] `private-data` carries the corpus rules, and no other skill restates them.
- [x] The tools reach a session — `make reload-hermes`, 2026-12-18 11:06: `private/corpus:
      loaded, tools ['corpus_search', 'corpus_show']`, and both are in the `coding` toolset,
      which is what `coding_context: focus` collapses the session's tools to.

## Out of scope

Extraction into journal items (ticket 05). Any write path into the corpus.

## Comments

2026-12-18 — Built: `plugins/private/corpus/` (`store.py` reads, `tool.py` registers,
`settings.py` for `corpus.yaml`), registered in `profile/config.yaml`, and 14 tests in
`tests/test_private.py` beside mail's and agenda's.

Two bounds that were not in the ticket and turned out to matter. An hour of speech is some
50,000 characters, so `corpus_show` hands a record over **in parts** and says how many there
are — a silent truncation would let a model summarise the first slice as the conversation.
And an empty `query` is not an error but the most recent records, which is what „co nagrałem
dzisiaj" asks for.

The corpus rules went into `private-data` as [`CORPUS.md`](../../../skills/private-data/CORPUS.md)
rather than into its body: the body was 107 bytes under the tested 6 KB cap. The same pass
disclosed the `default`-is-not-safe section into `AUXILIARY.md`, which is where its branch
belongs anyway — it only fires when somebody is about to route content there.

2026-12-18, after the restart — loaded and visible. Two things the restart taught:

**`scripts/check.py` did not know about the plugin**, so `make check` said "all checks passed"
over a plugin it never looked at. `REQUIRED_PLUGINS` now carries `private/corpus` and its two
tools; the check prints them, which is where the evidence above comes from.

**The coding-toolset assertion covered `trismegistos/` only.** Since the sixth amendment to
decision 0006 moved the private plugins into this profile, they are under the same
`coding_context: focus` that collapses the tool list — the same trap one directory over. It
now covers `private/` as well, and all five tools (mail, agenda, diurnus, corpus) are in.

One red herring worth recording: the log line `capability_check plugin=private/corpus
capability=tools.override decision=deny` is **not** a failure. Hermes records every
non-bundled plugin's override policy as a lease at load time (`plugins_loader.py:
_track_tool_override_policy`), and the same line appears 39 times for mail, agenda and
diurnus, which work.
