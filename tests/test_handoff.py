"""The door the user opens: claude_task / claude_status / claude_stop.

Every test here runs a real subprocess -- a fake `claude` that emits a real stream-json
transcript -- because the thing under test is precisely the not-waiting: a handle back
while the process is still going, progress read off the transcript, and the outcome
collected later, possibly by a different Handoff instance standing in for a later session.
A mocked launcher would test none of that.
"""
import json
import os
import stat
import time

import pytest

from escalate import background, handoff, lockout, log, runlock, settings

# Emits the transcript shape `--output-format stream-json` produces: one JSON object per
# line, the last one the `result` envelope that runner.parse's reverse scan reads. Two
# assistant turns come out BEFORE any sleeping, so a slow run has progress to report.
FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys, time
mode = os.environ.get("FAKE_CLAUDE_MODE", "ok")
open(os.environ["FAKE_CLAUDE_LOG"], "a").write(json.dumps({
    "argv": sys.argv[1:], "cwd": os.getcwd(), "pid": os.getpid(),
    "env": {k: os.environ.get(k) for k in
            ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
             "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CONFIG_DIR", "HOME")},
}) + "\\n")

def emit(obj):
    print(json.dumps(obj), flush=True)

emit({"type": "system", "subtype": "init", "session_id": "sess-bg"})
emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read"}]}})
emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit"}]}})
if mode == "slow":
    time.sleep(float(os.environ.get("FAKE_SLEEP", "60")))
if mode == "limit":
    emit({"type": "result", "is_error": True,
          "result": "Weekly limit reached, resets at 9:00am (Europe/Warsaw)"})
    sys.exit(1)
if mode == "error":
    emit({"type": "result", "is_error": True, "result": "could not do it"})
    sys.exit(1)
emit({"type": "result", "is_error": False, "result": "done", "total_cost_usd": 0.42,
      "num_turns": 7, "session_id": "sess-bg"})
"""


@pytest.fixture
def world(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("TRISMEGISTOS_ESCALATE_CONFIG", str(home / "absent.yaml"))
    fake = tmp_path / "fake-claude"
    fake.write_text(FAKE_CLAUDE)
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    runlog = tmp_path / "claude.log"
    monkeypatch.setenv("FAKE_CLAUDE_LOG", str(runlog))

    projects = tmp_path / "projects"
    repo = projects / "app"
    (repo / "docs/issues" / "f").mkdir(parents=True)
    ticket = repo / "docs/issues" / "f" / "01-do-the-thing.md"
    ticket.write_text("# 01: Do the thing\n\nStatus: ready-for-agent\n")

    cfg = settings._merge(settings.DEFAULTS, {"bin": str(fake), "workdir_roots": [str(projects)]})
    monkeypatch.setattr(settings, "load", lambda path=None: cfg)
    yield {"cfg": cfg, "repo": repo, "ticket": ticket, "projects": projects,
           "runlog": runlog, "home": home}
    # A test that leaves a slow fake running would leak a process into the next one.
    for run in background.listing():
        background.stop(run)


def runs(world):
    return [json.loads(l) for l in world["runlog"].read_text().splitlines()] \
        if world["runlog"].exists() else []


def lines(world):
    p = world["home"] / "escalation" / "decisions.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def door(world, *, approve=True, mode="auto"):
    gate = {"allowed": approve, "reason": "test"}
    return handoff.Handoff(approver=lambda *a, **k: gate, mode_of=lambda kwargs: mode)


def hand_over(door_, world, **over):
    args = {"brief": "Make the widget flush. Acceptance: pytest tests/test_widget.py -q",
            "workdir": str(world["repo"])}
    args.update(over)
    return json.loads(door_.task(args, session_id="s1"))


def poll(door_, run=None):
    return json.loads(door_.status({"run": run} if run else {}, session_id="s1"))


def until(predicate, timeout=20.0):
    """The fake is a real process: its exit is observed, not assumed."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


# -- the billing guard, first because it is the one that costs money ------------------

def test_the_auth_vars_are_stripped_and_the_login_survives(world, monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
                "CLAUDE_CODE_OAUTH_TOKEN"):
        monkeypatch.setenv(var, "leaked")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "/home/u/.claude")
    out = hand_over(door(world), world)
    assert out["status"] == "running"
    assert until(lambda: runs(world)), "the fake was never started"
    env = runs(world)[0]["env"]
    assert all(env[v] is None for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
                                       "ANTHROPIC_BASE_URL", "CLAUDE_CODE_OAUTH_TOKEN")), \
        "a leaked key means metered billing, not the Max plan"
    assert env["CLAUDE_CONFIG_DIR"] == "/home/u/.claude" and env["HOME"]


