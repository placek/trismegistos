---
title: The corpus, the inbox, and the write surface
type: decision
status: accepted
updated: 2026-12-18
tags: [diurnus, corpus, private-data, skills, transcription]
---

# 0007 The corpus, the inbox, and the write surface

Material the operator records, is sent or pastes gets a store of its own — a corpus of
transcripts outside git, written by a pipeline and read through one more read-only plugin.
Items extracted from that material reach the journal without being confirmed one by one:
they land in an inbox group of `BACKLOG.xit` and the review happens in the app. And the
journal's write surface stops being a bare line: it carries a due date, a repeat rule, a
description and steps, because an item whose date was spoken out loud cannot be written
without one.

## Context

The operator's day runs on the diurnus journal, and until now everything in it was typed by
hand or dictated in one sentence. The inputs are about to multiply: a voice recorder for
meetings and phone calls, mail he points at, conversations pasted into the chat, documents.
Each of those produces far more candidate items than a dictated sentence, and each one
carries other people's words.

Two mechanisms were in the way.

**The write surface.** `diurnus_note` appends an open task or a note to the head group of
`BACKLOG.xit` and nothing else. `journal.compose()` records why: *"No date, no hour, no
steps — this plugin writes what somebody dictated, and anything with a time belongs in the
app where the grid can refuse a collision."* The reasoning protects the day's grid, which no
backlog write ever touches: an item with a date waits in the backlog and arrives at dawn,
and if its hour is taken it waits a day longer. The app refuses collisions on the grid, not
in the backlog, so writing a date was never the risk the sentence guarded against.

**The confirmation gate.** The `journal` skill stands on one property: a write to somebody
else's journal cannot be reviewed, so it is shown before it is sent. That holds for a
dictated sentence. For an hour of transcript it is the thing that makes the system unused by
the second week — the review is real work and it will not happen in a chat window.

## Decision

### 1. A corpus, on the `~/.mail` model rather than the `diurnus-data` model

Everything `intake` consumes lands first in `~/.corpus`: plain dated directories, one record
per session, the transcript as text beside the audio it came from.

- **No git and no remote.** `diurnus-data` is a git checkout pushed to GitHub because the
  phone needs it; third-party speech has nothing to do there. Audio is 88 MB per recorded
  hour, which is not a thing to version. Nothing edits a record after it is written, so
  there is no history to keep.
- **The identifier is the recording's start time**: `~/.corpus/2026/12/18/1430.md` beside
  `1430.wav`, referenced from the journal as `src: corpus:20261218-1430`. A title lives in
  the record's header, never in the path — at transcription time nobody knows yet what the
  conversation was about, and a later rename would break every reference already written.
  Material with no recording time (a paste, a document) takes the ingest time and names its
  `source:` in the header.
- **Audio lives 30 days and is then swept; text stays.** Nothing is ever deleted from the
  recorder itself.
- **One writer, and it is not the agent.** The pipeline writes; `private/corpus` exposes
  `corpus_search` and `corpus_show` and is read-only by construction, as `private/mail` and
  `private/agenda` already are.

### 2. An inbox group, and the amendment it makes to `journal`

Items extracted from material are appended to a dedicated group of `BACKLOG.xit`
(`Skrzynka`), which the app shows as its own section. The review is a gesture the operator
already has in the app he lives in, so the confirmation moves there instead of being
abolished.

`journal`'s rule therefore splits by origin, and the skill says so in as many words:

| Origin | Gate |
|---|---|
| Dictated by the operator | Shown before the write, as before |
| Extracted from material | Appended to `Skrzynka` unconfirmed; his review in the app is the gate |

### 3. The write surface grows, in two stages

Stage one, on **new** items: `due` (date, optionally with an hour), `repeat` (an RRULE the
app already parses), a description, and steps. The format carries all four already — this is
plugin work, not app work. Stage two, deliberately later: a path that edits, moves, merges
or deletes an existing item, guarded by the same parse-and-roll-back the writer has now.

