"""Announcements: when the robot may interrupt somebody, and what it says when it does.

Two sides, one feature, and they are tested apart on purpose. The robot's side
(`stackchan.announcer`) decides WHETHER a sentence may be said now -- cooldown, duplicates, a
turn in flight. The plugin's side (`announce.*`) decides WHAT there is to say -- a floor the
agent's claim has to clear, a prompt that stayed unanswered, a hand-off that stopped. Neither
needs Hermes, a socket or a robot: the synthesiser, the clock, the queue and the timer are all
injected.
"""
import json

from announce import decisions as decisions_mod
from announce import lines, runs, settings, work
from stackchan import announcer as announcer_mod
from stackchan import http_api

WAV = (b"RIFF", 16000, 1)


class FakeRobot:
    """The clip store and the command queue, as the adapter hands them over."""

    def __init__(self, busy=False):
        self.clips = {}
        self.queued = []
        self.faces = []
        self.busy = busy

    def offer_clip(self, wav, rate, channels=1):
        clip_id = f"clip{len(self.clips)}"
        self.clips[clip_id] = (wav, rate, channels)
        return clip_id

    def queue_clip(self, clip_id):
        self.queued.append(clip_id)

    def queue_face(self, emotion):
        self.faces.append(emotion)


def build(cfg=None, robot=None, *, now=1000.0, synth=lambda text: (b"RIFF", 16000, 1), spawn=None):
    robot = robot or FakeRobot()
    clock = {"t": now}
    announcer = announcer_mod.Announcer(
        cfg or {}, offer_clip=robot.offer_clip, queue_clip=robot.queue_clip,
        queue_face=robot.queue_face, is_busy=lambda: robot.busy, synth=synth,
        clock=lambda: clock["t"], sleep=lambda s: clock.__setitem__("t", clock["t"] + s),
        spawn=spawn or (lambda fn: fn()))
    return announcer, robot, clock