# -- nothing launches without a human yes --------------------------------------------

def test_a_refusal_launches_nothing_and_logs_one_line(world):
    out = hand_over(door(world, approve=False), world)
    assert out["status"] == "refused"
    assert runs(world) == [] and background.listing() == []
    assert [l["decision"] for l in lines(world)] == ["refused"]
    assert runlock.holder() is None, "a refusal must not leave the rung locked"


def test_a_broken_gate_is_a_refusal_not_a_hand_off(world):
    def explode(*a, **k):
        raise RuntimeError("gate is down")
    out = json.loads(handoff.Handoff(approver=explode, mode_of=lambda k: "auto").task(
        {"brief": "do it", "workdir": str(world["repo"])}, session_id="s1"))
    assert out["status"] == "refused" and runs(world) == []
    assert "gate is down" in out["gate"]["reason"]


def test_no_interactive_user_is_recorded_as_blocked(world):
    gate = {"allowed": False, "reason": "no interactive user/gateway present; BLOCKED (fail-closed)"}
    out = json.loads(handoff.Handoff(approver=lambda *a, **k: gate,
                                     mode_of=lambda k: "auto").task(
        {"brief": "do it", "workdir": str(world["repo"])}, session_id="s1"))
    assert out["status"] == "refused"
    assert [l["decision"] for l in lines(world)] == ["blocked_no_human"]


def test_the_prompt_shows_where_and_what_is_handed_over(world):
    seen = {}

    def approve(tool_name, reason, rule_key):
        seen.update(tool=tool_name, reason=reason, key=rule_key)
        return {"allowed": False}
    hand_over(handoff.Handoff(approver=approve, mode_of=lambda k: "auto"), world,
              brief="Rewrite the parser so it keeps comments")
    assert str(world["repo"]) in seen["reason"]
    assert "Rewrite the parser so it keeps comments" in seen["reason"], \
        "consent to hand work over is consent to this work, so the brief has to be in the prompt"
    assert "unsandboxed" in seen["reason"]
    # Per workdir, so one [a]lways cannot authorise hand-offs into every project at once.
    assert seen["key"] == f"claude_task:{world['repo']}"


# -- the handle comes back before the work is done ------------------------------------

def test_the_call_returns_while_the_run_is_still_going(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "slow")
    monkeypatch.setenv("FAKE_SLEEP", "60")
    started = time.monotonic()
    out = hand_over(door(world), world)
    assert time.monotonic() - started < 10, "the whole point is that it does not wait"
    assert out["status"] == "running" and out["run"] and out["pid"]
    run = background.read(out["run"])
    assert run is not None and run.alive


def test_progress_is_read_off_the_transcript_while_it_runs(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "slow")
    monkeypatch.setenv("FAKE_SLEEP", "60")
    d = door(world)
    out = hand_over(d, world)
    assert until(lambda: poll(d, out["run"]).get("turns") == 2)
    seen = poll(d, out["run"])
    assert seen["status"] == "running" and seen["last_tool"] == "Edit"
    assert seen["elapsed_s"] >= 0 and seen["pid"] == out["pid"]


def test_the_run_lock_holds_the_claude_pid_not_hermes(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "slow")
    monkeypatch.setenv("FAKE_SLEEP", "60")
    out = hand_over(door(world), world)
    held = runlock.holder()
    assert held is not None and held.pid == out["pid"] != os.getpid(), \
        "a lock holding Hermes' pid would read as held for as long as Hermes lives"


# -- collecting the outcome ----------------------------------------------------------

def test_the_outcome_is_collected_and_reported(world):
    d = door(world)
    out = hand_over(d, world)
    assert until(lambda: poll(d, out["run"])["status"] == "finished")
    done = poll(d, out["run"])
    assert done["ok"] is True
    assert done["run_result"]["result"] == "done" and done["run_result"]["cost"] == 0.42
    assert done["run_result"]["turns"] == 7 and done["run_result"]["session_id"] == "sess-bg"
    assert "acceptance command yourself" in done["next"]


def test_launched_and_ran_are_two_lines_joined_by_the_run_id(world):
    d = door(world)
    out = hand_over(d, world)
    assert until(lambda: poll(d, out["run"])["status"] == "finished")
    decisions = [(l["decision"], l.get("run")) for l in lines(world)]
    assert decisions == [("launched", out["run"]), ("ran", out["run"])]
    assert all(l.get("door") for l in lines(world)), "a reader must be able to tell which door"


