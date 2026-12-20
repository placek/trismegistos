import json
import stat
import time

import pytest

from escalate import lockout, log, runlock, runner, settings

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
        "bin": str(fake), "workdir_roots": [str(projects)],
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

class _Ctx:
    def __init__(self):
        self.tools = {}

    def register_tool(self, name, **kw):
        self.tools[name] = kw


def test_holder_is_a_read_not_a_take(world):
    assert runlock.holder() is None
    runlock.acquire("t")
    assert runlock.holder() is not None
    # Reading it twice must not consume or move it.
    assert runlock.holder() is not None
    runlock.release()
    assert runlock.holder() is None


# -- one run at a time, across processes ---------------------------------------------

class TestTheApprovalToken:
    """`approval_token`: the operator's yes, carried from the session that asked to the worker
    that spends it. A dispatched worker has no human in front of it — the gate fails closed —
    so the alternative to this was a line in the card body, which the model that writes the
    body could reproduce without ever deciding to."""

    @pytest.fixture(autouse=True)
    def home(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HERMES_HOME", str(tmp_path))
        # The workdir has to exist and sit under a root; do not depend on the host having
        # /srv/data/projects.
        self.repo = tmp_path / "projects" / "placek" / "trismegistos"
        self.repo.mkdir(parents=True)
        cfg = settings._merge(settings.DEFAULTS, {"workdir_roots": [str(tmp_path / "projects")]})
        monkeypatch.setattr(settings, "load", lambda path=None: cfg)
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
        # The workdir has to exist and sit under a root; do not depend on the host having
        # /srv/data/projects.
        self.repo = tmp_path / "projects" / "placek" / "trismegistos"
        self.repo.mkdir(parents=True)
        cfg = settings._merge(settings.DEFAULTS, {"workdir_roots": [str(tmp_path / "projects")]})
        monkeypatch.setattr(settings, "load", lambda path=None: cfg)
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
                                          "workdir": str(self.repo)}))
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
                                      str(self.repo))[0] is True

    def test_a_refused_gate_creates_nothing(self):
        calls = []
        cards = self._cards(calls, [{"id": "t7"}], approve=False)
        answer = json.loads(cards.create({"brief": "x",
                                          "workdir": str(self.repo)}))
        assert answer["status"] == "refused" and calls == []

    def test_a_heavy_card_is_assigned_to_heavy_after_the_gate(self):
        calls = []
        answer = json.loads(self._cards(calls, [{"id": "t8"}]).create_heavy(
            {"brief": "przepisz parser", "workdir": str(self.repo)}))
        assert answer["status"] == "queued" and answer["task"] == "t8"
        [create] = calls
        assert create[create.index("--assignee") + 1] == "heavy"
        assert "approval-token" not in create[create.index("--body") + 1]

    def test_a_heavy_card_needs_no_checkout_and_a_refusal_creates_nothing(self):
        calls = []
        ok = json.loads(self._cards(calls, [{"id": "t9"}]).create_heavy({"brief": "porównaj dwie opcje"}))
        assert ok["status"] == "queued" and "--workspace" not in calls[0]
        calls = []
        no = json.loads(self._cards(calls, [{"id": "t9"}], approve=False).create_heavy({"brief": "x"}))
        assert no["status"] == "refused" and calls == []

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
