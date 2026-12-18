"""The recorder's card into the corpus: the judgement, without the hardware.

What is tested here is what the script DECIDES -- which files are one session, where a record
lands, what its header says, what `RECSET.txt` becomes, which audio is old enough to go. The
three programs it drives (ffprobe, ffmpeg, whisper-cli) are not: they are given a fake
`run`, because a test that needs 28 seconds of CPU and a 874 MB model tests whisper, not this.

Every expected value is taken from the device itself (`RECSET.txt` and the names in
`RECORD/`, read on 2026-12-18) or from decision 0007, never from what the script happens to
produce.
"""
from __future__ import annotations

import importlib.util
import sys
from datetime import date, datetime
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _load():
    """Registered in `sys.modules` before it runs: `@dataclass` resolves its own module there,
    and a module that is not in it fails at class creation."""
    # NOT "corpus": that name belongs to the plugin package in plugins/private/, which
    # tests/test_private.py imports in the same session. Two different things, one word.
    spec = importlib.util.spec_from_file_location("corpus_pipeline",
                                                 REPO / "scripts" / "corpus.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["corpus_pipeline"] = module
    spec.loader.exec_module(module)
    return module


corpus = _load()


def clip(name: str, seconds: float) -> "corpus.Clip":
    started = corpus.clip_time(name)
    assert started is not None, name
    return corpus.Clip(Path("/card/RECORD") / name, started, seconds,
                       name[:1].upper() == "V")


class TestTheNameIsTheClock:
    """`R20221129-185845.WAV` — the only timestamp the device carries."""

    def test_a_pressed_recording_is_read(self):
        assert corpus.clip_time("R20221129-185845.WAV") == datetime(2022, 11, 29, 18, 58, 45)

    def test_a_voice_activated_recording_is_read_too(self):
        assert corpus.clip_time("V20221129-163959.WAV") == datetime(2022, 11, 29, 16, 39, 59)

    def test_the_devices_own_mp3_test_files_are_not_recordings(self):
        """`Test file 01.mp3` ships on the card from the factory."""
        assert corpus.clip_time("Test file 01.mp3") is None

    def test_a_name_with_an_impossible_date_is_not_a_recording(self):
        assert corpus.clip_time("R20221345-185845.WAV") is None


class TestWhatIsOneSession:
    def test_two_presses_three_minutes_apart_are_one_session(self):
        """A battery change, a pause, `PART` cutting an hour: one conversation."""
        first = clip("R20261218-100000.WAV", 600)      # 10:00–10:10
        second = clip("R20261218-101300.WAV", 300)     # 10:13–10:18
        assert corpus.sessions([first, second]) == [[first, second]]

    def test_a_gap_longer_than_five_minutes_starts_a_new_session(self):
        first = clip("R20261218-100000.WAV", 600)      # ends 10:10
        second = clip("R20261218-102000.WAV", 300)     # starts 10:20
        assert corpus.sessions([first, second]) == [[first], [second]]

    def test_clips_are_grouped_in_time_order_whatever_order_they_arrive_in(self):
        late = clip("R20261218-140000.WAV", 60)
        early = clip("R20261218-090000.WAV", 60)
        assert corpus.sessions([late, early]) == [[early], [late]]

    def test_a_chain_of_short_clips_is_one_session_not_a_pair(self):
        one = clip("R20261218-100000.WAV", 60)
        two = clip("R20261218-100400.WAV", 60)
        three = clip("R20261218-100800.WAV", 60)
        assert corpus.sessions([one, two, three]) == [[one, two, three]]


class TestWhereARecordLands:
    def test_the_path_is_the_recordings_own_start_time(self):
        session = [clip("R20261218-143000.WAV", 60)]
        paths = corpus.record_paths(session, Path("/corpus"))
        assert paths["record"] == Path("/corpus/2026/12/18/1430.md")
        assert paths["audio"] == Path("/corpus/2026/12/18/1430.wav")

    def test_the_identifier_is_what_the_journal_will_carry(self):
        """`src: corpus:20261218-1430` in a backlog item's description (decision 0007)."""
        assert corpus.record_id([clip("R20261218-143000.WAV", 60)]) == "20261218-1430"

    def test_a_stitched_session_is_named_after_its_first_clip(self):
        session = corpus.sessions([clip("R20261218-143000.WAV", 600),
                                   clip("R20261218-144200.WAV", 60)])[0]
        assert corpus.record_paths(session, Path("/corpus"))["record"].name == "1430.md"


class TestTheRecordsHeader:
    def test_it_names_every_source_file_and_its_span(self):
        session = corpus.sessions([clip("R20261218-143000.WAV", 600),
                                   clip("R20261218-144200.WAV", 120)])[0]
        head = corpus.header(session, model=Path("ggml-large-v3-turbo-q8_0.bin"),
                             transcribed_at=datetime(2026, 12, 18, 19, 0, 0))
        assert 'id: 20261218-1430' in head
        assert 'started: 2026-12-18T14:30:00' in head
        assert 'ended: 2026-12-18T14:44:00' in head
        assert 'name: "R20261218-143000.WAV", start: "14:30:00", seconds: 600.0' in head
        assert 'name: "R20261218-144200.WAV", start: "14:42:00", seconds: 120.0' in head
        assert head.startswith("---\ntitle: \"\"\n")

    def test_the_title_is_left_empty_for_a_human(self):
        """At transcription time nobody knows what the conversation was about, and a rename
        would break the references already written into the journal."""
        head = corpus.header([clip("R20261218-143000.WAV", 60)])
        assert 'title: ""' in head

    def test_a_voice_activated_session_says_so(self):
        head = corpus.header([clip("V20261218-143000.WAV", 60)])
        assert "voice_activated: true" in head


class TestWhatWhisperMadeUp:
    """Two things in a transcript were never said: boilerplate written over silence, and a
    segment repeating the one before it. Both measured on the first real meeting."""

    def test_the_boilerplate_whisper_writes_over_silence_is_dropped(self):
        kept, dropped = corpus.clean([(0, " Omówiliśmy budżet."),
                                      (30_000, " Wszystkie prawa zastrzeżone."),
                                      (60_000, " I wracamy do tematu.")])
        assert [text for _, text in kept] == ["Omówiliśmy budżet.", "I wracamy do tematu."]
        assert dropped == 1

    def test_a_segment_repeating_the_one_before_it_is_dropped(self):
        """37 of the baseline run's 125 segments were verbatim repeats of their predecessor:
        the decoder looping on noise."""
        kept, dropped = corpus.clean([(0, " tak, tak"), (2_000, " tak, tak"),
                                      (4_000, " TAK, TAK"), (6_000, " no dobrze")])
        assert [text for _, text in kept] == ["tak, tak", "no dobrze"]
        assert dropped == 2

    def test_the_same_words_said_again_later_are_kept(self):
        """Only a repeat of the segment IMMEDIATELY before it is a loop. Somebody saying the
        same short thing twice in a conversation is a conversation."""
        kept, dropped = corpus.clean([(0, " dobra"), (2_000, " i co dalej"), (9_000, " dobra")])
        assert len(kept) == 3 and dropped == 0

    def test_a_phrase_somebody_might_actually_say_is_not_boilerplate(self):
        """„Dziękuję za uwagę" is the same kind of residue and is deliberately absent from
        the list: it is also how a presentation ends."""
        kept, _ = corpus.clean([(0, " Dziękuję za uwagę.")])
        assert [text for _, text in kept] == ["Dziękuję za uwagę."]

    def test_what_was_dropped_is_counted_into_the_header(self):
        """A transcript quietly shorter than the conversation is the one failure nobody would
        see, so the number goes in the record."""
        head = corpus.header([clip("R20261218-143000.WAV", 60)], dropped=3)
        assert "dropped: 3" in head


class TestStampingWhatWasSaid:
    """`[HH:MM:SS] text`: with no speaker labels in a Polish transcript, the clock is what
    tells one side of a conversation from the other."""

    def test_a_segment_carries_the_time_of_day_it_was_said(self):
        session = [clip("R20261218-143000.WAV", 600)]
        assert corpus.render([(0, " Dzień dobry."), (65_000, " No to zaczynamy.")],
                             session) == (
            "[14:30:00] Dzień dobry.\n"
            "[14:31:05] No to zaczynamy.")

    def test_a_stitched_session_does_not_drift_across_the_pause(self):
        """Whisper's offsets are into the concatenated audio, where the pause between two
        clips is simply absent. A segment in the second clip is stamped from THAT clip's own
        start, not from the first one's plus the offset."""
        session = corpus.sessions([clip("R20261218-143000.WAV", 600),      # 14:30–14:40
                                   clip("R20261218-144300.WAV", 300)])[0]  # 14:43–14:48
        # 10 s into the second clip is offset 610 s in the concatenation, and 14:43:10.
        assert corpus.render([(610_000, " A wracając do tematu.")], session) == \
            "[14:43:10] A wracając do tematu."

    def test_a_segment_past_the_end_still_gets_a_stamp(self):
        """Durations come from ffprobe and segments from whisper; a rounding difference at
        the very end must not drop a line of the conversation."""
        session = [clip("R20261218-143000.WAV", 60)]
        assert corpus.render([(60_500, " Dobra, to tyle.")], session).startswith("[14:31:")

    def test_an_empty_segment_is_not_a_line(self):
        session = [clip("R20261218-143000.WAV", 60)]
        assert corpus.render([(0, "   "), (1000, " Jest.")], session) == "[14:30:01] Jest."


class TestTheDevicesSettings:
    #: `RECSET.txt`, as the device wrote it (read 2026-12-18).
    AS_FOUND = (
        "﻿Time:20261218063400  // Time setting,YYYY―ＭＭ-DD―HHMMSS, Advice: Not change\n"
        "Gain:6               // Adjust recording sensitivity 0-7, Advice:5\n"
        "Vor:0                // 0 means voice activated mode is off, 1-10 means is on, Advice: 0\n"
        "Bit:3                // 0-32kbps  1-64kbps  2-128kbps  3-192kbps 4-384kbps, Advice: 3\n"
        "PART:0               // Recording file division, Adjustment 0-240 minutes, 0 meaning 8 hours, Advice:0\n"
    )

    def test_the_clock_is_set_to_the_host(self):
        out = corpus.recset(self.AS_FOUND, datetime(2026, 12, 18, 20, 15, 30))
        assert out.splitlines()[0].startswith("﻿Time:20261218201530")

    def test_the_byte_order_mark_the_device_wrote_survives(self):
        """One byte of firmware trivia nobody here can check, so it goes back unchanged."""
        assert corpus.recset(self.AS_FOUND, datetime(2026, 12, 18, 20, 15, 30))[0] == "﻿"

    def test_the_comment_stays_in_the_column_the_device_put_it_in(self):
        out = corpus.recset(self.AS_FOUND, datetime(2026, 12, 18, 20, 15, 30))
        line = next(row for row in out.splitlines() if row.startswith("PART:"))
        assert line.index("//") == self.AS_FOUND.splitlines()[4].index("//")

    def test_an_eight_hour_file_becomes_an_hour(self):
        out = corpus.recset(self.AS_FOUND, datetime(2026, 12, 18, 20, 15, 30))
        assert any(line.startswith("PART:60") for line in out.splitlines())

    def test_the_gain_comes_down_and_the_bitrate_goes_up(self):
        """Measured, not preferred: the first real meeting clipped 537 samples at full scale
        with `Gain:6`, and 4-bit ADPCM at 192 kbps is the other half of the noise."""
        out = corpus.recset(self.AS_FOUND, datetime(2026, 12, 18, 20, 15, 30))
        assert any(line.startswith("Gain:5") for line in out.splitlines())
        assert any(line.startswith("Bit:4") for line in out.splitlines())

    def test_voice_activation_stays_off(self):
        out = corpus.recset(self.AS_FOUND, datetime(2026, 12, 18, 20, 15, 30))
        assert any(line.startswith("Vor:0") for line in out.splitlines())

    def test_everything_else_the_device_wrote_is_left_alone(self):
        """Only the five keys this pipeline has a measured reason for are touched."""
        out = corpus.recset(self.AS_FOUND + "Lang:1  // menu language\n",
                            datetime(2026, 12, 18, 20, 15, 30))
        assert "Lang:1  // menu language" in out

    def test_the_devices_own_comment_survives_a_rewritten_line(self):
        out = corpus.recset(self.AS_FOUND, datetime(2026, 12, 18, 20, 15, 30))
        assert "// Recording file division" in out

    def test_a_missing_key_is_added_rather_than_assumed(self):
        out = corpus.recset("Gain:6\n", datetime(2026, 12, 18, 20, 15, 30))
        assert "PART:60" in out and "Vor:0" in out and "Time:20261218201530" in out


class TestSweepingTheAudio:
    def test_audio_older_than_thirty_days_goes_and_its_transcript_stays(self, tmp_path):
        old = tmp_path / "2026" / "10" / "01"
        old.mkdir(parents=True)
        (old / "1200.wav").write_bytes(b"x")
        (old / "1200.md").write_text("---\n---\n", encoding="utf-8")
        gone = corpus.sweep(tmp_path, date(2026, 12, 18))
        assert gone == [old / "1200.wav"]
        assert not (old / "1200.wav").exists()
        assert (old / "1200.md").exists()

    def test_audio_inside_the_window_stays(self, tmp_path):
        recent = tmp_path / "2026" / "12" / "17"
        recent.mkdir(parents=True)
        (recent / "0900.wav").write_bytes(b"x")
        assert corpus.sweep(tmp_path, date(2026, 12, 18)) == []
        assert (recent / "0900.wav").exists()


class TestIngest:
    """The loop, with the three programs faked: what it writes, and what it refuses to write
    twice."""

    @pytest.fixture
    def card(self, tmp_path):
        record = tmp_path / "card" / "RECORD"
        record.mkdir(parents=True)
        (record / "R20261218-143000.WAV").write_bytes(b"x" * 1024)
        (record / "R20261218-144200.WAV").write_bytes(b"x" * 1024)
        (record / "R20261218-180000.WAV").write_bytes(b"x" * 1024)
        (record / "R20261218-190000.WAV").write_bytes(b"")          # the device leaves these
        (record / "Test file 01.mp3").write_bytes(b"x" * 1024)      # factory file
        return tmp_path / "card"

    @pytest.fixture
    def fakes(self, monkeypatch):
        monkeypatch.setattr(corpus, "duration", lambda path: 600.0)
        spoken = []

        def transcribe(sources, audio, model=None):
            audio.write_bytes(b"wav")
            spoken.append(tuple(Path(s).name for s in sources))
            return [(0, " to jest transkrypt"), (9_000, " Wszystkie prawa zastrzeżone.")]

        monkeypatch.setattr(corpus, "transcribe", transcribe)
        return spoken

    def test_each_session_becomes_one_record_with_its_audio(self, card, tmp_path, fakes):
        written = corpus.ingest(card, tmp_path / "corpus")
        assert [p.name for p in written] == ["1430.md", "1800.md"]
        assert (tmp_path / "corpus" / "2026" / "12" / "18" / "1430.wav").exists()
        body = (tmp_path / "corpus" / "2026" / "12" / "18" / "1430.md").read_text("utf-8")
        assert body.endswith("[14:30:00] to jest transkrypt\n")
        assert "zastrzeżone" not in body and "dropped: 1" in body
        assert "id: 20261218-1430" in body

    def test_the_two_clips_of_one_session_are_transcribed_together(self, card, tmp_path,
                                                                   fakes):
        corpus.ingest(card, tmp_path / "corpus")
        assert fakes[0] == ("R20261218-143000.WAV", "R20261218-144200.WAV")

    def test_a_card_plugged_in_twice_writes_nothing_twice(self, card, tmp_path, fakes):
        corpus.ingest(card, tmp_path / "corpus")
        assert corpus.ingest(card, tmp_path / "corpus") == []
        assert len(fakes) == 2

    def test_an_empty_file_is_skipped(self, card, tmp_path, fakes):
        corpus.ingest(card, tmp_path / "corpus")
        assert not (tmp_path / "corpus" / "2026" / "12" / "18" / "1900.md").exists()

    def test_a_pocket_press_is_skipped(self, card, tmp_path, monkeypatch):
        monkeypatch.setattr(corpus, "duration", lambda path: 2.0)
        monkeypatch.setattr(corpus, "transcribe",
                            lambda *a, **k: pytest.fail("nothing should be transcribed"))
        assert corpus.ingest(card, tmp_path / "corpus") == []

    def test_nothing_on_the_card_is_touched(self, card, tmp_path, fakes):
        before = {p.name: p.read_bytes() for p in (card / "RECORD").iterdir()}
        corpus.ingest(card, tmp_path / "corpus")
        after = {p.name: p.read_bytes() for p in (card / "RECORD").iterdir()}
        assert before == after
