#!/usr/bin/env python3
"""The recorder's card into the corpus: copy, convert, transcribe, write.

Runs when the Vandilion Mini is plugged in (`trismegistos-corpus.path`), and does the one
thing an agent must not be asked to do by hand: turn two hours of WAV into text while nobody
is watching. It starts no Hermes session -- decision 0007 -- it only announces that records
arrived.

Four facts about the device decide the shape of this script, all of them measured:

- It writes **4-bit IMA ADPCM, 24 kHz stereo**, which whisper.cpp cannot read. Everything
  goes through ffmpeg to 16 kHz mono PCM first.
- A file per press of record, named `R<YYYYMMDD>-<HHMMSS>.WAV` (`V…` in voice-activated
  mode). **That name is the only clock the recording carries**, which is why `RECSET.txt`
  gets the host's time on every run: a drifting clock turns every "w czwartek" extracted
  later into the wrong Thursday.
- It leaves **0-byte files** behind, and a stray press leaves two-second ones.
- Transcription must stay **off the GPU** (`-ng`): the Vulkan backend would pick the card
  where llama.cpp holds its single slot, and whisper aborts there.

Nothing is ever deleted from the card. The only file this writes on the device is
`RECSET.txt`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

#: A recording on the card. `R` is a pressed recording, `V` one the device's own voice
#: activation started; both are the operator's material and both are taken.
RECORDING = re.compile(r"^([RV])(\d{8})-(\d{6})\.(WAV|MP3)$", re.IGNORECASE)

#: Two presses of the same conversation, a battery change, or `PART` cutting an hour: files
#: this close belong to one session and become one record.
GAP = timedelta(minutes=5)

#: Shorter than this is a pocket press, not a recording.
MIN_SECONDS = 5.0

#: Audio is swept at this age; the transcript stays for good.
AUDIO_DAYS = 30

DEVICE_UUID = os.environ.get("TRISMEGISTOS_RECORDER_UUID", "001F-CF21")
CORPUS = Path(os.environ.get("TRISMEGISTOS_CORPUS", Path.home() / ".corpus"))
MODEL = Path(os.environ.get("WHISPER_MODEL",
                            Path.home() / ".whisper-cpp" / "ggml-large-v3-turbo-q8_0.bin"))
#: Silero, which decides what is speech before whisper is handed anything. Without it whisper
#: is given the silence too, and fills it with what silence looks like in its training data:
#: subtitle boilerplate. Measured on an 8½-minute meeting, 2026-12-18 -- "Wszystkie prawa
#: zastrzeżone." twice, and 37 of 125 segments verbatim repeats of the one before.
VAD_MODEL = Path(os.environ.get("WHISPER_VAD_MODEL",
                                Path.home() / ".whisper-cpp" / "ggml-silero-v5.1.2.bin"))
#: Lower than the 0.50 default, measured against the same recording: 0.50 and 0.25 both clear
#: the hallucinations, and 0.25 keeps the quiet passages a clipped, very dynamic recording
#: leaves near the floor.
VAD_THRESHOLD = os.environ.get("TRISMEGISTOS_VAD_THRESHOLD", "0.25")

#: Boilerplate whisper writes over silence, not words anybody said. Deliberately short and
#: implausible-in-a-meeting: „Dziękuję za uwagę" is the same kind of residue and is NOT here,
#: because somebody ending a presentation says exactly that.
BOILERPLATE = (
    "wszystkie prawa zastrzeżone",
    "napisy stworzone przez",
    "napisy: ",
    "amara.org",
    "subtitles by",
    "subtitled by",
    "transkrypcja: ",
)

ANNOUNCE_URL = os.environ.get("TRISMEGISTOS_ANNOUNCE_URL", "http://127.0.0.1:8701/announce")
LANGUAGE = os.environ.get("TRISMEGISTOS_CORPUS_LANGUAGE", "pl")
THREADS = int(os.environ.get("TRISMEGISTOS_CORPUS_THREADS", "16"))


@dataclass(frozen=True)
class Clip:
    """One file on the card, with the time its name says it started."""

    path: Path
    started_at: datetime
    seconds: float
    voice_activated: bool

    @property
    def ended_at(self) -> datetime:
        return self.started_at + timedelta(seconds=self.seconds)


def clip_time(name: str) -> Optional[datetime]:
    """The start time out of the file's name, or None when the name is not the device's."""
    match = RECORDING.match(name)
    if not match:
        return None
    try:
        return datetime.strptime(f"{match.group(2)}{match.group(3)}", "%Y%m%d%H%M%S")
    except ValueError:
        return None


def sessions(clips: Sequence[Clip], gap: timedelta = GAP) -> List[List[Clip]]:
    """Clips grouped into sessions: a clip joins the previous one when it starts within *gap*
    of its end. Pure, and the one piece of judgement in this script worth a test."""
    out: List[List[Clip]] = []
    for clip in sorted(clips, key=lambda c: c.started_at):
        if out and clip.started_at - out[-1][-1].ended_at <= gap:
            out[-1].append(clip)
        else:
            out.append([clip])
    return out


def record_paths(session: Sequence[Clip], root: Path = CORPUS) -> Dict[str, Path]:
    """Where a session's record and audio live. The identifier is the session's start time,
    because that is the one thing about a recording that never changes: a title would be
    invented later and a rename would break every `src: corpus:…` already in the journal."""
    start = session[0].started_at
    directory = root / f"{start:%Y}" / f"{start:%m}" / f"{start:%d}"
    return {"dir": directory,
            "record": directory / f"{start:%H%M}.md",
            "audio": directory / f"{start:%H%M}.wav"}


def record_id(session: Sequence[Clip]) -> str:
    return f"{session[0].started_at:%Y%m%d-%H%M}"


def header(session: Sequence[Clip], *, model: Path = MODEL, dropped: int = 0,
           transcribed_at: Optional[datetime] = None) -> str:
    """The record's front matter: what this is, where it came from, and which part of which
    file each minute of it was -- so the audio is still findable after the text is edited."""
    start, end = session[0].started_at, session[-1].ended_at
    files = [f'  - {{name: "{c.path.name}", start: "{c.started_at:%H:%M:%S}", '
             f'seconds: {c.seconds:.1f}}}' for c in session]
    stamp = (transcribed_at or datetime.now()).replace(microsecond=0)
    return "\n".join([
        "---",
        'title: ""',
        f"id: {record_id(session)}",
        "source: recorder",
        "device: vandilion-mini",
        f"started: {start:%Y-%m-%dT%H:%M:%S}",
        f"ended: {end:%Y-%m-%dT%H:%M:%S}",
        f"seconds: {sum(c.seconds for c in session):.1f}",
        f"voice_activated: {'true' if any(c.voice_activated for c in session) else 'false'}",
        "files:",
        *files,
        f"model: {model.name}",
        f"dropped: {dropped}",
        f"transcribed: {stamp:%Y-%m-%dT%H:%M:%S}",
        "---",
        "",
    ])


def clean(segments: Sequence[Tuple[int, str]]) -> Tuple[List[Tuple[int, str]], int]:
    """The segments worth keeping, and how many were dropped.

    Two kinds go: subtitle boilerplate whisper writes over silence, and a segment repeating
    the one before it verbatim, which is the decoder looping on noise. The count comes back
    with them and lands in the record's header -- a transcript quietly shorter than what was
    said is the one failure here nobody would see.
    """
    kept: List[Tuple[int, str]] = []
    dropped = 0
    for offset, text in segments:
        body = " ".join(str(text or "").split())
        if not body:
            continue
        folded = body.casefold()
        if any(phrase in folded for phrase in BOILERPLATE):
            dropped += 1
            continue
        if kept and kept[-1][1].casefold() == folded:
            dropped += 1
            continue
        kept.append((offset, body))
    return kept, dropped


def render(segments: Sequence[Tuple[int, str]], session: Sequence[Clip]) -> str:
    """Whisper's segments as `[HH:MM:SS] text`, stamped with the time of day they were said.

    There are no speaker labels in a Polish transcript -- whisper.cpp diarizes nothing
    outside `small.en` -- so the clock is what tells one side of a conversation from the
    other: a stamp every couple of seconds follows the pauses, and a pause is where the
    speaker changes.

    The offsets whisper reports are into the CONCATENATED audio, which has the gaps between
    clips cut out of it. Each offset is therefore walked back through the clip it falls in,
    so a session stitched across a five-minute pause keeps the real time of day on both
    sides of it instead of drifting by the length of the pause.
    """
    bounds: List[Tuple[float, float, datetime]] = []
    elapsed = 0.0
    for clip in session:
        bounds.append((elapsed, elapsed + clip.seconds, clip.started_at))
        elapsed += clip.seconds

    lines = []
    for offset_ms, text in segments:
        body = " ".join(str(text or "").split())
        if not body:
            continue
        offset = offset_ms / 1000.0
        start, _, began = next(((s, e, b) for s, e, b in bounds if s <= offset < e),
                              bounds[-1] if bounds else (0.0, 0.0, datetime.min))
        stamp = began + timedelta(seconds=offset - start)
        lines.append(f"[{stamp:%H:%M:%S}] {body}")
    return "\n".join(lines)


def recset(text: str, now: datetime) -> str:
    """`RECSET.txt` with the host's time, hour-long parts and voice activation off.

    `PART:0` means one file per eight hours, which is only the right unit for a continuous
    track; recording here is per meeting, so 60 caps a forgotten stop without ever cutting a
    normal conversation in half. Every other line the device wrote is left alone.
    """
    wanted = {"Time": f"{now:%Y%m%d%H%M%S}", "PART": "60", "Vor": "0",
              # Measured on the first real meeting: peaks pinned at full scale, 537 samples
              # clipped, flat factor 6.3 -- `Gain:6` was distorting the loud half of the
              # room, and distortion is what an ASR model mishears. 5 is the device's own
              # advice. `Bit:4` is 384 kbps against 192: twice the card for half the
              # quantisation noise of 4-bit ADPCM, and the card holds 170 hours at that.
              "Gain": "5", "Bit": "4"}
    out = []
    for line in text.splitlines():
        bom = "﻿" if line.startswith("﻿") else ""
        key = line[len(bom):].split(":", 1)[0].strip()
        if key in wanted:
            head = f"{bom}{key}:{wanted.pop(key)}"
            column = line.find("//")
            # The comment goes back where the device had it. Its firmware almost certainly
            # reads `Key:value`, but this file was written BY that firmware, and the cheapest
            # way not to find out is to hand it back the shape it wrote.
            out.append(head if column < 0 else
                       head + " " * max(1, column - len(head)) + line[column:])
        else:
            out.append(line)
    out += [f"{key}:{value}" for key, value in wanted.items()]
    return "\n".join(out) + "\n"


def stale_audio(root: Path, today: date, days: int = AUDIO_DAYS) -> List[Path]:
    """The audio old enough to go. Chosen by the record's own date in the path, not by mtime:
    a file copied twice would otherwise look young forever."""
    cutoff = today - timedelta(days=days)
    out = []
    for wav in sorted(root.glob("*/*/*/*.wav")):
        try:
            day = date(int(wav.parts[-4]), int(wav.parts[-3]), int(wav.parts[-2]))
        except (ValueError, IndexError):
            continue
        if day < cutoff:
            out.append(wav)
    return out


# ── the shell: everything below touches the world ───────────────────────────────

def run(*command: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(c) for c in command], check=True, capture_output=True, text=True)


def duration(path: Path) -> float:
    """Seconds of audio, from ffprobe rather than from the file's size: the device writes
    ADPCM, where bytes and seconds are not the same ratio as in PCM."""
    try:
        done = run("ffprobe", "-v", "error", "-show_entries", "format=duration",
                   "-of", "csv=p=0", path)
        return float((done.stdout or "0").strip() or 0)
    except (subprocess.CalledProcessError, ValueError, OSError):
        return 0.0


def mount_point(uuid: str = DEVICE_UUID) -> Optional[Path]:
    """Where the card is, or None when it is not plugged in."""
    try:
        done = subprocess.run(["findmnt", "-n", "-o", "TARGET", f"UUID={uuid}"],
                              capture_output=True, text=True, check=False)
    except OSError:
        return None
    target = (done.stdout or "").strip().splitlines()
    return Path(target[0]) if target else None


def clips_on(card: Path) -> List[Clip]:
    """Every recording on the card worth transcribing, 0-byte and pocket presses dropped."""
    out: List[Clip] = []
    for path in sorted((card / "RECORD").glob("*")):
        started = clip_time(path.name)
        if started is None or not path.is_file() or path.stat().st_size == 0:
            continue
        seconds = duration(path)
        if seconds < MIN_SECONDS:
            print(f"pomijam {path.name}: {seconds:.1f} s", file=sys.stderr)
            continue
        out.append(Clip(path, started, seconds, path.name[:1].upper() == "V"))
    return out


def transcribe(sources: Sequence[Path], audio: Path,
               model: Path = MODEL) -> List[Tuple[int, str]]:
    """One session's clips into one 16 kHz mono WAV beside the record, and its segments.

    The conversion is not an optimisation: `whisper-cli` reads 16-bit PCM and the card holds
    ADPCM. `-ng` keeps it off the GPU, where it would abort against llama.cpp's slot.
    """
    with tempfile.TemporaryDirectory(prefix="corpus-") as tmp:
        staged = []
        for index, source in enumerate(sources):
            part = Path(tmp) / f"{index:03d}.wav"
            run("ffmpeg", "-nostdin", "-v", "error", "-i", source,
                "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", part)
            staged.append(part)
        if len(staged) == 1:
            shutil.copy2(staged[0], audio)
        else:
            listing = Path(tmp) / "parts.txt"
            listing.write_text("".join(f"file '{p}'\n" for p in staged), encoding="utf-8")
            run("ffmpeg", "-nostdin", "-v", "error", "-f", "concat", "-safe", "0",
                "-i", listing, "-c", "copy", audio)
        out = Path(tmp) / "text"
        vad = ["--vad", "--vad-model", str(VAD_MODEL), "--vad-threshold", VAD_THRESHOLD,
               "-vspd", "100"] if VAD_MODEL.is_file() else []
        if not vad:
            print(f"bez VAD (brak {VAD_MODEL}): cisza zostanie zmyślona — make vad-model",
                  file=sys.stderr)
        run("whisper-cli", "-ng", "-l", LANGUAGE, "-t", str(THREADS), "-m", model,
            *vad, "-sns", "-oj", "-of", out, audio)
        spoken = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
        return [(int(seg.get("offsets", {}).get("from") or 0), str(seg.get("text") or ""))
                for seg in spoken.get("transcription") or []]


def announce(text: str, url: str = ANNOUNCE_URL) -> None:
    """Tell the robot, and never fail over it: this script's job is done before it speaks."""
    payload = json.dumps({"text": text, "kind": "corpus", "key": "corpus"}).encode("utf-8")
    request = urllib.request.Request(url, data=payload, method="POST")
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=3.0):
            return
    except (urllib.error.URLError, OSError, ValueError) as exc:
        print(f"announce: {exc}", file=sys.stderr)