class TestWhenTheRobotMaySpeak:
    """`announcer.Announcer`. Every refusal names itself, because a trigger that is told
    'cooldown' has learned something and a trigger told nothing keeps firing."""

    def test_a_line_is_synthesised_parked_and_queued(self):
        announcer, robot, _ = build()
        answer = announcer.submit("Zadanie skończone.", kind="work_done")
        assert answer["spoken"] is True
        assert robot.queued == ["clip0"]
        assert robot.clips["clip0"] == WAV

    def test_the_same_key_is_never_announced_twice(self):
        """An approval announced, answered and re-opened by a retry is ONE prompt to the
        person in the room."""
        announcer, robot, _ = build({"cooldown_s": 0})
        first = announcer.submit("Czekam na zgodę.", key="decision:abc")
        second = announcer.submit("Czekam na zgodę.", key="decision:abc")
        assert first["spoken"] is True
        assert (second["spoken"], second["reason"]) == (False, "already announced")
        assert robot.queued == ["clip0"]

    def test_a_second_line_inside_the_cooldown_is_refused_with_the_wait(self):
        announcer, robot, clock = build({"cooldown_s": 45})
        announcer.submit("Pierwsza.")
        clock["t"] += 10
        answer = announcer.submit("Druga.")
        assert answer["reason"] == "cooldown" and answer["wait_s"] == 35.0
        assert robot.queued == ["clip0"]

    def test_the_cooldown_lets_go_once_it_has_passed(self):
        announcer, robot, clock = build({"cooldown_s": 45})
        announcer.submit("Pierwsza.")
        clock["t"] += 46
        assert announcer.submit("Druga.")["spoken"] is True
        assert robot.queued == ["clip0", "clip1"]

    def test_a_dedupe_key_is_forgotten_after_its_ttl(self):
        """So a run id reused by a later session is not swallowed by the memory of the first."""
        announcer, _, clock = build({"cooldown_s": 0, "dedupe_ttl_s": 900})
        announcer.submit("Raz.", key="run:deadbeef")
        clock["t"] += 901
        assert announcer.submit("Dwa.", key="run:deadbeef")["spoken"] is True

    def test_silence_and_an_empty_slot_say_nothing(self):
        """A template with an empty slot is a bug worth seeing in the answer rather than
        hearing in the room, and `cisza` is the stack's word for saying nothing."""
        announcer, robot, _ = build()
        for text in ("", "   ", "cisza"):
            answer = announcer.submit(text)
            assert answer["spoken"] is False, text
            assert answer["reason"] == "nie zostało nic do powiedzenia", text
        assert robot.queued == []

    def test_a_paragraph_is_truncated_rather_than_refused(self):
        announcer, robot, _ = build({"max_chars": 20})
        answer = announcer.submit("A" * 200)
        assert answer["spoken"] is True and len(answer["text"]) == 20

    def test_an_expression_tag_reaches_the_face_and_not_the_speaker(self):
        """Small models write stage directions; honouring the tag costs one regex, and letting
        it through costs a robot reading `[happy]` out loud."""
        announcer, robot, _ = build()
        answer = announcer.submit("[happy] Gotowe.")
        assert answer["text"] == "Gotowe."
        assert robot.faces == ["happy"] and robot.queued == ["clip0"]

    def test_a_turn_in_flight_defers_instead_of_speaking_over_it(self):
        """Hermes may be answering somebody out loud through this same speaker."""
        held = []
        announcer, robot, clock = build({"defer_s": 30}, FakeRobot(busy=True),
                                        spawn=held.append)
        answer = announcer.submit("Skończyłem.")
        assert answer == {"spoken": True, "deferred": True, "text": "Skończyłem.", "kind": ""}
        assert robot.queued == []            # nothing yet: the turn is still running
        robot.busy = False
        held[0]()                            # the waiter, run as its thread would
        assert robot.queued == ["clip0"]

    def test_a_turn_that_outlasts_the_wait_is_spoken_over(self):
        """News nobody hears is worse than news that arrives in a gap. A turn can hold the
        window for its whole `turn_ttl_s`, so the wait has an end."""
        held = []
        announcer, robot, clock = build({"defer_s": 5}, FakeRobot(busy=True), spawn=held.append)
        announcer.submit("Skończyłem.")
        held[0]()                            # busy throughout; the fake sleep advances the clock
        assert robot.queued == ["clip0"]

    def test_a_speech_engine_that_is_down_is_an_answer_not_a_crash(self):
        announcer, robot, _ = build(synth=lambda text: (b"", 0, 0))
        answer = announcer.submit("Gotowe.")
        assert answer["spoken"] is False and "synteza" in answer["reason"]
        assert robot.queued == []

    def test_a_synthesiser_that_raises_is_still_an_answer(self):
        """This runs on the HTTP thread of the platform the robot talks to; an exception here
        would be a 500 at a trigger that has no way to retry."""
        def boom(text):
            raise RuntimeError("piper is gone")

        announcer, _, _ = build(synth=boom)
        assert announcer.submit("Gotowe.") == {"spoken": False, "reason": "announcement failed"}

    def test_switching_announcements_off_is_honoured(self):
        announcer, robot, _ = build({"enabled": False})
        assert announcer.submit("Gotowe.")["spoken"] is False
        assert robot.queued == []


class TestTheSocketThatWasNotWired:
    """`POST /announce` exists whether or not an adapter gave it a handler, and says which."""

    def test_an_unwired_announce_says_so_rather_than_claiming_success(self):
        api = http_api.DeviceAPI(
            {"bind": "127.0.0.1", "port": 0, "max_upload_bytes": 1000, "token": ""},
            on_turn=lambda audio: True, on_reply=lambda: None, on_commands=lambda: [],
            on_telemetry=lambda data: None, on_interrupt=lambda: None)
        assert api._hooks["announce"]({"text": "cokolwiek"}) == {
            "spoken": False, "reason": "announcements are not wired"}


