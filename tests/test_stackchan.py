"""The Stack-chan platform: what reaches the speaker, and what the device is told.

Fixture-level, no Hermes and no robot. The subject is the half of buddy's bridge that is
NOT voice synthesis -- text sanitation, the turn window, the command queue -- because that
half has no other home once Hermes owns STT and TTS.
"""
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
        w.offer_reply("/tmp/reply.wav")

        w.interrupt()

        assert w.take_reply() is None, "an interrupted reply was still delivered"
        assert w.begin() is True

    def test_a_reply_is_delivered_exactly_once(self):
        """The device fetches it and plays it; a second fetch must not replay the answer."""
        from stackchan import device
        w = device.TurnWindow()
        w.begin()
        w.offer_reply("/tmp/reply.wav")
        w.finish()

        assert w.take_reply() == "/tmp/reply.wav"
        assert w.take_reply() is None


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
        window, queue = device.TurnWindow(), device.CommandQueue()
        reply = tmp_path / "reply.wav"
        reply.write_bytes(b"RIFF....WAVEfake")

        def on_turn(audio: bytes) -> bool:
            if not window.begin():
                return False
            state["turns"].append(audio)
            window.offer_reply(str(reply))
            window.finish()
            return True

        def on_interrupt():
            state["interrupts"] += 1
            window.interrupt()

        cfg = settings._merge(settings.DEFAULTS, {"bind": "127.0.0.1", "port": 0, "token": "t0k"})
        srv = http_api.DeviceAPI(cfg, on_turn=on_turn, on_reply=window.take_reply,
                                 on_commands=queue.drain, on_telemetry=state["telemetry"].update,
                                 on_interrupt=on_interrupt)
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

        yield {"call": call, "state": state, "queue": queue, "json": _json, "reply": reply}
        srv.stop()

    def test_a_clip_is_accepted_and_its_reply_collected_once(self, api):
        status, _, _ = api["call"]("POST", "/turn", b"RIFF....WAVEclip", ctype="audio/wav")
        assert status == 202
        assert api["state"]["turns"] == [b"RIFF....WAVEclip"]

        status, body, headers = api["call"]("GET", "/reply")
        assert status == 200 and body == b"RIFF....WAVEfake"
        assert headers["Content-Type"] == "audio/wav"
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

    def test_a_vanished_reply_file_is_204_not_a_crash(self, api):
        """The audio cache is swept; a device that polls late must get silence, not a 500."""
        api["call"]("POST", "/turn", b"RIFF....WAVEclip", ctype="audio/wav")
        api["reply"].unlink()

        assert api["call"]("GET", "/reply")[0] == 204
