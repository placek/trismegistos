# 05: Intake — material in, candidates in the inbox

Status: in-progress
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
  `schedule`'s job (ticket 06) and nowhere else.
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

- [x] The writer accepts the inbox: `skrzynka` is in the journal's category table
      (commit `7c7e33f`, `project = true`), the plugin resolves it by tag and by name, and
      `journal.projects()` reads `Skrzynka` as a group. A composed batch round-trips through
      the reader with its term, its category and its `src:` line.
- [ ] … and the items appear in the app's `Skrzynka` section on the phone. **Needs a Hermes
      restart and one real run** — the write itself is a commit and a push to his repository,
      so it is his to start.
- [ ] An item whose date was spoken carries that date; recomputing from a record transcribed
      days later still yields the date the speaker meant. **Needs a live run.**
- [ ] An item whose date was not spoken carries none, and no proposed date appears anywhere.
      **Needs a live run.**
- [ ] Every extracted item carries `src: corpus:<id>`, and no item carries a quote, an
      address or a third party's wording. **Needs a live run.**
- [x] More than 12 candidates are split across calls, and an unreasonable yield is reported
      rather than written — the cap is the writer's (`NOTE_MAX_ITEMS`) and the skill carries
      the rule.
- [x] `journal` states both gates, is in English, and still refuses everything the write
      surface cannot do.
- [x] `make test` passes (511 passed, 1 skipped); both indexes carry `intake`, and the
      ownership table splits the dictated entry from the extracted one.

## Out of scope

Proposing dates (ticket 06). Editing or pruning what is already in the backlog (ticket 07).
Anything that sends material or a reference to `heavy` or `claudius`.

## Comments

2026-12-18 — `skills/intake/SKILL.md` (procedure, 4.4 KB) and `journal` rewritten in English
with the two gates stated as a table: dictated means read the list back and wait for „tak",
extracted means the `Skrzynka` inbox and his review in the app. `journal` now cites `diurnus`
for the shape of an item instead of restating it.

**One prerequisite is the operator's, not the agent's.** `Skrzynka` has to exist as a category
in the journal's own settings or `diurnus_note` refuses it — `journal.compose()` checks the
name against `.diurnus.toml` and a category outside the table is a `WriteRefused`. The
mechanism is already proven by `KPITech`, which is a `project = true` category and appears in
`BACKLOG.xit` as a titled group: the writer appends to the untitled head group with the tag
on the line, and the app files it into the project's own section on its next save. So the
inbox needs no new write path, only this row:

```toml
[[categories]]
tag = "skrzynka"
name = "Skrzynka"
icon = "inbox"
color = "yellow"
project = true
```

Added in the app's settings, or committed into `diurnus-data/.diurnus.toml` — his data either
way, which is why it is not done here.

The rest of the ticket is a skill, and a skill is verified by a session running it: the three
criteria about what an item carries need a Hermes restart and one real record. `1001.md` (28
minutes, 377 stamped lines) is the record to try it on.

2026-12-18, later — `skrzynka` added by the operator (`Dodanie skrzynki`, `project = true`,
icon `inbox`). Verified without writing anything: the category resolves, `Skrzynka` is a
project group, and what `intake` would compose reads back with every field intact —

```
[ ] Oddzwonić do przychodni w sprawie skierowania -> 2027-01-05 #skrzynka
    src: corpus:20261218-1001
```

One mechanism worth knowing for `schedule` and ticket 07: when the app files an item into a
project group it **strips the tag** (`files.ts: lineOf`, `inProject`) — membership becomes
positional. So an item written with `#skrzynka` loses that tag on the app's next save and is
in the group instead. Anything later that looks for inbox items by tag would find none; it has
to read the group.

What is left is a live run, and it is deliberately not mine: this material is worked on in a
local profile or not at all (`private-data`), and the write commits and pushes to his phone.

2026-12-18, after the restart — `intake`, `journal` and `diurnus` are in `skills list`, and
`corpus_search` / `corpus_show` are loaded and in the coding toolset. Everything this ticket
needs is now in a session; what is left is the run itself, in a local profile, on
`corpus:20261218-1001`.
