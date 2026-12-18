# 02: The corpus plugin, and the rules for what leaves it

Status: ready-for-agent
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

- [ ] `corpus_search` finds a record by a phrase from its transcript and returns its
      identifier and header without the full text.
- [ ] `corpus_show` returns one record by identifier, and refuses an identifier outside the
      store root (no `..`, no symlink out).
- [ ] No code path in the plugin writes, renames or deletes anything under the store.
- [ ] A missing or empty store answers with an explanation rather than an exception.
- [ ] `make test` passes, including the stack-consistency rules in `tests/test_stack.py`.
- [ ] `private-data` carries the four corpus rules, and no other skill restates them.

## Out of scope

Extraction into journal items (ticket 05). Any write path into the corpus.
