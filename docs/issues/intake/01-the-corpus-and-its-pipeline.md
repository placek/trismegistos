# 01: The corpus and the pipeline that fills it

Status: ready-for-agent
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
- **The trigger** is the volume, not a timer: a systemd user unit keyed on UUID `001F-CF21`.
  It must be idempotent — a volume plugged in twice transcribes nothing twice.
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

- [ ] Plugging the recorder in produces one record per recording under `~/.corpus/<date>/`,
      with no terminal command typed.
- [ ] A second plug-in of the same card transcribes nothing again and writes no duplicate.
- [ ] A 0-byte or sub-5-second file is skipped and named in the run's log.
- [ ] Two recordings 3 minutes apart become one record; two 40 minutes apart become two.
- [ ] The record's header names every source file and its time span.
- [ ] `RECSET.txt` carries the host's time after a run, with `PART:60` and `Vor:0`.
- [ ] No file on the card is modified except `RECSET.txt`, and none is deleted.
- [ ] Audio older than 30 days is gone after the sweep; its transcript is not.
- [ ] The run touches no GPU (`-ng`), and a run during a live llama.cpp session completes.
- [ ] A finished run announces itself and starts no session.

## Out of scope

Reading the corpus from an agent (ticket 02), and anything that writes to the journal.

## Notes

The recording habit is per meeting or phone call — roughly 2 hours a day in pieces, not a
continuous 8-hour track. That is ~180 MB and ~12 minutes of CPU per day; the card holds some
340 hours. Sizing anything for an all-day stream is sizing for the wrong shape.
