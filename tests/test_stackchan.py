"""The Stack-chan platform: what reaches the speaker, and what the device is told.

Fixture-level, no Hermes and no robot. The subject is the half of buddy's bridge that is
NOT voice synthesis -- text sanitation, the turn window, the command queue -- because that
half has no other home once Hermes owns STT and TTS.
"""
import time

import pytest

from stackchan import speech_text


class TestForSpeech:
    """Everything a speaker cannot pronounce, stripped. Ported from buddy's
    bridge/app.py:375-415, where it was measured against a real robot."""

    def test_markdown_never_reaches_the_speaker(self):
        assert speech_text.for_speech("**Tak**, _jasne_.") == "Tak, jasne."

    def test_a_bullet_list_becomes_sentences(self):
        """SOUL.md forbids lists; this is what happens when the model writes one anyway.
        A leading dash read aloud is the word "myślnik"."""
        spoken = speech_text.for_speech("Masz dwa:\n- mleko\n- chleb")
        assert "-" not in spoken and "myślnik" not in spoken
        assert spoken == "Masz dwa. mleko. chleb."

    def test_hyphenated_polish_words_survive(self):
        """`-` is deliberately NOT in the markdown class: Polish is full of
        biało-czerwony, and stripping the hyphen slurs the vowels together."""
        assert speech_text.for_speech("Bialo-czerwony.") == "Bialo-czerwony."

    def test_an_emotion_tag_is_peeled_off_and_returned(self):
        """The agent has no tool for its face and is told not to describe one, so a tag
        is the model doing it anyway -- which small models do. Honouring it costs one
        regex; letting it reach the speaker costs a robot reading stage directions."""
        text, emotion = speech_text.split_expression("[happy] No to lecimy.")
        assert (text, emotion) == ("No to lecimy.", "happy")
        assert speech_text.split_expression("Zwykle zdanie.") == ("Zwykle zdanie.", None)

    def test_a_body_command_written_as_text_is_removed_not_spoken(self):
        assert "nod" not in speech_text.for_speech("Tak[nod]dalej.")
        # Replaced with a space, not nothing, so two words do not fuse into one.
        assert speech_text.for_speech("Tak[nod]dalej.") == "Tak dalej."

    def test_a_dangling_clause_becomes_a_sentence(self):
        assert speech_text.for_speech("Po pierwsze:") == "Po pierwsze."

    def test_silence_is_recognised_whatever_the_casing(self):
        """The silence contract with SOUL.md: the single word `cisza` means say nothing.
        A robot that speaks the word "cisza" out loud has got it exactly backwards."""
        for raw in ("cisza", "  Cisza.  ", "CISZA"):
            assert speech_text.is_silence(raw), raw
        assert not speech_text.is_silence("cisza nocna zapadla nad miastem")


class TestSynthesis:
    """`audio.synthesize`: the one path every spoken line that is not an auto-TTS reply goes
    through -- `stackchan_say`, the adapter's fallback when auto-TTS declines, and every
    announcement. It parses the speech engine's answer as JSON, and for a while the module
    did not import json: the NameError escaped its own `except (OSError, ValueError)` and the
    robot raised instead of speaking."""

    def _engine(self, monkeypatch, written):
        """Hermes' TTS tool, faked, writing a real WAV where it is told to."""
        import json as json_mod
        import sys
        import types
        import wave

        def text_to_speech_tool(text, output_path):
            with wave.open(output_path, "wb") as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(22050)
                out.writeframes(b"\x00\x00" * 64)
            written.append((text, output_path))
            return json_mod.dumps({"success": True, "file_paths": [output_path]})

        module = types.ModuleType("tools.tts_tool")
        module.text_to_speech_tool = text_to_speech_tool
        package = types.ModuleType("tools")
        package.tts_tool = module
        monkeypatch.setitem(sys.modules, "tools", package)
        monkeypatch.setitem(sys.modules, "tools.tts_tool", module)

    def test_a_sentence_comes_back_as_wav_bytes_and_its_rate(self, monkeypatch):
        from stackchan import audio

        written = []
        self._engine(monkeypatch, written)
        wav, rate, channels = audio.synthesize("Gotowe.")
        assert wav[:4] == b"RIFF" and (rate, channels) == (22050, 1)
        assert written and written[0][0] == "Gotowe."

    def test_the_file_the_engine_wrote_is_removed(self, monkeypatch):
        """Hermes' own cleanup is not in this path: these are the plugin's temp files."""
        import os

        from stackchan import audio

        written = []
        self._engine(monkeypatch, written)
        audio.synthesize("Gotowe.")
        assert not os.path.exists(written[0][1])