def sweep(root: Path, today: Optional[date] = None) -> List[Path]:
    gone = stale_audio(root, today or date.today())
    for wav in gone:
        wav.unlink(missing_ok=True)
    return gone


def ingest(card: Path, root: Path = CORPUS, *, model: Path = MODEL) -> List[Path]:
    """Every session on the card that has no record yet. A card plugged in twice writes
    nothing twice: the record's path is derived from the recording's own start time, so its
    existence is the whole idempotency check."""
    written: List[Path] = []
    for session in sessions(clips_on(card)):
        paths = record_paths(session, root)
        if paths["record"].exists():
            continue
        paths["dir"].mkdir(parents=True, exist_ok=True)
        segments, dropped = clean(transcribe([c.path for c in session], paths["audio"], model))
        paths["record"].write_text(
            header(session, model=model, dropped=dropped) + render(segments, session) + "\n",
            encoding="utf-8")
        written.append(paths["record"])
        print(f"zapisano {paths['record']}")
    return written


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--card", type=Path, default=None,
                        help="where the recorder is mounted; found by UUID when omitted")
    parser.add_argument("--root", type=Path, default=CORPUS, help="the corpus root")
    parser.add_argument("--no-announce", action="store_true")
    args = parser.parse_args(argv)

    card = args.card or mount_point()
    if card is None or not (card / "RECORD").is_dir():
        print(f"dyktafon nie jest podpięty (UUID {DEVICE_UUID})", file=sys.stderr)
        return 0
    if not MODEL.is_file():
        print(f"brak modelu whispera: {MODEL}", file=sys.stderr)
        return 1

    written = ingest(card, args.root)
    gone = sweep(args.root)
    if gone:
        print(f"sprzątnięto {len(gone)} nagrań starszych niż {AUDIO_DAYS} dni")

    settings = card / "RECSET.txt"
    if settings.is_file():
        # Read and written WITH the byte-order mark the device put there: dropping it would
        # be a one-byte experiment on firmware nobody here can read.
        settings.write_text(recset(settings.read_text(encoding="utf-8"), datetime.now()),
                            encoding="utf-8")

    if written and not args.no_announce:
        count = len(written)
        announce(f"Przepisałem {count} {'nagranie' if count == 1 else 'nagrania'} do korpusu.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
