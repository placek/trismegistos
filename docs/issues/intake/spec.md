# Intake: material in, journal items out

Status: ready-for-agent (tickets 01–07; see [../../decisions/0007-the-corpus-the-inbox-and-the-write-surface.md](../../decisions/0007-the-corpus-the-inbox-and-the-write-surface.md))

## Problem Statement

The operator's day runs on the diurnus journal, and the only way into it is a dictated
sentence: `diurnus_note` appends a bare open task or note to the head group of
`BACKLOG.xit` — no date, no repeat rule, no description, no steps, and no way to touch an
item that is already there.

The inputs are about to multiply. A voice recorder goes on for meetings and phone calls
(about two hours a day, in pieces), mail he points at, conversations pasted into the chat,
documents. Three things are missing before any of that can reach the journal:

1. **Nowhere to keep the material.** A journal item extracted from an hour-long conversation
   is worth nothing without a way back to the conversation, and there is no store to point
   at. The journal's own repository is the wrong place: it is pushed to GitHub and read on a
   phone, and the material is other people's speech.
2. **No way to write what the material says.** "W czwartek" in a recording is a due date. The
   write surface cannot carry one, and an item that drops the date it was given is wrong, not
   merely incomplete.
3. **No gate that survives volume.** `journal` shows every entry before writing it, because a
   write to somebody else's journal cannot be reviewed. For a dictated sentence that is
   right; for an hour of transcript it is the step that gets skipped, and then abandoned.

## Solution

Decision [0007](../../decisions/0007-the-corpus-the-inbox-and-the-write-surface.md) settles
the shape; this spec is what gets built.

### 1. The corpus and its pipeline (tickets 01, 02)

`~/.corpus/YYYY/MM/DD/HHMM.md`, the transcript as text, the audio beside it, the record's
identifier being the recording's start time. Written only by a pipeline that triggers when
the recorder mounts: copy, `ffmpeg -ac 1 -ar 16000`, `whisper-cli -ng -l pl`, write the
record, announce that it exists. Read only through `private/corpus` (`corpus_search`,
`corpus_show`), read-only by construction like `private/mail` and `private/agenda`.

### 2. The write surface (ticket 03)

`private/diurnus` learns to write `due` (date, optionally an hour), `repeat` (an RRULE),
a description and steps on a **new** backlog item, keeping the compose-then-append-then-
commit order and the roll-back that protects the file. Editing an existing item is ticket 07
and deliberately later.

### 3. The rules get a home (ticket 04)

A new rule skill `diurnus` owns the journal's model: categories, what an item is, what the
app refuses, what the surface can write. `private-data` gains the corpus rules. `authoring`
gains the language rule — a skill is written in English, the content it produces is in the
operator's language.

### 4. Intake (ticket 05)

One procedure, source-agnostic: a corpus record in, a list of candidate items out, appended
to the `Skrzynka` group of `BACKLOG.xit` without per-item confirmation. A due date is written
exactly when the material states one out loud, computed against the recording's start time;
never invented. The review is the operator's, in the app, prompted by a repeating journal
item rather than by the robot.

### 5. Planning (ticket 06)

`schedule` reads `calendar_agenda`, `diurnus_today` and the backlog, then proposes days for
items that have none and writes the accepted ones onto those existing items. It never
creates items, never touches the current day, and never schedules quarter-hours: the grid
and its collision refusal belong to the app.

## Verification

Each ticket carries its own acceptance criteria. The feature is done when one recording
walks the whole path unattended up to the gate:

1. A meeting is recorded, the recorder is plugged in, and a transcript appears in
   `~/.corpus/<today>/` without anything being typed.
2. `corpus_search` finds it by a phrase from the conversation; `corpus_show` returns it.
3. `intake` turns it into candidates; the ones carrying a spoken date carry it in
   `BACKLOG.xit`, with `src: corpus:<id>` in the description.
4. The items appear in the app's `Skrzynka` section on the phone.
5. `make test` and `make check` pass on the host.

## Out of Scope

- **Any mail mechanism.** No tag, no sweep, no scheduled pass; `intake` opens a thread only
  when the operator points at one.
- **Speaker labels.** whisper.cpp has no diarization for Polish, so "who promised what" is
  not available and must not be guessed at in an item.
- **Deleting anything from the recorder's card.**
- **Any path to `heavy` or `claudius`**: no card, no reference, no excerpt.