class TestCommandQueue:
    """The queue is why the ESP32 needs no server of its own: it polls, and whatever the
    agent queued mid-turn arrives on the next poll. Bounded, because a device that has been
    asleep for an hour must not be handed an hour of stale faces."""

    def test_a_burst_is_drained_in_one_poll(self):
        """buddy's firmware runs the poll on its own FreeRTOS task; handing it one command
        per round trip would show a face and a gesture seconds apart."""
        from stackchan import device
        q = device.CommandQueue(limit=8)
        q.put({"type": "face", "emotion": "happy"})
        q.put({"type": "speak", "clip": "a1"})

        assert q.drain() == [{"type": "face", "emotion": "happy"},
                             {"type": "speak", "clip": "a1"}]
        assert q.drain() == []

    def test_the_oldest_command_is_dropped_when_full_not_the_newest(self):
        """A full queue means nobody collected; the newest face is the true one."""
        from stackchan import device
        q = device.CommandQueue(limit=2)
        for i in range(4):
            q.put({"type": "face", "emotion": str(i)})

        assert [c["emotion"] for c in q.drain()] == ["2", "3"]

    def test_a_face_jumps_the_queue_so_the_expression_is_on_before_the_mouth_moves(self):
        """auto-TTS hands over the audio before the reply text that carries the emotion, so a
        plain `put` would land the face in the same drain but one step too late."""
        from stackchan import device
        q = device.CommandQueue(limit=8)
        q.put({"type": "speak"})
        q.put_first({"type": "face", "emotion": "happy"})

        assert q.drain() == [{"type": "face", "emotion": "happy"}, {"type": "speak"}]

    def test_waiting_returns_at_once_when_something_is_already_queued(self):
        from stackchan import device
        q = device.CommandQueue()
        q.put({"type": "speak"})

        started = time.monotonic()
        q.wait(5.0)

        assert time.monotonic() - started < 1.0, "a poll blocked on a queue that had an answer"

    def test_waiting_gives_up_on_an_empty_queue(self):
        """An empty list is a valid answer to a poll; the wait just bounds how long the device
        holds the connection open for one."""
        from stackchan import device
        q = device.CommandQueue()

        started = time.monotonic()
        q.wait(0.05)

        assert time.monotonic() - started >= 0.05
        assert q.drain() == []


def _tone(seconds: float, level: int, rate: int = 22050, jitter: bool = False) -> bytes:
    """A WAV of a constant level, optionally re-encoded badly enough to change every byte --
    which is what the platform's own round trip does to a clip it hands back."""
    import math, struct, wave, io
    frames = int(rate * seconds)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        body = bytearray()
        for i in range(frames):
            value = level if not jitter else int(level * (0.97 + 0.03 * math.sin(i / 97.0)))
            body += struct.pack("<h", max(-32768, min(32767, value)))
        handle.writeframes(bytes(body))
    return buffer.getvalue()


