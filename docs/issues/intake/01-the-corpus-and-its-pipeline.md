# 01: The corpus and the pipeline that fills it

Status: done
Type: enhancement
Blocked by: none

## Where it stands now

Nothing of this exists. The recorder is a **Vandilion Mini**: it appears as a 30 GB vfat
volume, label `RECORDER`, UUID `001F-CF21`, auto-mounted by udisks at
`/run/media/placek/RECORDER`. Measured on this host, 2026-12-18:

- Recordings land in `RECORD/` as `R<YYYYMMDD>-<HHMMSS>.WAV` (`V…` when voice activation is
  on), one file per press of record. The filename is the **only** timestamp the device
  carries.
- The audio is **4-bit IMA ADPCM, 24 kHz, stereo, ~193 kbps** — 88 MB per recorded hour.
  `whisper-cli` cannot read it.
- `RECSET.txt` at the volume root is the device's settings file: `Time:` (YYYYMMDDHHMMSS),
  `Gain:` 0–7, `Vor:` 0 = voice activation off, `Bit:` 0–4 (3 = 192 kbps), `PART:` file
  division in minutes with 0 meaning 8 hours.
- The device leaves **0-byte files** behind (two sit in its trash from 2022).
- `whisper-cli` is whisper-cpp 1.8.4 from the nix profile; models are in `~/.whisper-cpp/`
  (`ggml-large-v3-turbo-q8_0.bin`, `ggml-large-v3-turbo.bin`). 304.6 s of audio took 28 s on
  16 CPU threads — about 11× real time.
- **The GPU path aborts.** The Vulkan backend selects the RTX 5080, where llama.cpp holds its
  single slot, and `whisper_init_from_file_with_params` dies there. `-ng` is required.

## What to build

A pipeline that runs when the recorder is plugged in, and the store it writes into.

- **The store** is `~/.corpus/YYYY/MM/DD/`, one record per session: `HHMM.md` carrying a
  header (title — empty until something names it, `source:`, device, duration, the source
  file names and their boundaries) and the transcript below it, with the converted audio
  beside it as `HHMM.wav`. No git, no remote: see decision 0007.
- **The trigger** must be idempotent — a volume plugged in twice transcribes nothing twice.
  It was specified here as a `.path` unit on the volume, and that shape does not work:
  [a-path-unit-cannot-watch-a-card.md](../../findings/a-path-unit-cannot-watch-a-card.md).
  A two-minute timer replaced it.
- **Per recording**: skip 0-byte and very short files, `ffmpeg -ac 1 -ar 16000` to 16-bit
  PCM, `whisper-cli -ng -l pl` with the turbo-q8 model, write the record.
- **Stitching**: files whose start is within 5 minutes of the previous file's end are one
  session and produce one record, with each source file's boundary kept in the header so the
  audio can still be found.
- **The device clock**: rewrite `Time:` in `RECSET.txt` with the host's time on every run,
  and set `PART:60` and `Vor:0` once. The filename timestamp is what due dates are computed
  against (ticket 05), so a drifting clock is a correctness bug, not cosmetics.
- **Nothing is deleted from the card.** Audio in the corpus older than 30 days is swept; the
  transcripts stay.
- **When it finishes**, it announces that records arrived — `announce_done` in
  `plugins/trismegistos/announce/` — and starts no agent session.
- Where it lives: the script under `scripts/`, the unit template in `systemd/` beside the
  existing `.in` files, both wired from the `Makefile` like the rest of the stack.

## Acceptance criteria

- [x] A run produces one record per session under `~/.corpus/<date>/`, with its audio beside
      it (real run, 2026-12-18: two ADPCM clips in the device's own format and naming →
      `2026/12/18/1430.md` + `1430.wav`).
- [x] … triggered by plugging the card in, with no command typed — by
      `trismegistos-corpus.timer` (every two minutes) rather than by the `.path` unit the
      ticket assumed: see
      [a-path-unit-cannot-watch-a-card.md](../../findings/a-path-unit-cannot-watch-a-card.md).
      Proven on a real 8½-minute meeting, 2026-12-18.
- [x] A second plug-in of the same card transcribes nothing again and writes no duplicate
      (real second run wrote nothing; test).
- [x] A 0-byte or sub-5-second file is skipped and named in the run's log.
- [x] Two recordings 3 minutes apart become one record; two 40 minutes apart become two.
- [x] The record's header names every source file and its time span.
- [x] `RECSET.txt` carries the host's time after a run, with `PART:60` and `Vor:0` — verified
      on the device itself, with its byte-order mark and every other line byte-identical.
- [x] No file on the card is modified except `RECSET.txt`, and none is deleted.
- [x] Audio older than 30 days is gone after the sweep; its transcript is not.
- [x] The run touches no GPU (`-ng`), and a run during a live llama.cpp session completes —
      which is also the proof: with the GPU backend, `whisper_init_from_file_with_params`
      aborts against llama.cpp's slot, so a successful run is a run that stayed off it.
- [x] A finished run announces itself and starts no session — live, 2026-12-18 10:34:32:
      `[buddy] announced (corpus): Przepisałem 2 nagrania do korpusu.` The robot spoke it
      through Piper (200 ms of TTS) and nothing else ran: no session, no model turn, no
      llama.cpp — the agent log around it carries only housekeeping.

## Out of scope

Reading the corpus from an agent (ticket 02), and anything that writes to the journal.

## Notes

The recording habit is per meeting or phone call — roughly 2 hours a day in pieces, not a
continuous 8-hour track. That is ~180 MB and ~12 minutes of CPU per day; the card holds some
340 hours. Sizing anything for an all-day stream is sizing for the wrong shape.

