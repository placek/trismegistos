import json
import stat
import time

import pytest

from escalate import judge, lockout, log, runlock, runner, settings, tool

# Stands in for `claude`. Logs argv and the environment keys under test, then prints a
# BANNER LINE before the result JSON, so parse()'s reverse scan is exercised by every test
# rather than by one special case. FAKE_CLAUDE_MODE selects the shape of the run.
FAKE_CLAUDE = """#!/usr/bin/env python3
import json, os, sys, time
mode = os.environ.get("FAKE_CLAUDE_MODE", "ok")
open(os.environ["FAKE_CLAUDE_LOG"], "a").write(json.dumps({
    "argv": sys.argv[1:], "cwd": os.getcwd(),
    "env": {k: os.environ.get(k) for k in
            ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
             "CLAUDE_CONFIG_DIR", "HOME")},
}) + "\\n")
if mode == "hang":
    time.sleep(30)
print("[banner] Claude Code v2.1.223 -- noise before the envelope")
if mode == "nojson":
    sys.exit(1)
if mode == "limit_stated":
    print(json.dumps({"is_error": True, "result": "Weekly limit reached, resets at 9:00am (Europe/Warsaw)"}))
    sys.exit(1)
if mode == "limit_unreadable":
    print(json.dumps({"is_error": True, "result": "You have hit your usage limit, resets 3"}))
    sys.exit(1)
if mode == "error":
    print(json.dumps({"is_error": True, "result": "could not do it"}))
    sys.exit(1)
print(json.dumps({"is_error": False, "result": "x" * int(os.environ.get("FAKE_RESULT_LEN", "20")),
                  "total_cost_usd": 0.42, "num_turns": 7, "session_id": "sess-1"}))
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
    ticket.write_text("# 01: Do the thing\n\nStatus: ready-for-agent\n\n## Acceptance criteria\n\n- [ ] it works\n")

    cfg = settings._merge(settings.DEFAULTS, {
        "bin": str(fake), "workdir_roots": [str(projects)], "timeout_s": 30,
        "judge_url": "http://127.0.0.1:1/judge",
    })
    monkeypatch.setattr(settings, "load", lambda path=None: cfg)
    return {"cfg": cfg, "repo": repo, "ticket": ticket, "projects": projects,
            "runlog": runlog, "home": home, "tmp": tmp_path}


def runs(world):
    return [json.loads(l) for l in world["runlog"].read_text().splitlines()] \
        if world["runlog"].exists() else []


def lines(world):
    p = world["home"] / "escalation" / "decisions.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def escalator(world, *, approve=True, p=0.7, judge_error=None, **kw):
    gate = {"allowed": approve, "reason": "test"}
    verdict = judge.Verdict(None, None, None, judge_error) if judge_error \
        else judge.Verdict(p, 0.5, p >= 0.5)
    return tool.Escalator(approver=lambda *a, **k: gate,
                          judger=lambda *a, **k: verdict, **kw)


def call(esc, world, **over):
    args = {"ticket": str(world["ticket"]), "workdir": str(world["repo"]),
            "failure": "E   assert 1 == 2\nFAILED tests/test_x.py::test_y"}
    args.update(over)
    return json.loads(esc.escalate(args, session_id="s1"))


# -- the billing guard, first because it is the one that costs money ------------------

def test_the_auth_vars_are_stripped_and_the_login_survives(world, monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL"):
        monkeypatch.setenv(var, "leaked")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "/home/u/.claude")
    assert call(escalator(world), world)["status"] == "ran"
    env = runs(world)[0]["env"]
    assert env["ANTHROPIC_API_KEY"] is None and env["ANTHROPIC_AUTH_TOKEN"] is None \
        and env["ANTHROPIC_BASE_URL"] is None, "a leaked key means metered billing, not the Max plan"
    # The Max login lives in CLAUDE_CONFIG_DIR, or under HOME when it is unset. Stripping
    # either was a bug once; both must survive.
    assert env["CLAUDE_CONFIG_DIR"] == "/home/u/.claude" and env["HOME"]


# -- nothing runs without a human yes ------------------------------------------------

def test_a_refusal_runs_nothing_and_logs_one_line(world):
    out = call(escalator(world, approve=False), world)
    assert out["status"] == "refused" and runs(world) == []
    assert [l["decision"] for l in lines(world)] == ["refused"]


def test_mode_local_refuses_without_asking_laya(world):
    def exploding_judge(*a, **k):
        raise AssertionError("Laya must not be asked when no quota is at stake")
    esc = tool.Escalator(approver=lambda *a, **k: {"allowed": True}, judger=exploding_judge)
    esc.mode({"mode": "local"}, session_id="s1")
    out = call(esc, world)
    assert out["status"] == "refused" and "routing-mode local" in out["next"]
    assert runs(world) == [] and [l["decision"] for l in lines(world)] == ["disabled_mode"]


def test_mode_claude_skips_laya_but_still_confirms(world):
    asked = []
    esc = tool.Escalator(approver=lambda *a, **k: (asked.append(a) or {"allowed": False}),
                         judger=lambda *a, **k: pytest.fail("Laya should be skipped in claude mode"))
    esc.mode({"mode": "claude"}, session_id="s1")
    assert call(esc, world)["status"] == "refused"
    assert len(asked) == 1, "claude mode means do not consult Laya, NOT do not ask the user"


def test_the_judge_being_down_still_proposes(world):
    out = call(escalator(world, judge_error="the effort shim is not answering"), world)
    assert out["status"] == "ran"
    row = lines(world)[0]
    assert row["judge_error"] and row["p_beyond"] is None, \
        "a blind proposal must not be recorded as a low probability"


def test_the_approval_reason_names_the_ticket(world):
    seen = {}
    esc = tool.Escalator(approver=lambda name, reason, rule_key: seen.update(
                             reason=reason, rule_key=rule_key) or {"allowed": False},
                         judger=lambda *a, **k: judge.Verdict(0.7, 0.5, True))
    call(esc, world)
    # The gate remembers [a]lways per rule_key; a constant key would let one "always"
    # disable confirmation for every future escalation.
    assert "01-do-the-thing" in seen["rule_key"] and "01-do-the-thing" in seen["reason"]


def test_a_broken_gate_is_a_refusal_not_an_escalation(world):
    def broken(*a, **k):
        raise RuntimeError("gate exploded")
    esc = tool.Escalator(approver=broken, judger=lambda *a, **k: judge.Verdict(0.9, 0.5, True))
    assert call(esc, world)["status"] == "refused" and runs(world) == []


# -- input guards --------------------------------------------------------------------

def test_failure_output_is_required(world):
    out = call(escalator(world), world, failure="  ")
    assert "failure is required" in out["error"] and runs(world) == []


def test_a_workdir_outside_the_roots_is_refused(world):
    outside = world["tmp"] / "elsewhere"
    outside.mkdir()
    assert "outside the allowed roots" in call(escalator(world), world, workdir=str(outside))["error"]


def test_a_traversal_out_of_the_roots_is_refused(world):
    sneaky = str(world["repo"] / ".." / ".." / "elsewhere")
    (world["tmp"] / "elsewhere").mkdir(exist_ok=True)
    assert "error" in call(escalator(world), world, workdir=sneaky)


def test_a_symlinked_workdir_pointing_out_is_refused(world):
    outside = world["tmp"] / "outside-repo"
    outside.mkdir()
    link = world["projects"] / "linked"
    link.symlink_to(outside)
    # resolve() before the ancestor check is what catches this; a lexical compare would not.
    assert "outside the allowed roots" in call(escalator(world), world, workdir=str(link))["error"]


def test_a_ticket_outside_the_workdir_is_refused(world):
    elsewhere = world["projects"] / "other"
    elsewhere.mkdir()
    stray = elsewhere / "t.md"
    stray.write_text("# stray\n")
    out = call(escalator(world), world, ticket=str(stray))
    assert "outside the workdir" in out["error"], \
        "without this, escalate prints arbitrary files into the approval prompt"


# -- the judge state -----------------------------------------------------------------

def test_the_judge_state_keeps_both_halves(world):
    world["ticket"].write_text("# 01: Title line\n" + ("ticket body. " * 5000))
    seen = {}
    esc = tool.Escalator(approver=lambda *a, **k: {"allowed": False},
                         judger=lambda cfg, q, state: seen.update(state=state)
                         or judge.Verdict(0.1, 0.5, False))
    call(esc, world, failure=("noise\n" * 3000) + "FINAL FAILING LINE")
    state = seen["state"]
    # laya_judge.ask keeps the TAIL, so unbudgeted trimming would drop the ticket entirely.
    assert len(state) < 3000
    assert "Title line" in state and "FINAL FAILING LINE" in state


# -- running it ----------------------------------------------------------------------

def test_a_banner_before_the_json_is_tolerated(world):
    out = call(escalator(world), world)
    assert out["status"] == "ran" and out["ok"] is True
    assert out["run"]["turns"] == 7 and out["run"]["cost"] == 0.42


def test_a_run_with_no_parseable_json_is_an_error_not_a_crash(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "nojson")
    out = call(escalator(world), world)
    assert out["status"] == "ran" and out["ok"] is False


def test_the_result_is_truncated_with_a_marker(world, monkeypatch):
    monkeypatch.setenv("FAKE_RESULT_LEN", "9000")
    out = call(escalator(world), world)
    assert "[truncated, 9000 chars total]" in out["run"]["result"]


def test_a_timeout_returns_a_failed_run(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "hang")
    world["cfg"]["timeout_s"] = 1
    out = call(escalator(world), world)
    assert out["status"] == "ran" and out["ok"] is False and "timed out" in out["run"]["result"]


def test_max_turns_is_capped(world):
    call(escalator(world), world, max_turns=10_000)
    argv = runs(world)[0]["argv"]
    assert argv[argv.index("--max-turns") + 1] == str(settings.DEFAULTS["max_turns_ceiling"])


def test_the_permission_mode_is_pinned_and_add_dir_is_not_used(world):
    call(escalator(world), world)
    argv = runs(world)[0]["argv"]
    # Pinned rather than inherited: the `-p` default changes across versions and a later
    # one hands the decision to the `auto` classifier instead of the allow-list.
    assert argv[argv.index("--permission-mode") + 1] == "dontAsk"
    # --add-dir WIDENS access ("additional directories to allow tool access to"), so it
    # cannot narrow a blast radius, and cwd is already the workdir.
    assert "--add-dir" not in argv


def test_bash_is_scoped_rather_than_bare(world):
    call(escalator(world), world)
    argv = runs(world)[0]["argv"]
    allowed = argv[argv.index("--allowedTools") + 1].split(",")
    # This run is NOT sandboxed -- claude is a subprocess of Hermes on the host, unlike the
    # orchestrator's own terminal(). A bare "Bash" entry would hand over a host shell.
    assert "Bash" not in allowed
    assert any(a.startswith("Bash(") for a in allowed)
    # A push is not recoverable the way local history is.
    assert not any("push" in a for a in allowed)


def test_a_budget_ceiling_is_passed_when_set(world):
    world["cfg"]["max_budget_usd"] = "2.50"
    call(escalator(world), world)
    argv = runs(world)[0]["argv"]
    assert argv[argv.index("--max-budget-usd") + 1] == "2.50"


def test_the_fuller_auth_denylist_is_applied(world, monkeypatch):
    # Each of these outranks the /login subscription credential, so leaving any of them
    # set would mean the run is not paid for by the Max plan at all.
    for var in ("CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "ANTHROPIC_PROFILE"):
        monkeypatch.setenv(var, "set")
    env = runner.environment()
    assert all(env.get(v) is None for v in
               ("CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "ANTHROPIC_PROFILE"))
    assert env.get("HOME"), "HOME carries the credential when CLAUDE_CONFIG_DIR is unset"


def test_deny_env_extra_adds_to_the_denylist():
    env = runner.environment({"KEEP": "1", "DROP": "1"}, extra=("DROP",))
    assert env == {"KEEP": "1"}


def test_a_report_mentioning_resets_in_is_not_a_limit_hit():
    # The recovered pattern matched a bare "resets at/in", so any failed run whose own
    # final message said "resets in" locked the rung out for up to eight days.
    r = runner.parse('{"is_error": true, "result": "the cache resets in 5 minutes, so the test flaked"}',
                     "", 1, 1.0)
    assert r.ok is False and r.limit_hit is False


def test_a_real_limit_phrase_is_a_limit_hit():
    r = runner.parse('{"is_error": true, "result": "Weekly limit reached, resets at 9:00am"}',
                     "", 1, 1.0)
    assert r.limit_hit is True


def test_pretty_printed_json_is_parsed():
    # Whether --output-format json is compact or pretty is undocumented. A reverse LINE
    # scan finds nothing in a multi-line object, which would make EVERY run report
    # ok=False with no cost, turns or session id.
    pretty = json.dumps({"is_error": False, "result": "done", "total_cost_usd": 1.5,
                         "num_turns": 3, "session_id": "s"}, indent=2)
    r = runner.parse(pretty, "", 0, 1.0)
    assert r.ok is True and r.turns == 3 and r.cost == 1.5 and r.session_id == "s"


def test_running_out_of_turns_is_distinguishable_from_failing():
    r = runner.parse('{"is_error": true, "subtype": "error_max_turns", "result": "Reached max turns limit (15)"}',
                     "", 1, 1.0)
    # Raise the cap vs the ticket is wrong: different advice, so the caller must be able
    # to tell them apart. And a turn-cap exit must not read as a quota lockout.
    assert r.subtype == "error_max_turns" and r.limit_hit is False


def test_it_runs_in_the_workdir(world):
    call(escalator(world), world)
    assert runs(world)[0]["cwd"] == str(world["repo"].resolve())


def test_the_brief_points_at_the_ticket_rather_than_inlining_it(world):
    call(escalator(world), world)
    brief = runs(world)[0]["argv"][1]
    assert "docs/issues/f/01-do-the-thing.md" in brief
    assert "Status: ready-for-agent" not in brief, "the ticket is on disk; do not paste it"
    assert "assert 1 == 2" in brief, "the failure is the one thing not findable on disk"


# -- finding the binary at all ---------------------------------------------------------

def test_an_absolute_bin_is_taken_as_given(world, tmp_path):
    exe = tmp_path / "claude-here"
    exe.write_text("#!/bin/sh\n")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    assert runner.resolve_bin(str(exe)) == str(exe)


def test_an_absolute_bin_that_is_not_executable_is_an_error(world, tmp_path):
    dud = tmp_path / "not-executable"
    dud.write_text("")
    with pytest.raises(runner.EscalateError, match="not an executable"):
        runner.resolve_bin(str(dud))


def test_a_bare_name_is_found_on_path(world, tmp_path, monkeypatch):
    exe = tmp_path / "claude"
    exe.write_text("#!/bin/sh\n")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert runner.resolve_bin("claude") == str(exe)


def test_a_bare_name_absent_from_path_is_found_in_a_known_location(world, tmp_path, monkeypatch):
    """The real failure: Hermes under systemd has the unit's PATH, not a login shell's, and
    on this box claude lives in the user's nix profile -- on neither."""
    home = tmp_path / "home"
    (home / ".nix-profile" / "bin").mkdir(parents=True)
    exe = home / ".nix-profile" / "bin" / "claude"
    exe.write_text("#!/bin/sh\n")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.setenv("HOME", str(home))
    assert runner.resolve_bin("claude") == str(exe)