### 4. A spoken date is mandatory; an invented one is forbidden

`intake` writes a due date exactly when the material states one *expressis verbis*, and
computes it **against the recording's start time** — a Tuesday recording processed on Friday
speaks of a different Thursday. An item whose date was not spoken goes in bare. Proposing a
date is legitimate in exactly one place: the `plan` pass the operator runs himself and whose
output he accepts.

### 5. Where the rules live

Two homes, not three. The new rule skill `diurnus` owns the journal's model: the category
table, what an item is, what the app refuses, what the write surface can and cannot do. The
corpus rules — a transcript never leaves the corpus, the journal carries his own wording plus
an identifier, a file is named for what it is — are appended to `private-data`, which
already owns the reference-not-content rule for mail and the calendar.

## What this does not change

- **Nothing here reaches `heavy` or `claudius`**: no card carrying a transcript, no corpus
  reference, no "just the one relevant line". This material is worked on in a local profile
  or not at all.
- **Mail is never scanned.** `intake` opens a thread when the operator points at one, with
  the `mail_show` that already exists. No tag, no sweep, no scheduled pass.
- **The day's grid stays the app's.** `plan` proposes days, never quarter-hours, and writes
  dates onto existing backlog items only.

## The measurements this rests on

Taken on this host, 2026-12-18:

- `whisper-cli` (whisper-cpp 1.8.4, `large-v3-turbo-q8_0`, 16 threads, CPU): **304.6 s of
  audio transcribed in 28 s**, ≈ 11× real time.
- **The GPU path aborts**: the Vulkan backend picks the RTX 5080, where llama.cpp holds its
  single slot. `-ng` is mandatory, not a preference.
- The recorder (Vandilion Mini, vfat, UUID `001F-CF21`, label `RECORDER`) writes **4-bit IMA
  ADPCM, 24 kHz stereo, ~193 kbps**, which whisper cannot read: `ffmpeg -ac 1 -ar 16000`
  first. One recorded hour is 88 MB; the 30 GB card holds some 340 hours.
- Recording is per press, one file per recording (`R<YYYYMMDD>-<HHMMSS>.WAV`; `V…` in
  voice-activated mode), about 2 hours a day in pieces — so ≈ 180 MB and ≈ 12 minutes of CPU
  per day.

## Alternatives rejected

- **The corpus as a git repository**, by analogy with `diurnus-data`. Audio in git, history
  nothing produces, and a remote that must never exist — the analogy holds for the journal
  because a phone reads it, and for nothing here.
- **A `corpus` rule skill of its own.** Two skills would then both carry "a reference, never
  the content", and within a quarter they would carry it differently. A rule is cited, not
  copied.
- **Scanning mail by tag** (`tag:todo` set in the operator's client). Cheap and read-only,
  and still refused: the decision that something is a task stays a conversation, not a sweep.
- **Voice activation (`Vor` 1–10) and a 30-minute file division (`PART:30`).** Both were
  recommended against all-day continuous recording and lost their point once recording turned
  out to be per meeting: `Vor` clips the start of utterances to save storage that is not
  scarce, and `PART:30` would cut a 45-minute meeting in half. `PART:60` instead, which never
  splits a normal meeting and caps the damage of a forgotten stop.
- **A webhook that starts an agent session per arriving transcript.** Transcription runs
  unattended; a session holding his conversations does not start without him.

## Amendment, same day: the planning pass is called `schedule`

Everything above calls it `plan`, and that name cannot be typed: Hermes owns `/plan` as a
built-in command, and a skill whose name a built-in has taken is listed as
`/plan unavailable — name taken by built-in`. It is the trap that already turned `handoff`
into `handover` and that `review` and `status` are still sitting in. The skill is
`skills/schedule/`; nothing else about the decision changes, and the body above is left as it
was written.