class TestWhatIsSaid:
    """`lines`. Polish, one sentence, and no identifiers: a run id read out loud is twelve
    letters of noise to somebody who will look at the screen anyway."""

    def test_each_kind_of_prompt_says_what_sort_of_answer_is_wanted(self):
        assert lines.decision("approval") == "Czekam na twoją zgodę."
        assert "pytanie" in lines.decision("clarify")
        assert "hasła" in lines.decision("sudo")

    def test_a_kind_the_hooks_grew_later_is_still_announced(self):
        """A prompt nobody is told about is the failure this trigger exists to prevent."""
        assert lines.decision("something-new") == lines.DECISION_FALLBACK

    def test_a_finished_run_is_named_by_its_ticket(self):
        said = lines.run_finished("cokolwiek", "docs/issues/graft/03-route-wires-projects.md")
        assert said == "Claude skończył pracę nad 03 route wires projects."

    def test_a_run_with_no_ticket_is_named_by_the_first_words_of_the_brief(self):
        said = lines.run_finished("Przepisz parser dat na nowy format. Potem dodaj testy.")
        assert said == "Claude skończył pracę nad Przepisz parser dat na nowy format."

    def test_a_run_that_ended_badly_says_so(self):
        """It decides what the person does next: read the diff, or read the failure."""
        assert lines.run_finished("", ok=False) == "Claude przerwał pracę."

    def test_an_agents_paragraph_is_cut_at_the_first_sentence(self):
        assert lines.one_sentence("Gotowe. A teraz dlugie wyjasnienie.") == "Gotowe."


class TestADecisionNobodyAnswered:
    """`decisions`. The delay is the feature: what survives it is a prompt sitting unnoticed."""

    def setup_method(self):
        self.said = []
        self.timers = []

    def speak(self, text, *, kind="", key=""):
        self.said.append((text, kind, key))
        return {"spoken": True}

    def timer(self, delay, fire):
        handle = _Handle(delay, fire)
        self.timers.append(handle)
        return handle

    def build(self, **over):
        cfg = {"skip_platforms": ["buddy"],
               "decisions": {"enabled": True, "delay_s": 20,
                             "kinds": ["approval", "clarify", "sudo", "elicitation"], **over}}
        return decisions_mod.Decisions(cfg, self.speak, timer=self.timer)

    def test_a_prompt_left_unanswered_is_announced_after_the_delay(self):
        pending = self.build()
        pending.requested(kind="approval", request_id="r1", platform="cli")
        assert self.said == [] and self.timers[0].delay == 20
        self.timers[0].fire()
        assert self.said == [("Czekam na twoją zgodę.", "decision:approval", "decision:r1")]

    def test_a_prompt_answered_inside_the_delay_is_never_spoken(self):
        """Most approvals: somebody was already looking at the screen."""
        pending = self.build()
        pending.requested(kind="approval", request_id="r1", platform="cli")
        pending.resolved(request_id="r1", outcome="approved")
        assert self.timers[0].cancelled is True
        self.timers[0].fire()                  # a timer that fired on the way to being cancelled
        assert self.said == []

    def test_the_robots_own_session_is_left_alone(self):
        """The gateway draws the prompt on the platform the session belongs to, and for
        `buddy` that means it is already going out through this same speaker."""
        pending = self.build()
        pending.requested(kind="approval", request_id="r1", platform="buddy")
        assert self.timers == []

    def test_a_kind_outside_the_configured_list_is_ignored(self):
        pending = self.build(kinds=["approval"])
        pending.requested(kind="clarify", request_id="r1", platform="cli")
        assert self.timers == []

    def test_an_unload_cancels_what_was_still_pending(self):
        pending = self.build()
        pending.requested(kind="clarify", request_id="r1", platform="cli")
        pending.cancel_all()
        assert self.timers[0].cancelled is True

    def test_a_hook_payload_it_cannot_read_never_reaches_the_prompt(self):
        """Observers are fail-open by contract: a broken one must not take a human prompt
        down with it."""
        pending = self.build()
        pending.requested()                     # no request_id, no kind
        assert self.timers == [] and self.said == []


class _Handle:
    def __init__(self, delay, fire):
        self.delay, self._fire, self.cancelled = delay, fire, False

    def cancel(self):
        self.cancelled = True

    def fire(self):
        self._fire()