def test_polling_a_collected_run_does_not_write_a_second_outcome(world):
    d = door(world)
    out = hand_over(d, world)
    assert until(lambda: poll(d, out["run"])["status"] == "finished")
    for _ in range(3):
        assert poll(d, out["run"])["status"] == "finished"
    assert [l["decision"] for l in lines(world)] == ["launched", "ran"]


def test_a_later_session_collects_a_run_it_did_not_start(world):
    out = hand_over(door(world), world)
    assert until(lambda: not background.read(out["run"]).alive)
    # A fresh Handoff with no memory of the launch: everything it needs is the record.
    done = poll(door(world), out["run"])
    assert done["status"] == "finished" and done["ok"] is True


def test_collecting_frees_the_rung(world):
    d = door(world)
    out = hand_over(d, world)
    assert until(lambda: poll(d, out["run"])["status"] == "finished")
    assert runlock.holder() is None
    assert hand_over(d, world)["status"] == "running", "the next hand-off must not be blocked"


def test_a_failing_run_is_reported_as_not_ok(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "error")
    d = door(world)
    out = hand_over(d, world)
    assert until(lambda: poll(d, out["run"])["status"] == "finished")
    done = poll(d, out["run"])
    assert done["ok"] is False and "could not do it" in done["run_result"]["result"]


def test_a_limit_hit_writes_the_lockout_and_the_next_hand_off_refuses(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "limit")
    d = door(world)
    out = hand_over(d, world)
    assert until(lambda: poll(d, out["run"])["status"] == "finished")
    done = poll(d, out["run"])
    assert done["limit_hit"] is True and done["until"]
    assert lockout.read() is not None
    refused = hand_over(d, world)
    assert refused["status"] == "locked_out" and refused["until"]


# -- the refusals ---------------------------------------------------------------------

def test_a_brief_is_required(world):
    out = hand_over(door(world), world, brief="   ")
    assert "brief is required" in out["error"] and runs(world) == []


def test_a_workdir_outside_the_roots_is_refused(world, tmp_path):
    out = hand_over(door(world), world, workdir=str(tmp_path))
    assert "outside the allowed roots" in out["error"] and runs(world) == []


def test_a_ticket_outside_the_workdir_is_refused(world, tmp_path):
    other = world["projects"] / "other"
    other.mkdir()
    stray = other / "ticket.md"
    stray.write_text("# elsewhere\n")
    out = hand_over(door(world), world, ticket=str(stray))
    assert "outside the workdir" in out["error"] and runs(world) == []


def test_mode_local_refuses_without_launching(world):
    out = hand_over(door(world, mode="local"), world)
    assert out["status"] == "refused" and runs(world) == []
    assert [l["decision"] for l in lines(world)] == ["disabled_mode"]
    assert "escalation_mode" in out["next"], "the refusal has to name the switch that undoes it"


def test_disabled_in_settings_refuses(world, monkeypatch):
    monkeypatch.setattr(settings, "load", lambda path=None: {**world["cfg"], "enabled": False})
    out = hand_over(door(world), world)
    assert out["status"] == "off" and runs(world) == []


def test_a_second_hand_off_while_one_is_in_flight_is_refused(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "slow")
    monkeypatch.setenv("FAKE_SLEEP", "60")
    d = door(world)
    first = hand_over(d, world)
    second = hand_over(d, world)
    assert second["status"] == "in_flight" and str(first["pid"]) in second["holder"]
    # The first fake takes a moment to write its line; what matters is that a second one
    # never appears. Two claude processes in one checkout is the failure this prevents.
    assert until(lambda: len(runs(world)) == 1)
    time.sleep(0.5)
    assert len(runs(world)) == 1


def test_a_finished_run_nobody_read_blocks_the_next_hand_off(world):
    d = door(world)
    first = hand_over(d, world)
    assert until(lambda: not background.read(first["run"]).alive)
    blocked = hand_over(d, world)
    assert blocked["status"] == "uncollected" and blocked["run"] == first["run"]
    assert "claude_status" in blocked["next"]
    # And collecting it clears the way.
    assert poll(d, first["run"])["status"] == "finished"
    assert hand_over(d, world)["status"] == "running"


# -- stopping ---------------------------------------------------------------------

def test_stop_kills_the_run_and_says_what_was_left_behind(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "slow")
    monkeypatch.setenv("FAKE_SLEEP", "60")
    d = door(world)
    out = hand_over(d, world)
    run = background.read(out["run"])
    stopped = json.loads(d.stop({"run": out["run"]}, session_id="s1"))
    assert stopped["status"] == "stopped" and not run.alive
    assert "uncommitted" in stopped["next"]
    assert [l["decision"] for l in lines(world)] == ["launched", "stopped"]
    assert runlock.holder() is None


