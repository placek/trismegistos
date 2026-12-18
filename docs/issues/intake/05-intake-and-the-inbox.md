# 05: Intake — material in, candidates in the inbox

Status: ready-for-agent
Type: enhancement
Blocked by: 02, 03, 04

## Where it stands now

After tickets 01–04 the material is on disk and readable (`corpus_search`, `corpus_show`),
the journal can be written with a date, and `diurnus` holds the model. What is missing is
the procedure between them, and the amendment that lets it write without asking twice.

`journal` today stands on one sentence: a write to somebody else's journal cannot be
reviewed, so it is shown before it is sent. That stays true for a dictated sentence and
cannot survive an hour of transcript.

## What to build

**`skills/intake/SKILL.md`**, tagged `procedure`, source-agnostic: a corpus record (a
transcript, a pasted conversation, a document) in, candidate items out, appended to the
`Skrzynka` group of `BACKLOG.xit`.

- **A due date is written exactly when the material states one out loud** — "w czwartek",
  "do piątego", "co miesiąc" — and is computed **against the recording's start time**, not
  the processing time: a Tuesday recording processed on Friday speaks of a different
  Thursday. The record's header carries that start time (ticket 01).
- **A date that was not spoken is not invented.** The item goes in bare. Proposing dates is
  `plan`'s job (ticket 06) and nowhere else.
- **Provenance**: every extracted item carries `src: corpus:<id>` as its description line.
  Never a quote, never a fragment of the transcript, never a third party's words — the rules
  are `private-data`'s after ticket 02.
- **The inbox**: items land in the `Skrzynka` group without per-item confirmation. The
  operator's review in the app is the gate, prompted by a repeating journal item ("Przejrzeć
  Skrzynkę"), not by the robot.
- **The 12-item cap is per call** (`NOTE_MAX_ITEMS`). A record yielding more than that is
  split across calls; a record yielding far more is a sign to say so rather than to enumerate
  — note the overflow in the answer instead of flooding the inbox.
- **No speaker labels exist.** whisper.cpp has no diarization for Polish, so who promised
  what is not in the material. An item that depends on knowing is left for the operator with
  the ambiguity stated, not resolved by guessing.
- **Mail** enters this procedure only when the operator points at a thread, through the
  existing `mail_show`. No tag, no sweep, no scheduled pass.
- **Amend `journal`** to carry the split explicitly: dictated → shown before the write;
  extracted → appended to `Skrzynka` unconfirmed, reviewed in the app. While the file is
  open, translate it to English per the rule from ticket 04 (its output stays Polish).
- Index it in `skills/README.md` (procedures table and the ownership table) and the root
  `README.md`.

## Acceptance criteria

- [ ] A corpus record becomes candidate items in the `Skrzynka` group, visible in the app on
      the phone.
- [ ] An item whose date was spoken carries that date; recomputing from a record transcribed
      days later still yields the date the speaker meant.
- [ ] An item whose date was not spoken carries none, and no proposed date appears anywhere.
- [ ] Every extracted item carries `src: corpus:<id>`, and no item carries a quote, an
      address or a third party's wording.
- [ ] More than 12 candidates are split across calls, and an unreasonable yield is reported
      rather than written.
- [ ] `journal` states both gates, is in English, and still refuses everything the write
      surface cannot do.
- [ ] `make test` passes; both indexes carry `intake`.

## Out of scope

Proposing dates (ticket 06). Editing or pruning what is already in the backlog (ticket 07).
Anything that sends material or a reference to `heavy` or `claudius`.