class TestTheFloorUnderAFinishedTask:
    """`work`. 'Is it done' is the model's claim; 'was it long' is measured here."""

    def setup_method(self):
        self.said = []
        self.now = {"t": 0.0}

    def speak(self, text, *, kind="", key=""):
        self.said.append((text, kind))
        return {"spoken": True}

    def build(self, **over):
        cfg = {"work": {"enabled": True, "floor_s": 600, "floor_tools": 25, **over}}
        return work.Work(cfg, self.speak, clock=lambda: self.now["t"])

    def grind(self, subject, *, seconds, tools, session="s1"):
        for _ in range(tools):
            subject.counted(tool_name="terminal", session_id=session)
        self.now["t"] += seconds

    def test_a_long_busy_stretch_is_announced_in_the_agents_own_words(self):
        subject = self.build()
        self.grind(subject, seconds=900, tools=40)
        answer = json.loads(subject.announce({"text": "Skończyłem przepisywanie parsera."},
                                             session_id="s1"))
        assert answer["spoken"] is True
        assert self.said == [("Skończyłem przepisywanie parsera.", "work_done")]

    def test_a_short_task_is_refused_and_told_what_the_floor_is(self):
        """A figurine that comments on every two-minute edit gets unplugged."""
        subject = self.build()
        self.grind(subject, seconds=120, tools=40)
        answer = json.loads(subject.announce({"text": "Poprawiłem literówkę."},
                                             session_id="s1"))
        assert answer["spoken"] is False
        assert answer["measured"] == {"seconds": 120.0, "tools": 40}
        assert answer["floor"] == {"seconds": 600.0, "tools": 25}
        assert self.said == []

    def test_a_long_wait_with_barely_any_tools_is_a_model_thinking_not_a_task(self):
        subject = self.build()
        self.grind(subject, seconds=3600, tools=3)
        assert json.loads(subject.announce({"text": "Gotowe."}, session_id="s1"))["spoken"] is False

    def test_the_stretch_restarts_after_something_was_announced(self):
        """The next piece of work has to cross the floor on its own."""
        subject = self.build()
        self.grind(subject, seconds=900, tools=40)
        subject.announce({"text": "Pierwsze zrobione."}, session_id="s1")
        self.grind(subject, seconds=60, tools=2)
        assert json.loads(subject.announce({"text": "Drugie."}, session_id="s1"))["spoken"] is False
        assert len(self.said) == 1

    def test_each_session_is_measured_on_its_own(self):
        subject = self.build()
        self.grind(subject, seconds=900, tools=40, session="s1")
        assert json.loads(subject.announce({"text": "Gotowe."}, session_id="s2"))["spoken"] is False

    def test_a_session_that_ended_is_forgotten(self):
        subject = self.build()
        self.grind(subject, seconds=900, tools=40)
        subject.forget(session_id="s1")
        assert subject.measured("s1") == {"seconds": 0.0, "tools": 0}

    def test_an_empty_sentence_is_refused_before_the_floor_is_consulted(self):
        subject = self.build()
        assert json.loads(subject.announce({"text": "  "}, session_id="s1"))["spoken"] is False
        assert self.said == []