class TestTurnWindow:
    """One robot, one conversation. A second clip arriving while the agent is still
    thinking must not start a second turn -- the model would answer both and the speaker
    would read them over each other."""

    def test_a_turn_is_accepted_when_idle_and_refused_while_busy(self):
        from stackchan import device
        w = device.TurnWindow()

        assert w.begin() is True
        assert w.begin() is False, "a second turn started while the first was running"
        w.finish()
        assert w.begin() is True

    def test_an_interrupt_frees_the_window_and_drops_the_pending_reply(self):
        """Screen touch: the person changed their mind mid-answer."""
        from stackchan import device
        w = device.TurnWindow()
        w.begin()
        w.offer_reply(b"RIFF....WAVEfake", 22050)

        w.interrupt()

        assert w.take_reply() is None, "an interrupted reply was still delivered"
        assert w.begin() is True

    def test_the_question_is_never_handed_back_as_the_answer(self):
        """2026-12-17, from the room: the robot repeats you and the answer turns up only in
        Hermes' chat. Something in the voice path offers the inbound clip about two seconds
        after it arrives, before the agent has answered; the real answer lands afterwards, in a
        slot whoever polled first has already emptied. The window knows both, so it refuses."""
        from stackchan import device
        clip = _tone(2.0, 6000)
        w = device.TurnWindow()
        w.begin(clip)

        w.offer_reply(_tone(2.0, 6000, jitter=True), 22050)     # the clip, re-encoded

        assert w.take_reply() is None, "the question was offered as the answer"

    def test_a_real_answer_of_the_same_length_still_gets_through(self):
        """The refusal compares shape as well as length: silence against a tone is not the same
        recording, and an answer thrown away would be worse than an echo."""
        from stackchan import device
        w = device.TurnWindow()
        w.begin(_tone(2.0, 6000))

        w.offer_reply(_tone(2.0, 0), 22050)

        assert w.take_reply() is not None, "a real answer was refused as an echo"

    def test_a_turn_with_no_clip_behind_it_refuses_nothing(self):
        """`begin()` with no audio -- every caller but the device -- must not start comparing
        the answer against an empty question."""
        from stackchan import device
        w = device.TurnWindow()
        w.begin()

        w.offer_reply(_tone(1.0, 6000), 22050)

        assert w.take_reply() is not None

    def test_a_reply_is_delivered_exactly_once(self):
        """The device fetches it and plays it; a second fetch must not replay the answer."""
        from stackchan import device
        w = device.TurnWindow()
        w.begin()
        w.offer_reply(b"RIFF....WAVEfake", 22050)
        w.finish()

        assert w.take_reply() == device.Reply(b"RIFF....WAVEfake", 22050, 1)
        assert w.take_reply() is None

    def test_the_reply_is_held_as_bytes_so_hermes_deleting_the_file_cannot_empty_it(self, tmp_path):
        """The regression this whole module turns on. Auto-TTS hands over a path and Hermes
        removes that file in a `finally` the moment `send_voice` returns (base.py:4300-4307),
        so a window holding the path had nothing left to serve and every spoken turn ended in
        silence. Holding bytes is what makes the answer outlive its file."""
        from stackchan import device
        written = tmp_path / "tts_reply_deadbeef.wav"
        written.write_bytes(b"RIFF....WAVEfake")
        w = device.TurnWindow()
        w.begin()
        w.offer_reply(written.read_bytes(), 22050)
        w.finish()

        written.unlink()                                  # exactly what Hermes does next

        assert w.take_reply().audio == b"RIFF....WAVEfake"

    def test_a_turn_that_never_answered_stops_blocking_the_next_one(self):
        """A turn ending without `send` or `send_voice` used to hold the window forever: every
        later clip got 409 and the robot was deaf until the gateway restarted."""
        from stackchan import device
        w = device.TurnWindow(turn_ttl_s=0.05)

        assert w.begin() is True
        assert w.begin() is False, "the wedge-breaker fired while the turn was still young"
        time.sleep(0.06)
        assert w.begin() is True, "an abandoned window was never taken over"

    def test_a_reply_nobody_collected_in_time_is_dropped_rather_than_spoken_late(self):
        from stackchan import device
        w = device.TurnWindow(reply_ttl_s=0.05)
        w.begin()
        w.offer_reply(b"RIFF....WAVEfake", 22050)
        w.finish()

        time.sleep(0.06)

        assert w.take_reply() is None


class TestClipStore:
    """Audio the agent interjected, which is not the answer to anything and must not displace
    one that is still being collected."""

    def test_a_clip_is_handed_over_once(self):
        from stackchan import device
        store = device.ClipStore()

        clip_id = store.put(b"RIFF....WAVEfake", 22050)

        assert store.take(clip_id) == device.Reply(b"RIFF....WAVEfake", 22050, 1)
        assert store.take(clip_id) is None, "a retried fetch replayed the interjection"

    def test_the_oldest_clip_is_dropped_when_full(self):
        from stackchan import device
        store = device.ClipStore(limit=2)
        ids = [store.put(bytes([i]), 22050) for i in range(4)]

        assert [store.take(i) is None for i in ids] == [True, True, False, False]


