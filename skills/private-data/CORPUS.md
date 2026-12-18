# The corpus

`~/.corpus` holds the material itself: transcripts of the recorder, pasted conversations,
documents. One record per session, named for the recording's start time — `20261218-1430` —
which is the identifier a journal item carries. `corpus_search` and `corpus_show` read it;
`scripts/corpus.py` is the only writer. **This is not the private extract root**: an extract
dies with its session, a record is kept.

The one rule, applied: **a result leaves the corpus; the recording does not.**

- **What reaches the journal is his own wording plus the identifier**, as `src: corpus:<id>`
  on the item's description line. That identifier is the whole provenance — whoever reads the
  item can open the record, and nothing of the conversation travelled with it.
- **A quote stays here.** Not in a journal item, not in a report, not in a card, not as "just
  the sentence where he said it". Report what was agreed; the record holds the saying.
- **A recording is other people speaking.** `security`'s personal-data table covers a
  transcript whole, and the correspondence-graph rule covers who appears in which record: a
  list of records is a diary of whom he met and when.
- **Audio lives thirty days, the text stays.** A record still answers for the item citing it
  long after its audio is swept.
- **The corpus does not reach `heavy` or `claudius`** — not a record, and not a bare
  identifier either. Work on this material happens in a local profile or it does not happen.
- **Whisper hears words, not speakers.** A Polish transcript carries no speaker labels, so
  who promised what is not in the material. Leave the ambiguity in the item and let him
  settle it.

## Extracting journal items

`intake` is the procedure; these are the limits it works inside. Two of them decide most
items: a date is written only when the material stated one out loud, and it is computed
against the recording's own start time — a Tuesday recording processed on Friday speaks of a
different Thursday. The journal's own model is `diurnus`'s.