class TestAHandOffThatStopped:
    """`runs`. Nothing fires when a detached Claude Code run ends, so this reads the files."""

    def setup_method(self):
        self.said = []

    def speak(self, text, *, kind="", key=""):
        self.said.append((text, kind, key))
        return {"spoken": True}

    def build(self, tmp_path, *, now=10_000.0, **over):
        self.runs_dir = tmp_path / "runs"
        self.runs_dir.mkdir()
        self.claims = tmp_path / "announced"
        cfg = {"runs": {"enabled": True, "poll_s": 20, "stale_s": 3600, **over}}
        return runs.Watcher(cfg, self.speak, runs_dir=self.runs_dir,
                            claims_dir=self.claims, clock=lambda: now)

    def record(self, run_id, *, finished=None, collected=False, brief="Zrób to", ticket=None,
               age_s=0.0, now=10_000.0):
        path = self.runs_dir / f"{run_id}.json"
        path.write_text(json.dumps({"id": run_id, "pid": 1, "workdir": "/tmp", "brief": brief,
                                    "ticket": ticket, "started_at": 1.0, "max_turns": 60,
                                    "collected": collected}))
        if finished is not None:
            transcript = self.runs_dir / f"{run_id}.jsonl"
            transcript.write_text(
                json.dumps({"type": "assistant", "message": {"content": []}}) + "\n"
                + json.dumps({"type": "result", "is_error": not finished,
                              "result": "zrobione"}) + "\n")
        if age_s:
            stamp = now - age_s
            import os
            os.utime(path, (stamp, stamp))
        return path

    def test_a_run_whose_transcript_ends_in_a_result_is_announced_once(self, tmp_path):
        watcher = self.build(tmp_path)
        self.record("abc123", finished=True, ticket="docs/issues/ledger/01-record-outcomes.md")
        assert watcher.tick() == ["abc123"]
        assert self.said == [("Claude skończył pracę nad 01 record outcomes.",
                              "claude_run", "run:abc123")]
        assert watcher.tick() == []            # the claim file is the memory
        assert len(self.said) == 1

    def test_a_run_still_working_is_left_alone(self, tmp_path):
        """No result envelope: the run has not finished, whatever its pid says -- and the pid
        is exactly what this must not read (a reaped child is a zombie that answers kill 0)."""
        watcher = self.build(tmp_path)
        self.record("working", finished=None)
        assert watcher.tick() == [] and self.said == []

    def test_a_failed_run_is_announced_as_a_failure(self, tmp_path):
        watcher = self.build(tmp_path)
        self.record("bad", finished=False, brief="Przepisz parser")
        watcher.tick()
        assert self.said[0][0] == "Claude przerwał pracę nad Przepisz parser."

    def test_a_run_the_agent_already_collected_is_old_news(self, tmp_path):
        watcher = self.build(tmp_path)
        self.record("seen", finished=True, collected=True)
        assert watcher.tick() == [] and self.said == []
        assert (self.claims / "seen").exists()      # claimed, so it is not read again

    def test_a_run_that_finished_long_ago_is_claimed_in_silence(self, tmp_path):
        """Enabling this plugin, or a gateway that was down all afternoon, must not walk into
        the room and recite history."""
        watcher = self.build(tmp_path)
        self.record("ancient", finished=True, age_s=7200)
        assert watcher.tick() == [] and self.said == []
        assert (self.claims / "ancient").exists()

    def test_a_claim_another_process_already_took_is_not_announced_again(self, tmp_path):
        """The plugin loads in every process that uses the profile; a TUI session is one."""
        watcher = self.build(tmp_path)
        self.record("shared", finished=True)
        self.claims.mkdir(parents=True, exist_ok=True)
        (self.claims / "shared").write_text("")
        assert watcher.tick() == [] and self.said == []

    def test_a_record_that_does_not_parse_does_not_stop_the_pass(self, tmp_path):
        watcher = self.build(tmp_path)
        (self.runs_dir / "broken.json").write_text("{not json")
        self.record("good", finished=True)
        assert watcher.tick() == ["good"]

    def test_a_runs_directory_that_does_not_exist_yet_is_the_normal_first_state(self, tmp_path):
        cfg = {"runs": {"enabled": True}}
        watcher = runs.Watcher(cfg, self.speak, runs_dir=tmp_path / "nope",
                               claims_dir=tmp_path / "claims")
        assert watcher.tick() == []