class TestBodyToolset:
    """Three tools on a profile that deliberately carries three toolsets, so each is asked
    what it buys. None of them may raise at a bare session with no robot attached."""

    def test_every_tool_answers_when_no_robot_is_attached(self):
        """A terminal session against this profile has the tools and no device. SOUL.md
        describes a display, two servos and a speaker either way."""
        import json

        from stackchan import body
        body.detach()
        tool = body.Body()

        assert json.loads(tool.say({"text": "cześć"}))["spoken"] is False
        assert json.loads(tool.status({}))["connected"] is False
        assert json.loads(tool.battery({}))["state"] == "unknown"

    def test_the_silence_token_is_honoured_rather_than_spoken(self):
        """The agent is allowed to be asked to speak and answer that it would rather not."""
        import json

        from stackchan import body
        tool = body.Body()

        said = json.loads(tool.say({"text": "cisza"}))

        assert said["spoken"] is False
        assert "nic do powiedzenia" in said["reason"]

    def test_battery_is_reported_as_the_bridge_interpreted_it(self, monkeypatch):
        """Not re-derived here. The bridge sees `X-Buddy-Battery` on every call the device
        makes and knows whether it is still answering; two readings of one gauge drift."""
        import json

        from stackchan import body

        class Robot:
            telemetry = {"battery": {"state": "usb_no_battery", "low": False, "percent": 0}}

        monkeypatch.setattr(body, "_adapter", Robot())

        assert json.loads(body.Body().battery({}))["state"] == "usb_no_battery"

    def test_saying_a_line_parks_a_clip_and_puts_the_face_in_front_of_it(self, monkeypatch):
        import json

        from stackchan import body, device

        class Robot:
            telemetry: dict = {}

            def __init__(self):
                self.clips, self.queue = device.ClipStore(), device.CommandQueue()

            def offer_clip(self, wav, rate, channels=1):
                return self.clips.put(wav, rate, channels)

            def queue_clip(self, clip_id):
                self.queue.put({"type": "speak", "url": f"/clip/{clip_id}"})

            def queue_face(self, emotion):
                self.queue.put_first({"type": "face", "emotion": emotion})

        robot = Robot()
        monkeypatch.setattr(body, "_adapter", robot)
        monkeypatch.setattr(body.audio, "synthesize", lambda _text: (b"RIFF....WAVEfake", 22050, 1))

        said = json.loads(body.Body().say({"text": "[happy] Zaraz wracam."}))

        assert said == {"spoken": True, "text": "Zaraz wracam.", "expression": "happy"}
        queued = robot.queue.drain()
        assert [c["type"] for c in queued] == ["face", "speak"], \
            "the expression landed after the mouth moved"
        assert robot.clips.take(queued[1]["url"].rsplit("/", 1)[-1]) is not None