## Comments

2026-12-18 — Built: `scripts/corpus.py`, `systemd/trismegistos-corpus.{service,path}.in`,
`make corpus` / `make corpus-run`, and `tests/test_corpus.py` (30 tests over the decisions:
the filename clock, what counts as one session, where a record lands, the header, `RECSET.txt`,
the sweep, and the ingest loop with ffmpeg/ffprobe/whisper faked).

Measured on the real device, not assumed: one ADPCM clip pair in the device's own format went
through `ffmpeg → whisper-cli -ng` in 3 s wall for 22 s of audio, and the card's own
`RECSET.txt` came back with the host's time, `PART:60`, its byte-order mark and every comment
in the column the firmware had put it in.

2026-12-18, later — the card came back with a real 8½-minute meeting on it, and two things
changed.

**The trigger is a timer.** The `.path` unit slept through the plug-in and then looped itself
into `start-limit-hit`; both failures and what replaced them are in
[a-path-unit-cannot-watch-a-card.md](../../findings/a-path-unit-cannot-watch-a-card.md).

**The record carries timestamps.** Without diarization — whisper.cpp has none outside
`small.en` — the clock is what tells one side of a conversation from the other, so whisper is
asked for `-oj` and the body is rendered as `[HH:MM:SS] text` in time of day. Measured on the
real meeting: 125 segments over 8½ minutes, median 2.0 s and 24 characters each, which
follows the pauses closely enough that a speaker change is visible. Offsets are walked back
through each clip, so a session stitched across a pause keeps the real time on both sides of
it rather than drifting by the length of the pause.

Verified end to end on that meeting: 508.4 s of ADPCM → 63 s wall (16 min 43 s CPU, 1.2 GB
peak, 11× real time as measured before) → `~/.corpus/2026/12/18/0902.md`, 125 stamped lines
running `[09:02:48]` to `[09:11:14]` against a header saying `started: 09:02:48` and
`ended: 09:11:16`.

One thing left that only the operator can do: let a run reach the robot without
`--no-announce`.

2026-12-18, third pass — the first real meeting was poor audio and a transcript with words
nobody said. Both had a cause and both were measured.

**The card was clipping.** `sox stats` on the recording: peaks pinned at ±1.0, **537 samples
at full scale**, flat factor 6.3, RMS −26 dB with troughs at −47. `Gain:6` was distorting the
loud half of the room, and distortion is what an ASR model mishears. The pipeline now writes
`Gain:5` (the device's own advice) and `Bit:4` — 384 kbps against 192, which is half the
quantisation noise of 4-bit ADPCM at 24 kHz for twice the card, and the card holds about 170
hours at that rate. Whether the firmware honours a rewritten `RECSET.txt` is still unproven:
the next recording's size and any split at 60 minutes are what will say.

**Whisper was filling the silence.** Given silence, it writes what silence looks like in its
training data — „Wszystkie prawa zastrzeżone." twice, and **37 of 125 segments verbatim
repeats** of the one before. Silero VAD decides what is speech before whisper sees anything,
and `-sns` suppresses non-speech tokens. Measured on the same recording:

| run | segments | median span | characters | „zastrzeżone" | repeats |
|---|---|---|---|---|---|
| no VAD | 125 | 2.0 s | 5127 | 2 | 37 |
| VAD 0.50 | 65 | 4.7 s | 4112 | 0 | 1 |
| **VAD 0.25** | **72** | **3.7 s** | **4166** | **0** | **1** |

The 20 % fewer characters are the repeats and the boilerplate, not lost speech: strip the 37
duplicate segments from the baseline and it lands within 2 % of the VAD runs. 0.25 over the
0.50 default because this recording spends time near the floor, and it also keeps the stamps
finer, which is the whole point of having them.

Behind VAD there is still a filter, because a threshold is not a guarantee: known subtitle
boilerplate and a segment repeating its predecessor are dropped, and **the count lands in the
record's header as `dropped: N`** — a transcript quietly shorter than the conversation is the
one failure here nobody would see. „Dziękuję za uwagę" is the same kind of residue and is
deliberately not on the list: it is also how a presentation ends. One edge worth knowing: two
stitched clips where somebody repeats themselves across the seam lose the repeat, and the
header counts it.

`make vad-model` fetches Silero (885 KB); without it the run says so and transcribes anyway.

2026-12-18, fourth pass — done. The timer picked up a second card on its own and transcribed
two sessions in one run: 2,190 s of audio in 4 min 13 s wall (1 h 3 min CPU, 1.6 GB peak).

| record | span | stamped lines | „zastrzeżone" | repeats | dropped |
|---|---|---|---|---|---|
| `0902.md` (redone with VAD) | 09:02:55 → 09:10:21 | 71 | 0 | 0 | 1 |
| `1001.md` | 10:01:09 → 10:29:07 | 377 | 0 | 0 | 3 |

**What looked like an agent waking up was Piper.** The announcement reaches Hermes as
`POST /announce` on the buddy platform, which spoke the line through local TTS in 200 ms.
Nothing started a session, which is what decision 0007 requires and what the log shows.

Still unmeasured, and the next recording answers it: `Gain:5` and `Bit:4` were written to the
card by the 10:30 run, which is AFTER the 10:01 recording was made — so both records here are
still the clipping ones. `sox stats` on the next recording is the check: peaks off full scale
and a peak count near zero means `Gain:5` was enough; another 500 clipped samples means 4.