class TestSettings:
    def test_the_defaults_name_the_platforms_own_socket(self):
        """Not the bridge on 8700: that endpoint takes a finished WAV, bypasses the turn
        window, and is the operator's diagnostic way in."""
        assert settings.DEFAULTS["url"] == "http://127.0.0.1:8701/announce"

    def test_the_robots_own_platform_is_skipped_by_default(self):
        assert settings.DEFAULTS["skip_platforms"] == ["buddy"]

    def test_a_missing_file_is_not_an_error(self, tmp_path):
        assert settings.load(tmp_path / "absent.yaml") == settings.DEFAULTS

    def test_a_file_overrides_one_key_without_dropping_its_neighbours(self, tmp_path):
        path = tmp_path / "announce.yaml"
        path.write_text("work:\n  floor_s: 60\n")
        cfg = settings.load(path)
        assert cfg["work"]["floor_s"] == 60
        assert cfg["work"]["floor_tools"] == settings.DEFAULTS["work"]["floor_tools"]

    def test_the_runs_directory_follows_escalates_state_dir_by_default(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HERMES_HOME", str(tmp_path))
        assert settings.runs_dir({}) == tmp_path / "escalation" / "runs"
        assert settings.runs_dir({"runs": {"runs_dir": "/srv/elsewhere"}}).as_posix() == "/srv/elsewhere"


class TestTheWireBetweenThem:
    """The plugin's client against the platform's real handler, over a real socket.

    Everything above tests one side with the other faked, which is where the wiring bugs hide:
    a path that is not routed, a token that does not match, a refusal that arrives as an HTTP
    error instead of an answer. This starts the actual `DeviceAPI` on an ephemeral port and
    speaks to it with the actual `client.speaker`, so the only thing not exercised is the
    gateway that would own it.
    """

    def serve(self, robot, *, token=""):
        from announce import client

        announcer = announcer_mod.Announcer(
            {"cooldown_s": 0}, offer_clip=robot.offer_clip, queue_clip=robot.queue_clip,
            queue_face=robot.queue_face, is_busy=lambda: robot.busy,
            synth=lambda text: (b"RIFF", 16000, 1))
        api = http_api.DeviceAPI(
            {"bind": "127.0.0.1", "port": 0, "max_upload_bytes": 100_000, "token": token},
            on_turn=lambda audio: True, on_reply=lambda: None, on_commands=lambda: [],
            on_telemetry=lambda data: None, on_interrupt=lambda: None,
            on_announce=lambda payload: announcer.submit(
                str(payload.get("text") or ""), kind=str(payload.get("kind") or ""),
                key=str(payload.get("key") or "")))
        api.start()
        port = api._server.server_address[1]
        return api, client.speaker({"url": f"http://127.0.0.1:{port}/announce",
                                    "token": token, "timeout_s": 5})

    def test_a_line_crosses_the_socket_and_reaches_the_speaker(self):
        robot = FakeRobot()
        api, speak = self.serve(robot)
        try:
            answer = speak("Skończyłem przepisywanie parsera.", kind="work_done", key="k1")
        finally:
            api.stop()
        assert answer["spoken"] is True
        assert robot.queued == ["clip0"]

    def test_a_refusal_comes_back_as_an_answer_rather_than_an_http_error(self):
        """The caller is a trigger with no retry loop: 'cooldown' is the policy working, and
        a 4xx would be logged as this plugin being broken."""
        robot = FakeRobot()
        api, speak = self.serve(robot)
        try:
            speak("Raz.", key="same")
            answer = speak("Raz.", key="same")
        finally:
            api.stop()
        assert answer == {"spoken": False, "reason": "already announced", "key": "same"}

    def test_a_token_that_does_not_match_is_an_answer_too(self):
        """The one predictable misconfiguration: announce.yaml and stackchan.yaml disagree."""
        from announce import client

        robot = FakeRobot()
        api, _ = self.serve(robot, token="shibboleth")
        port = api._server.server_address[1]
        wrong = client.speaker({"url": f"http://127.0.0.1:{port}/announce",
                                "token": "guess", "timeout_s": 5})
        try:
            answer = wrong("Gotowe.")
        finally:
            api.stop()
        assert answer["spoken"] is False and "401" in answer["reason"]
        assert robot.queued == []

    def test_a_robot_whose_brain_is_not_running_is_an_ordinary_answer(self):
        """The gateway restarts, the platform is not enabled, the port moved: all normal, and
        none of them may reach the hook that triggered the announcement."""
        from announce import client

        speak = client.speaker({"url": "http://127.0.0.1:1/announce", "timeout_s": 0.5})
        assert speak("Gotowe.")["spoken"] is False


class TestAnAnswerNobodyIsWaitingFor:
    """`cards`. A card outlives the turn that asked for it: `kanban_await` gives up after at
    most 380 s and marks the card, and the answer then sits on a board nobody is looking at."""

    def setup_method(self):
        self.said = []

    def speak(self, text, *, kind="", key=""):
        self.said.append((text, kind, key))
        return {"spoken": True}

    def build(self, tmp_path, board, details=None, **over):
        from announce import cards as cards_mod

        self.claims = tmp_path / "cards"
        cfg = {"cards": {"enabled": True, "board": "personal", "title_prefix": "await:", **over}}
        return cards_mod.Cards(cfg, self.speak, claims_dir=self.claims,
                               read_board=lambda: board,
                               read_card=lambda card_id: (details or {}).get(card_id, {}))

    def test_a_finished_card_nobody_waited_for_is_read_out_once(self, tmp_path):
        board = [{"id": "t1", "title": "await: claude: przepisz parser", "status": "done"}]
        details = {"t1": {"runs": [{"summary": "Dwa maile od Tandemu, oba o fakturach."}]}}
        watcher = self.build(tmp_path, board, details)
        assert watcher.tick() == ["t1"]
        assert self.said == [("Dwa maile od Tandemu, oba o fakturach.", "card", "card:t1")]
        assert watcher.tick() == [] and len(self.said) == 1     # the claim is the memory

    def test_the_last_run_is_the_one_that_answers(self, tmp_path):
        """A card can be retried; the summary that matters is the one from the run that
        finished it, not the first attempt's."""
        board = [{"id": "t1", "title": "await: claude: pytanie", "status": "done"}]
        details = {"t1": {"runs": [{"summary": "pierwsze podejście"}, {"summary": "ostatnie"}]}}
        self.build(tmp_path, board, details).tick()
        assert self.said[0][0] == "ostatnie"

    def test_a_worker_that_used_the_legacy_field_is_still_heard(self, tmp_path):
        """`kanban_complete` takes `summary` (which lands on the RUN) and `result` (which lands
        on the TASK). A worker using either should reach the room."""
        board = [{"id": "t1", "title": "await: claude: pytanie", "status": "done", "result": "gotowe"}]
        self.build(tmp_path, board, {"t1": {}}).tick()
        assert self.said[0][0] == "gotowe"

    def test_a_card_somebody_waited_out_is_not_announced(self, tmp_path):
        """An unmarked card is one the asking turn waited through to the end — the
        conversation already reported it, and saying it twice is the chatter this plugin
        exists to avoid."""
        board = [{"id": "t1", "title": "claude: sprawdź testy", "status": "done"}]
        details = {"t1": {"runs": [{"summary": "dopisane"}]}}
        assert self.build(tmp_path, board, details).tick() == []
        assert self.said == []

    def test_a_card_still_running_waits(self, tmp_path):
        board = [{"id": "t1", "title": "await: claude: pytanie", "status": "running"}]
        assert self.build(tmp_path, board, {"t1": {}}).tick() == []

    def test_a_card_that_finished_with_no_words_is_claimed_in_silence(self, tmp_path):
        """"Gotowe" with nothing in it sends somebody to a screen for nothing — and the next
        pass would reach the same conclusion, so it is claimed rather than re-read."""
        board = [{"id": "t1", "title": "await: claude: pytanie", "status": "done"}]
        watcher = self.build(tmp_path, board, {"t1": {"runs": [{"summary": "   "}]}})
        assert watcher.tick() == [] and self.said == []
        assert (self.claims / "t1").exists()

    def test_an_essay_is_truncated_rather_than_refused(self, tmp_path):
        board = [{"id": "t1", "title": "await: claude: pytanie", "status": "done"}]
        details = {"t1": {"runs": [{"summary": "x" * 400}]}}
        self.build(tmp_path, board, details, max_chars=50).tick()
        assert len(self.said[0][0]) == 50

    def test_a_board_that_cannot_be_read_is_not_an_error(self, tmp_path):
        """The gateway restarts, the board does not exist yet, the CLI is mid-upgrade."""
        from announce import cards as cards_mod

        def boom():
            raise OSError("no board")

        watcher = cards_mod.Cards({}, self.speak, claims_dir=tmp_path / "cards",
                                  read_board=boom, read_card=lambda _id: {})
        assert watcher.tick() == [] and self.said == []