class TestDeviceAPI:
    """The contract the firmware is written against, over a real socket. No Hermes here:
    http_api imports nothing but the standard library, which is why it can be tested at all."""

    @pytest.fixture
    def api(self, tmp_path):
        import json as _json
        import urllib.error
        import urllib.request
        from stackchan import device, http_api, settings

        state = {"turns": [], "telemetry": {}, "interrupts": 0}
        window, queue, clips = device.TurnWindow(), device.CommandQueue(), device.ClipStore()

        def on_turn(audio: bytes) -> bool:
            if not window.begin():
                return False
            state["turns"].append(audio)
            window.offer_reply(b"RIFF....WAVEfake", 22050)
            window.finish()
            return True

        def on_interrupt():
            state["interrupts"] += 1
            window.interrupt()

        cfg = settings._merge(settings.DEFAULTS, {"bind": "127.0.0.1", "port": 0, "token": "t0k"})
        srv = http_api.DeviceAPI(cfg, on_turn=on_turn, on_reply=window.take_reply,
                                 on_commands=queue.drain, on_telemetry=state["telemetry"].update,
                                 on_interrupt=on_interrupt, on_wait=queue.wait,
                                 is_busy=lambda: window.busy, on_clip=clips.take)
        srv.start()
        port = srv._server.server_address[1]

        def call(method, path, body=None, token="t0k", ctype="application/json"):
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=body, method=method)
            if token is not None:
                req.add_header("X-Buddy-Token", token)
            if body is not None:
                req.add_header("Content-Type", ctype)
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, r.read(), dict(r.headers)
            except urllib.error.HTTPError as e:
                return e.code, e.read(), dict(e.headers)

        yield {"call": call, "state": state, "queue": queue, "json": _json, "window": window,
               "clips": clips}
        srv.stop()

    def test_a_clip_is_accepted_and_its_reply_collected_once(self, api):
        status, _, _ = api["call"]("POST", "/turn", b"RIFF....WAVEclip", ctype="audio/wav")
        assert status == 202
        assert api["state"]["turns"] == [b"RIFF....WAVEclip"]

        status, body, headers = api["call"]("GET", "/reply")
        assert status == 200 and body == b"RIFF....WAVEfake"
        assert headers["Content-Type"] == "audio/wav"
        # The rate rides a header as well as the body: buddy's bridge re-chunks this into raw
        # PCM for the device, and that stream has no header left to carry it.
        assert headers["X-Buddy-Rate"] == "22050"
        assert headers["X-Buddy-Channels"] == "1"
        # Once. The device retries a failed read, and hearing the answer twice is worse
        # than not hearing it.
        assert api["call"]("GET", "/reply")[0] == 204

    def test_an_empty_upload_is_refused_rather_than_sent_to_the_model(self, api):
        assert api["call"]("POST", "/turn", b"", ctype="audio/wav")[0] == 400
        assert api["state"]["turns"] == []

    def test_a_wrong_token_gets_nothing(self, api):
        assert api["call"]("GET", "/commands", token="wrong")[0] == 401
        assert api["call"]("POST", "/turn", b"x", token=None)[0] == 401

    def test_queued_commands_arrive_in_one_poll(self, api):
        api["queue"].put({"type": "face", "emotion": "happy"})
        api["queue"].put({"type": "speak"})

        status, body, _ = api["call"]("GET", "/commands")

        assert status == 200
        assert api["json"].loads(body)["commands"] == [
            {"type": "face", "emotion": "happy"}, {"type": "speak"}]

    def test_telemetry_and_interrupt_are_accepted(self, api):
        assert api["call"]("POST", "/telemetry", b'{"battery": 87}')[0] == 200
        assert api["state"]["telemetry"] == {"battery": 87}
        assert api["call"]("POST", "/interrupt", b"{}")[0] == 200
        assert api["state"]["interrupts"] == 1

    def test_a_204_says_whether_an_answer_is_still_coming(self, api):
        """Otherwise a client polling for audio cannot tell "not yet" from "the agent chose to
        say nothing", and waits out a timeout for an answer that will never arrive."""
        api["window"].begin()
        assert api["call"]("GET", "/reply")[2]["X-Buddy-Turn"] == "running"

        api["window"].finish()
        assert api["call"]("GET", "/reply")[2]["X-Buddy-Turn"] == "idle"

    def test_polling_before_the_answer_exists_is_204_not_a_crash(self, api):
        """A device that polls early -- or after an interrupt dropped the answer -- must get
        silence, not a 500."""
        assert api["call"]("GET", "/reply")[0] == 204

        api["call"]("POST", "/turn", b"RIFF....WAVEclip", ctype="audio/wav")
        api["window"].interrupt()

        assert api["call"]("GET", "/reply")[0] == 204

    def test_an_interjected_clip_is_fetched_by_id_and_only_once(self, api):
        """`stackchan_say` parks audio here and queues a pointer; the bridge collects it and
        re-serves it from an address the device can actually reach."""
        clip_id = api["clips"].put(b"RIFF....WAVEsaid", 22050)

        status, body, headers = api["call"]("GET", f"/clip/{clip_id}")

        assert (status, body) == (200, b"RIFF....WAVEsaid")
        assert headers["X-Buddy-Rate"] == "22050"
        assert api["call"]("GET", f"/clip/{clip_id}")[0] == 404

    def test_an_oversize_upload_is_refused_without_desyncing_the_connection(self, api):
        """413 and hang up. Answering without reading the body would leave those bytes in
        front of the next request, and the device would get an answer to the wrong call."""
        from stackchan import settings
        too_big = b"RIFF" + b"\0" * settings.DEFAULTS["max_upload_bytes"]

        assert api["call"]("POST", "/turn", too_big, ctype="audio/wav")[0] == 413
        assert api["state"]["turns"] == []

    def test_a_poll_waits_for_a_command_rather_than_spinning(self, api):
        """The firmware's poll is a 25-second blocking GET on its own FreeRTOS task
        (POLL_WAIT_S, config.h:314). Answering instantly spun it at full speed."""
        started = time.monotonic()
        status, body, _ = api["call"]("GET", "/commands?wait=0.3")
        waited = time.monotonic() - started

        assert status == 200 and api["json"].loads(body)["commands"] == []
        assert waited >= 0.3, "the poll came back at once on an empty queue"