def test_stopping_nothing_is_not_an_error(world):
    assert json.loads(door(world).stop({}, session_id="s1"))["status"] == "idle"


def test_a_run_past_the_background_timeout_is_killed_on_the_next_poll(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "slow")
    monkeypatch.setenv("FAKE_SLEEP", "60")
    monkeypatch.setattr(settings, "load",
                        lambda path=None: {**world["cfg"], "background_timeout_s": 0.2})
    d = door(world)
    out = hand_over(d, world)
    run = background.read(out["run"])
    time.sleep(0.3)
    done = poll(d, out["run"])
    assert done["status"] == "finished" and done["ok"] is False
    assert done["run_result"]["subtype"] == "timeout"
    assert "uncommitted" in done["run_result"]["result"]
    assert not run.alive, "nothing else is watching it, so the poll has to be what ends it"


# -- what the receiver is actually given ---------------------------------------------

def test_the_brief_reaches_the_receiver_and_the_run_is_in_the_workdir(world):
    hand_over(door(world), world, brief="Make the widget flush")
    assert until(lambda: runs(world))
    argv, cwd = runs(world)[0]["argv"], runs(world)[0]["cwd"]
    assert cwd == str(world["repo"])
    assert "Make the widget flush" in argv[argv.index("-p") + 1]


def test_a_ticket_is_named_rather_than_inlined(world):
    world["ticket"].write_text("# 01\n\nSECRET-CONTENTS-OF-THE-TICKET\n")
    hand_over(door(world), world, ticket=str(world["ticket"]))
    assert until(lambda: runs(world))
    brief = runs(world)[0]["argv"][runs(world)[0]["argv"].index("-p") + 1]
    assert "docs/issues/f/01-do-the-thing.md" in brief
    assert "SECRET-CONTENTS-OF-THE-TICKET" not in brief


def test_the_transcript_is_streamed_so_a_long_run_has_progress(world):
    hand_over(door(world), world)
    assert until(lambda: runs(world))
    argv = runs(world)[0]["argv"]
    assert argv[argv.index("--output-format") + 1] == "stream-json"
    assert "--verbose" in argv


def test_the_turn_cap_comes_from_the_background_keys_and_is_clamped(world):
    hand_over(door(world), world, max_turns=9999)
    assert until(lambda: runs(world))
    argv = runs(world)[0]["argv"]
    assert argv[argv.index("--max-turns") + 1] == str(settings.DEFAULTS["background_max_turns_ceiling"])


def test_the_default_turn_cap_is_the_background_one(world):
    hand_over(door(world), world)
    assert until(lambda: runs(world))
    argv = runs(world)[0]["argv"]
    assert argv[argv.index("--max-turns") + 1] == str(settings.DEFAULTS["background_max_turns"])
    assert int(argv[argv.index("--max-turns") + 1]) > settings.DEFAULTS["max_turns"], \
        "a run given an hour gets more turns than one given six minutes"


def test_the_brief_is_capped(world, monkeypatch):
    monkeypatch.setattr(settings, "load", lambda path=None: {**world["cfg"], "brief_chars": 50})
    hand_over(door(world), world, brief="x" * 500)
    assert until(lambda: runs(world))
    argv = runs(world)[0]["argv"]
    assert argv[argv.index("-p") + 1].count("x") == 50


# -- registration ---------------------------------------------------------------------

def test_the_tools_register_into_the_coding_toolset_and_are_not_async():
    registered = {}

    class Ctx:
        def register_tool(self, **kw):
            registered[kw["name"]] = kw
    handoff.register(Ctx())
    assert set(registered) == {"claude_task", "claude_status", "claude_stop"}
    for name, kw in registered.items():
        assert kw["toolset"] == "coding", f"{name} would vanish under coding_context: focus"
        assert kw.get("is_async") in (None, False)
        assert kw["schema"]["parameters"]["type"] == "object"


def test_every_decision_name_the_plugin_writes_is_documented():
    """log.DECISIONS is the only account of what can appear in the log; a name written but
    not listed there is invisible to whoever reads it with jq."""
    import inspect
    src = inspect.getsource(handoff)
    written = {line.split('log.append("')[1].split('"')[0]
               for line in src.splitlines() if 'log.append("' in line}
    assert written <= set(log.DECISIONS), f"undocumented: {sorted(written - set(log.DECISIONS))}"