def test_a_binary_nowhere_says_where_it_looked_and_not_to_install_it_in_the_container(
        world, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.setenv("HOME", str(tmp_path / "empty-home"))
    with pytest.raises(runner.EscalateError) as caught:
        runner.resolve_bin("claude")
    message = str(caught.value)
    # The old message was "command not found: claude (is the claude CLI installed?)", which
    # the model answered by trying to install it through terminal() -- the container, where
    # it would change nothing, because this is a subprocess of Hermes on the host.
    assert "ON THE HOST" in message and "container is the wrong place" in message
    assert "PATH searched" in message


def test_a_missing_binary_is_reported_not_raised(world):
    world["cfg"]["bin"] = str(world["tmp"] / "no-such-binary")
    out = call(escalator(world), world)
    assert "could not be started" in out["error"]
    assert [l["decision"] for l in lines(world)] == ["failed_to_start"], \
        "the old code wrote no record at all when the backend could not start"


# -- limits and the lockout ----------------------------------------------------------

def test_a_limit_hit_writes_the_lockout_and_the_next_call_fails_fast(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "limit_stated")
    out = call(escalator(world), world)
    assert out["limit_hit"] is True and out["until"]
    lock = lockout.read()
    assert lock and lock.source == "stated" and "Weekly limit reached" in lock.raw

    before = len(runs(world))
    again = call(escalator(world), world)
    assert again["status"] == "locked_out" and len(runs(world)) == before, \
        "a lockout must refuse before spending another attempt on the same wall"


def test_an_unreadable_reset_falls_back(world, monkeypatch):
    monkeypatch.setenv("FAKE_CLAUDE_MODE", "limit_unreadable")
    call(escalator(world), world)
    lock = lockout.read()
    assert lock and lock.source == "fallback"
    assert abs(lock.until - (time.time() + settings.DEFAULTS["limit_fallback_s"])) < 30


def test_a_corrupt_or_expired_lockout_is_no_lockout(world):
    p = lockout.path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{not json")
    assert lockout.read() is None
    lockout.write(lockout.Lockout(time.time() - 10, "stated", "old"))
    assert lockout.read() is None


@pytest.mark.parametrize("text, expected", [
    # An epoch inside the 8-day window is taken as stated.
    ("limit reached|1700003600", 1700003600.0),
    # ... and one outside it is not. 1800000000 is years away: a stated reset that far out
    # is a parse artefact, not a reset, and locking out for years is the expensive mistake.
    ("limit reached|1800000000", None),
    ("resets 3", None),                  # no minutes and no am/pm: too ambiguous to act on
    ("Weekly limit reached, resets Dec 24, 1pm", None),   # further out than the 8-day gate
])
def test_reset_time_shapes(text, expected):
    now = 1700000000.0
    got = runner.reset_time(text, now, "Europe/Warsaw")
    if expected is None:
        assert got is None
    else:
        assert got == expected


def test_a_relative_reset_is_read_as_an_offset():
    now = 1700000000.0
    assert runner.reset_time("resets in 2h 30m", now, "UTC") == now + 2 * 3600 + 30 * 60


def test_a_reset_in_the_past_is_unreadable():
    now = 1700000000.0
    assert runner.reset_time("limit reached|1600000000", now, "UTC") is None


# -- every path leaves exactly one line ----------------------------------------------

@pytest.mark.parametrize("setup", ["off", "local", "bad_workdir", "refused", "ran", "limit"])
def test_every_exit_path_writes_exactly_one_line(world, monkeypatch, setup):
    esc = escalator(world, approve=setup != "refused")
    over = {}
    if setup == "off":
        world["cfg"]["enabled"] = False
    elif setup == "local":
        esc.mode({"mode": "local"}, session_id="s1")
    elif setup == "bad_workdir":
        over = {"workdir": str(world["tmp"])}
    elif setup == "limit":
        monkeypatch.setenv("FAKE_CLAUDE_MODE", "limit_stated")
    call(esc, world, **over)
    assert len(lines(world)) == 1, f"{setup} wrote {len(lines(world))} lines"
    assert lines(world)[0]["decision"] in log.DECISIONS


# -- the judge client, without torch -------------------------------------------------

def test_the_judge_client_reads_p_threshold_and_over(tmp_path):
    import http.server
    import threading
    body = json.dumps({"question": "beyond_local", "p": 0.81, "threshold": 0.5, "over": True}).encode()

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    cfg = {"judge_url": f"http://127.0.0.1:{srv.server_port}/judge", "judge_timeout_s": 5}
    v = judge.ask(cfg, "beyond_local", "state")
    srv.server_close()
    assert (v.p, v.threshold, v.over, v.down) == (0.81, 0.5, True, False)
    assert "0.81" in v.sentence()


def test_an_unreachable_judge_is_a_verdict_not_an_exception():
    v = judge.ask({"judge_url": "http://127.0.0.1:1/judge", "judge_timeout_s": 1}, "beyond_local", "x")
    assert v.down and v.p is None and "not answering" in v.error
    assert "no number" in v.sentence()


# -- registration and session mode ---------------------------------------------------

class _Ctx:
    def __init__(self):
        self.tools = {}

    def register_tool(self, name, **kw):
        self.tools[name] = kw


def test_the_tools_register_into_the_coding_toolset_and_are_not_async():
    ctx = _Ctx()
    tool.register(ctx, tool.Escalator())
    assert sorted(ctx.tools) == ["escalate", "escalation_mode", "escalation_status",
                                 "record_outcome"]
    for name, kw in ctx.tools.items():
        assert kw["toolset"] == "coding", f"{name} would vanish under coding_context: focus"
        # Not about threads: the gate prompts from a worker thread too (measured). Async
        # handlers are bridged through model_tools._run_async, which caps at a hardcoded
        # 300 s -- below this plugin's 380 s timeout, so the handler would be abandoned
        # before the subprocess it started. Pinned so nobody "fixes" it.
        assert not kw.get("is_async"), f"{name} must stay synchronous: see tool.py's docstring"
    sch = ctx.tools["escalate"]["schema"]
    # description + parameters, not a bare JSON Schema: a bare one is spliced in as the
    # function object and the model is told the tool takes no arguments at all.
    assert sch["parameters"]["required"] == ["ticket", "workdir", "failure"]
    assert sch["description"] and "parameters" in sch and "properties" not in sch


def test_the_mode_round_trips_and_defaults_to_auto():
    esc = tool.Escalator()
    assert json.loads(esc.mode({}, session_id="s1"))["mode"] == "auto"
    assert json.loads(esc.mode({"mode": "claude"}, session_id="s1"))["mode"] == "claude"
    assert json.loads(esc.mode({}, session_id="s1"))["mode"] == "claude"
    assert "must be one of" in json.loads(esc.mode({"mode": "nonsense"}, session_id="s1"))["error"]
    # A different conversation keeps its own mode.
    assert json.loads(esc.mode({}, session_id="s2"))["mode"] == "auto"


def test_the_mode_is_keyed_to_the_conversation_root(monkeypatch):
    monkeypatch.setattr(tool, "conversation_root", lambda sid: "root-1")
    esc = tool.Escalator()
    esc.mode({"mode": "local"}, session_id="s1")
    # Compression rotates the session id; the mode must survive it.
    assert json.loads(esc.mode({}, session_id="s2-after-compression"))["mode"] == "local"


def test_status_reports_the_lockout_and_an_in_flight_run(world):
    esc = tool.Escalator()
    clean = json.loads(esc.status({}, session_id="s1"))
    assert clean["locked_out"] is False and clean["in_flight"] is None

    lockout.write(lockout.Lockout(time.time() + 3600, "stated", "raw"))
    out = json.loads(esc.status({}, session_id="s1"))
    assert out["locked_out"] is True and out["until"] and out["reset_source"] == "stated"

    # The other reason escalate refuses. Without it here, the refusal reads as a bug
    # rather than as something already running.
    runlock.acquire("some-ticket")
    assert "some-ticket" in json.loads(esc.status({}, session_id="s1"))["in_flight"]


def test_holder_is_a_read_not_a_take(world):
    assert runlock.holder() is None
    runlock.acquire("t")
    assert runlock.holder() is not None
    # Reading it twice must not consume or move it.
    assert runlock.holder() is not None
    runlock.release()
    assert runlock.holder() is None


# -- one run at a time, across processes ---------------------------------------------

def test_a_second_escalation_while_one_is_in_flight_is_refused(world):
    # A live holder: this very process, which is certainly alive.
    assert runlock.acquire("other-ticket") is None
    out = call(escalator(world), world)
    assert out["status"] == "in_flight" and "other-ticket" in out["holder"]
    assert runs(world) == [], "two claude processes in one checkout is the failure this prevents"
    assert [l["decision"] for l in lines(world)] == ["in_flight"]


def test_a_stale_lock_is_taken_over(world):
    p = runlock.path()
    p.parent.mkdir(parents=True, exist_ok=True)
    # A pid that cannot be running: a crashed holder must not wedge the rung forever.
    p.write_text(json.dumps({"pid": 2 ** 22, "ticket": "crashed", "started_at": time.time()}))
    assert call(escalator(world), world)["status"] == "ran"


def test_an_unparseable_lock_is_taken_over(world):
    p = runlock.path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{not json")
    assert call(escalator(world), world)["status"] == "ran"


@pytest.mark.parametrize("setup", ["refused", "ran", "failed_to_start"])
def test_the_lock_is_released_on_every_path(world, setup):
    esc = escalator(world, approve=setup != "refused")
    if setup == "failed_to_start":
        world["cfg"]["bin"] = str(world["tmp"] / "no-such-binary")
    call(esc, world)
    # Held after returning means the next escalation refuses forever.
    assert runlock.acquire("probe") is None, f"{setup} left the lock held"


# -- what the human is shown ---------------------------------------------------------

def test_a_dirty_tree_is_named_in_the_approval_prompt(world):
    import subprocess
    repo = world["repo"]
    for argv in (("init", "-q"), ("add", "."),
                 ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x")):
        subprocess.run(["git", "-C", str(repo), *argv], check=True, capture_output=True)
    (repo / "dirty.py").write_text("x = 1\n")        # untracked, so porcelain reports it

    seen = {}
    esc = tool.Escalator(approver=lambda n, reason, rule_key: seen.update(reason=reason)
                         or {"allowed": False},
                         judger=lambda *a, **k: judge.Verdict(0.7, 0.5, True))
    call(esc, world)
    # Hermes' checkpoints do not cover a subprocess's edits, so this is the moment to know.
    assert "uncommitted change" in seen["reason"]
    assert "unsandboxed shell" in seen["reason"], "the widest risk here is not the quota"
    assert lines(world)[0]["dirty"] >= 1 and lines(world)[0]["commit_sha"]


class TestTheApprovalToken:
    """`approval_token`: the operator's yes, carried from the session that asked to the worker
    that spends it. A dispatched worker has no human in front of it — the gate fails closed —
    so the alternative to this was a line in the card body, which the model that writes the
    body could reproduce without ever deciding to."""

    @pytest.fixture(autouse=True)
    def home(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HERMES_HOME", str(tmp_path))
        return tmp_path

    def test_a_token_works_once(self):
        from escalate import approval_token

        token = approval_token.mint("zrób X", "/srv/data/projects/x")
        assert approval_token.consume(token, "zrób X", "/srv/data/projects/x") == (True, "")
        used, why = approval_token.consume(token, "zrób X", "/srv/data/projects/x")
        assert used is False and "zużyty" in why

    def test_the_brief_is_normalised_before_it_is_bound(self):
        """The brief reaches the worker through a card body and may come back re-wrapped."""
        from escalate import approval_token

        token = approval_token.mint("zrób X\n   teraz", "/srv/data/projects/x")
        assert approval_token.consume(token, "zrób X teraz", "/srv/data/projects/x")[0] is True

    def test_a_token_does_not_authorise_other_work(self):
        from escalate import approval_token

        token = approval_token.mint("sprawdź testy", "/srv/data/projects/x")
        ok, why = approval_token.consume(token, "przepisz parser", "/srv/data/projects/x")
        assert ok is False and "nie pasuje" in why

    def test_a_mismatch_leaves_the_token_alone(self):
        """Eating it on a mismatch would break the card it was actually minted for."""
        from escalate import approval_token

        token = approval_token.mint("sprawdź testy", "/srv/data/projects/x")
        approval_token.consume(token, "coś innego", "/srv/data/projects/x")
        assert approval_token.consume(token, "sprawdź testy", "/srv/data/projects/x")[0] is True

    def test_a_token_does_not_authorise_another_directory(self):
        from escalate import approval_token

        token = approval_token.mint("zrób X", "/srv/data/projects/x")
        assert approval_token.consume(token, "zrób X", "/srv/data/projects/y")[0] is False

    def test_an_unused_token_perishes(self):
        """An abandoned card must not leave a file that means "you may spend money" lying
        about indefinitely."""
        from escalate import approval_token

        token = approval_token.mint("zrób X", "/x", now=1000.0)
        later = 1000.0 + approval_token.TTL_S + 1
        ok, why = approval_token.consume(token, "zrób X", "/x", now=later)
        assert ok is False and "przeterminowany" in why

    def test_no_token_at_all_says_so(self):
        from escalate import approval_token

        assert approval_token.consume("", "zrób X", "/x") == (False, "karta nie niesie tokenu zgody")

    def test_sweeping_removes_only_the_expired(self):
        from escalate import approval_token

        old = approval_token.mint("stare", "/x", now=1000.0)
        fresh = approval_token.mint("świeże", "/x", now=1000.0 + approval_token.TTL_S)
        swept = approval_token.sweep(now=1000.0 + approval_token.TTL_S + 1)
        assert swept == 1
        assert approval_token.consume(old, "stare", "/x")[0] is False
        assert approval_token.consume(fresh, "świeże", "/x",
                                      now=1000.0 + approval_token.TTL_S + 1)[0] is True


class TestTheCardDoor:
    """`card`: the third door, and the wait that makes a board usable from one turn."""

    @pytest.fixture(autouse=True)
    def home(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HERMES_HOME", str(tmp_path))
        return tmp_path

    def _cards(self, calls, answers, *, approve=True, clock=None):
        from escalate import card as card_mod

        def kanban(args):
            calls.append(args)
            return answers.pop(0) if answers else None

        ticks = iter(clock or [0.0] * 200)
        return card_mod.Cards(approver=lambda *a, **k: {"allowed": approve},
                              kanban=kanban, clock=lambda: next(ticks),
                              sleep=lambda _s: None)

    def test_a_card_carries_the_brief_the_workdir_and_a_token(self, tmp_path):
        calls, cards = [], None
        cards = self._cards(calls, [{"id": "t7"}])
        answer = json.loads(cards.create({"brief": "sprawdź testy",
                                          "workdir": "/srv/data/projects/placek/trismegistos"}))
        assert answer["status"] == "queued" and answer["task"] == "t7"
        [create] = calls
        assert create[0] == "create" and "--assignee" in create
        body = create[create.index("--body") + 1]
        assert "approval-token:" in body and "workdir:" in body
        # And the token in the body is real: it opens exactly this work, once.
        from escalate import approval_token
        token = [line.split(": ", 1)[1] for line in body.splitlines()
                 if line.startswith("approval-token:")][0]
        assert approval_token.consume(token, "sprawdź testy",
                                      "/srv/data/projects/placek/trismegistos")[0] is True

    def test_a_refused_gate_creates_nothing(self):
        calls = []
        cards = self._cards(calls, [{"id": "t7"}], approve=False)
        answer = json.loads(cards.create({"brief": "x",
                                          "workdir": "/srv/data/projects/placek/trismegistos"}))
        assert answer["status"] == "refused" and calls == []

    def test_a_workdir_outside_the_roots_is_refused_before_the_gate(self):
        calls = []
        answer = json.loads(self._cards(calls, []).create({"brief": "x", "workdir": "/etc"}))
        assert "error" in answer and calls == []

    def test_waiting_returns_the_summary_and_the_report(self, tmp_path):
        workspace = tmp_path / "ws"
        workspace.mkdir()
        (workspace / "RAPORT.md").write_text("co zrobił", encoding="utf-8")
        row = {"id": "t7", "status": "done", "assignee": "claude",
               "workspace_path": str(workspace),
               "runs": [{"summary": "pierwsze podejście"}, {"summary": "zrobione, testy zielone"}]}
        answer = json.loads(self._cards([], [row]).wait({"task": "t7"}))
        assert answer["done"] is True
        assert answer["summary"] == "zrobione, testy zielone"
        assert answer["report"].endswith("RAPORT.md")

    def test_a_report_that_was_never_written_is_not_named(self, tmp_path):
        """A path to a file that is not there sends the model to read nothing and report that
        the worker wrote nothing."""
        row = {"id": "t7", "status": "done", "workspace_path": str(tmp_path), "runs": []}
        answer = json.loads(self._cards([], [row]).wait({"task": "t7"}))
        assert "report" not in answer

    def test_a_card_still_running_comes_back_marked(self):
        """The mark is what makes the robot read it out loud when it finally closes — which is
        what happens if this conversation ends first."""
        from escalate import card as card_mod

        calls = []
        running = {"id": "t7", "status": "running", "title": "claude: sprawdź testy"}
        cards = self._cards(calls, [running, running], clock=[0.0, 0.0, 400.0, 400.0])
        answer = json.loads(cards.wait({"task": "t7", "timeout_s": 300}))
        assert answer["done"] is False and answer["task"] == "t7"
        edit = [c for c in calls if c and c[0] == "edit"]
        assert edit and edit[0][edit[0].index("--title") + 1].startswith(card_mod.AWAIT_PREFIX)

    def test_a_card_already_marked_is_not_marked_twice(self):
        from escalate import card as card_mod

        calls = []
        running = {"id": "t7", "status": "running",
                   "title": f"{card_mod.AWAIT_PREFIX} claude: sprawdź testy"}
        cards = self._cards(calls, [running, running], clock=[0.0, 0.0, 400.0, 400.0])
        cards.wait({"task": "t7", "timeout_s": 300})
        assert [c for c in calls if c and c[0] == "edit"] == []

    def test_the_wait_is_capped_below_hermes_own_tool_deadline(self):
        """Hermes abandons any sequential tool call at 420 s and a plugin cannot join the
        exempt set; past that the model is told the tool failed, which reads as "broken"
        rather than as "still working"."""
        from escalate import card as card_mod

        assert card_mod.MAX_WAIT_S < 420

    def test_a_board_that_does_not_know_the_card_says_so(self):
        answer = json.loads(self._cards([], [None]).wait({"task": "t7"}))
        assert "error" in answer