class TestTheGateOnAnInboundClip:
    """`heard`: whether anything was actually said, decided before a turn exists.

    The device records on its own wake word, which fires on doors, coughs and the television.
    Each false firing used to become a turn whose transcript core replaced with its own
    sentinel, which the model read out as "nie słyszę" -- a dozen an hour, each also a line in
    the chat.
    """

    def test_a_sentence_passes_and_carries_its_transcript(self):
        from stackchan import heard

        verdict = heard.judge("Co mam dziś?", '"Co mam dziś?"\n[User sent audio: /tmp/x.wav]')
        assert (verdict.action, verdict.transcript) == ("speak", "Co mam dziś?")
        assert verdict.drop is False

    def test_cores_own_silence_sentinel_is_the_thing_dropped(self):
        """The exact note `transcribe_one_clip` returns for an empty transcript. Matching the
        SILENCE note rather than the failure one is the safe direction: an upstream rewording
        costs a spoken "nie słyszę", never a deaf robot."""
        note = ("[The user sent a voice message but it came through empty or inaudible — "
                "speech-to-text returned no words. Do not guess at the content; ask the user "
                "to resend or type it out.]")
        assert heard_judge(None, note).action == "drop"

    def test_a_failed_transcription_still_reaches_the_agent(self):
        """Silence and deafness are opposite situations. A broken transcriber must not make
        the robot quietly ignore everything said to it -- the agent has to be able to say so."""
        note = ("[voice message could not be transcribed automatically; the audio is "
                "available at: /tmp/x.wav]")
        assert heard_judge(None, note).action == "deaf"

    def test_a_transcript_with_no_words_in_it_is_not_speech(self):
        for text in ("...", "???", "   ", "[muzyka]"):
            assert heard_judge(text, "").drop is True, text

    def test_a_configured_hallucination_is_refused_whole(self):
        """`ignore` is for the phrases THIS room's STT invents out of silence, added once they
        have been seen in the log. A full match, so a sentence that merely contains one is
        still heard."""
        cfg = {"ignore": [r"dziękuję(\.|!)?", r"napisy stworzone przez .*"]}
        assert heard_judge("Dziękuję.", "", cfg).drop is True
        assert heard_judge("Napisy stworzone przez społeczność Amara.org", "", cfg).drop is True
        assert heard_judge("Dziękuję, to wszystko na dziś", "", cfg).action == "speak"

    def test_a_broken_pattern_does_not_make_the_robot_deaf(self):
        assert heard_judge("Co mam dziś?", "", {"ignore": ["("]}).action == "speak"

    def test_the_gate_transcribes_once_and_hands_the_text_on(self):
        """The whole point of using core's gate transcriber: the turn that follows reuses this
        transcript instead of running STT a second time."""
        import asyncio

        from stackchan import heard

        calls = []

        async def transcribe(path):
            calls.append(path)
            return "Zapisz mleko", f'"Zapisz mleko"\n[User sent audio: {path}]'

        verdict = asyncio.run(heard.at_the_gate("/tmp/clip.wav", transcribe=transcribe))
        assert calls == ["/tmp/clip.wav"]
        assert verdict.transcript == "Zapisz mleko"

    def test_a_transcriber_that_raises_lets_the_clip_through(self):
        import asyncio

        from stackchan import heard

        async def boom(path):
            raise RuntimeError("whisper is gone")

        assert asyncio.run(heard.at_the_gate("/tmp/clip.wav", transcribe=boom)).action == "deaf"

    def test_switching_the_gate_off_restores_the_old_behaviour(self):
        import asyncio

        from stackchan import heard

        async def transcribe(path):  # pragma: no cover - must not be called
            raise AssertionError("the gate ran with enabled: false")

        verdict = asyncio.run(heard.at_the_gate("/tmp/clip.wav", cfg={"enabled": False},
                                               transcribe=transcribe))
        assert verdict.action == "deaf" and verdict.drop is False


def heard_judge(transcript, note, cfg=None):
    from stackchan import heard

    return heard.judge(transcript, note, cfg)
