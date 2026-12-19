"""The local-only plugins: mail (notmuch), agenda (gcalcli) and the corpus.

Fixture-level, no Hermes and no real mail store: each test puts a fake `notmuch` /
`gcalcli` on the path the settings name, so the argv under test is the argv the plugin
really builds. The point of these tests is what the plugin is ALLOWED to run -- a
mutating subcommand reaching the store is the failure mode, not a wrong field name.
"""
import ast
import json
import stat
from pathlib import Path

import pytest

from corpus import settings as corpus_settings, store
from mail import notmuch, settings as mail_settings

# Logs its argv and answers like notmuch 0.40. FAKE_NOTMUCH_LOG collects the calls.
FAKE_NOTMUCH = """#!/usr/bin/env python3
import json, os, sys
json.dump(sys.argv[1:], open(os.environ["FAKE_NOTMUCH_LOG"], "a")); open(os.environ["FAKE_NOTMUCH_LOG"], "a").write("\\n")
if sys.argv[1] == "search":
    json.dump([
        {"thread": "0000000000001a2b", "timestamp": 1765000000, "date_relative": "wczoraj",
         "matched": 2, "total": 3, "authors": "Alice, Bob", "subject": "Faktura 12/2026",
         "tags": ["inbox", "unread"], "query": ["id:1@x", None]},
    ], sys.stdout)
elif sys.argv[1] == "show":
    body = "Dzien dobry,\\n" + ("x" * 9000)
    msg = lambda i, s: {"id": "%d@x" % i, "match": True, "timestamp": 1765000000 + i,
                        "tags": ["inbox"], "filename": ["/home/placek/.mail/cur/%d" % i],
                        "headers": {"Subject": s, "From": "Alice <a@x>", "To": "me@x",
                                    "Date": "Fri, 05 Dec 2026 10:00:00 +0100"},
                        "body": [{"id": 1, "content-type": "text/plain", "content": body}]}
    # notmuch show nests replies: [[[msg, [[reply, []]]]]]
    json.dump([[[msg(1, "Faktura 12/2026"), [[msg(2, "Re: Faktura 12/2026"), []]]]]], sys.stdout)
else:
    sys.stdout.write("[]")
"""


@pytest.fixture
def fake_notmuch(tmp_path, monkeypatch):
    fake = tmp_path / "notmuch"
    fake.write_text(FAKE_NOTMUCH)
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "notmuch.log"
    monkeypatch.setenv("FAKE_NOTMUCH_LOG", str(log))
    cfg = mail_settings._merge(mail_settings.DEFAULTS, {"bin": str(fake)})
    return {"cfg": cfg, "log": log}


def calls(world, key="log"):
    path = world[key]
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def test_search_returns_the_threads_notmuch_found(fake_notmuch):
    found = notmuch.search("tag:inbox", 10, fake_notmuch["cfg"])

    assert [t["subject"] for t in found["threads"]] == ["Faktura 12/2026"]
    assert found["threads"][0]["thread"] == "0000000000001a2b"
    assert found["threads"][0]["tags"] == ["inbox", "unread"]


def test_search_bounds_the_result_count_and_never_trusts_the_asked_limit(fake_notmuch):
    notmuch.search("tag:inbox", 5, fake_notmuch["cfg"])
    notmuch.search("tag:inbox", 10_000, fake_notmuch["cfg"])

    asked, clamped = calls(fake_notmuch)
    assert "--limit=5" in asked
    # max_limit, not the asked 10000: every returned thread is context the model pays for.
    assert f"--limit={fake_notmuch['cfg']['max_limit']}" in clamped


def test_search_cannot_be_talked_into_a_flag(fake_notmuch):
    """A query is a query. Without `--` notmuch reads a leading dash as its own option,
    which is how a search string becomes `--output=files` and walks the maildir."""
    notmuch.search("--output=files", 5, fake_notmuch["cfg"])

    argv = calls(fake_notmuch)[0]
    assert "--" in argv and argv.index("--") < argv.index("--output=files")


def test_show_flattens_the_thread_and_keeps_the_headers(fake_notmuch):
    shown = notmuch.show("thread:0000000000001a2b", fake_notmuch["cfg"])

    # notmuch nests replies arbitrarily deep; a model wants the messages in order.
    assert [m["subject"] for m in shown["messages"]] == ["Faktura 12/2026", "Re: Faktura 12/2026"]
    assert shown["messages"][0]["from"] == "Alice <a@x>"
    assert shown["messages"][0]["date"] == "Fri, 05 Dec 2026 10:00:00 +0100"


def test_show_truncates_each_body_to_the_configured_bound(fake_notmuch):
    cap = fake_notmuch["cfg"]["body_chars"]

    shown = notmuch.show("thread:0000000000001a2b", fake_notmuch["cfg"])

    first = shown["messages"][0]
    assert len(first["body"]) <= cap
    # Truncation has to be visible: a silently cut body reads as a short mail, and a
    # model that cannot see the cut will answer as if it had the whole thing.
    assert first["truncated"] is True
    assert first["body"].startswith("Dzien dobry,")


def test_show_never_leaks_the_maildir_path(fake_notmuch):
    """`filename` is in notmuch's output and is not the model's business: it names a path
    under the mail store, which is the one thing a read-only tool must not help locate."""
    shown = notmuch.show("thread:0000000000001a2b", fake_notmuch["cfg"])

    assert "filename" not in shown["messages"][0]
    assert ".mail" not in json.dumps(shown)


class FakeCtx:
    """Stands in for Hermes' plugin context: records what register_tool was asked for."""
    def __init__(self):
        self.tools = {}

    def register_tool(self, name, **kw):
        self.tools[name] = kw


def test_mail_registers_its_two_read_tools_into_the_coding_toolset():
    from mail import tool as mail_tool

    ctx = FakeCtx()
    mail_tool.register(ctx)

    assert sorted(ctx.tools) == ["mail_search", "mail_show"]
    # Under agent.coding_context: focus Hermes collapses the tool list to the `coding`
    # toolset, so a tool registered anywhere else silently disappears -- for the
    # orchestrator too, which is the only model allowed to call these.
    assert {t["toolset"] for t in ctx.tools.values()} == {"coding"}


# gcalcli 4.5.1 `agenda --tsv --details=end`, copied from the real thing rather than
# guessed: a HEADER row first, then start date, start time, end date, end time, title --
# and an all-day event leaves both time fields EMPTY. The first version of this fake
# invented `00:00` for all-day and had no header; both passed, and both were wrong
# against the installed gcalcli (a header parsed as an event, all_day never true).
FAKE_GCALCLI = """#!/usr/bin/env python3
import json, os, sys
json.dump(sys.argv[1:], open(os.environ["FAKE_GCAL_LOG"], "a")); open(os.environ["FAKE_GCAL_LOG"], "a").write("\\n")
rows = [
    "start_date\\tstart_time\\tend_date\\tend_time\\ttitle",
    "2026-12-15\\t09:00\\t2026-12-15\\t09:30\\tStandup",
    "2026-12-15\\t14:00\\t2026-12-15\\t15:00\\tPrzeglad PR",
    "2026-12-16\\t\\t2026-12-17\\t\\tUrlop",
]
sys.stdout.write("\\n".join(rows) + "\\n")
"""


@pytest.fixture
def fake_gcalcli(tmp_path, monkeypatch):
    from agenda import settings as agenda_settings
    fake = tmp_path / "gcalcli"
    fake.write_text(FAKE_GCALCLI)
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "gcal.log"
    monkeypatch.setenv("FAKE_GCAL_LOG", str(log))
    cfg = agenda_settings._merge(agenda_settings.DEFAULTS, {"bin": str(fake)})
    return {"cfg": cfg, "log": log}


def test_agenda_parses_the_tsv_into_events(fake_gcalcli):
    from agenda import gcalcli

    got = gcalcli.agenda(7, fake_gcalcli["cfg"])

    assert [e["title"] for e in got["events"]] == ["Standup", "Przeglad PR", "Urlop"]
    assert got["events"][0] == {"start": "2026-12-15 09:00", "end": "2026-12-15 09:30",
                                "title": "Standup", "all_day": False}
    # The header row is data to gcalcli's own formatter and noise to everyone else.
    assert "title" not in [e["title"] for e in got["events"]]
    # An all-day event comes back with both time columns empty. Reported as a plain
    # "2026-12-16 " a model reads it as midnight and schedules around a day that is gone.
    assert got["events"][2]["all_day"] is True
    assert got["events"][2]["start"] == "2026-12-16"


def test_agenda_asks_for_a_bounded_window(fake_gcalcli):
    from agenda import gcalcli

    gcalcli.agenda(3, fake_gcalcli["cfg"])
    gcalcli.agenda(9999, fake_gcalcli["cfg"])

    asked, clamped = calls(fake_gcalcli)
    assert "agenda" in asked and "--tsv" in asked and "--nocolor" in asked
    # The window is two dates on the command line, so the clamp shows up as the span
    # between them rather than as a number in argv.
    assert asked[-2:] != clamped[-2:]


def test_agenda_registers_one_read_tool_into_the_coding_toolset():
    from agenda import tool as agenda_tool

    ctx = FakeCtx()
    agenda_tool.register(ctx)

    assert sorted(ctx.tools) == ["calendar_agenda"]
    assert ctx.tools["calendar_agenda"]["toolset"] == "coding"


# A python-shaped PATH is not the tool's PATH -------------------------------------------
# The gateway runs with PYTHONPATH pointing at Hermes' tree and a pm venv for python 3.14.
# gcalcli is a Nix script for 3.13, so it inherited that and died at import:
#   ImportError: cannot import name 'ArgsKwargs' from 'pydantic_core._pydantic_core'
# Reproduced and then fixed by stripping the variable, which is what the Makefile already
# does for every venv invocation ("PYTHONPATH outranks a venv's site-packages").

ENV_PROBE = """#!/usr/bin/env python3
import json, os, sys
json.dump({k: os.environ.get(k) for k in ("PYTHONPATH", "PYTHONHOME")},
          open(os.environ["ENV_PROBE_OUT"], "w"))
sys.stdout.write("[]")
"""


@pytest.fixture
def env_probe(tmp_path, monkeypatch):
    probe = tmp_path / "probe"
    probe.write_text(ENV_PROBE)
    probe.chmod(probe.stat().st_mode | stat.S_IEXEC)
    out = tmp_path / "env.json"
    monkeypatch.setenv("ENV_PROBE_OUT", str(out))
    monkeypatch.setenv("PYTHONPATH", "/nix/store/some-3.14-venv/site-packages")
    monkeypatch.setenv("PYTHONHOME", "/nix/store/some-python")
    return {"bin": str(probe), "out": out}


def test_gcalcli_does_not_inherit_the_gateways_python_path(env_probe):
    """It is a Nix script for its own interpreter; Hermes' PYTHONPATH makes it import the
    wrong pydantic_core and die before it reads a single event."""
    from agenda import gcalcli, settings as agenda_settings
    cfg = agenda_settings._merge(agenda_settings.DEFAULTS, {"bin": env_probe["bin"]})

    gcalcli.agenda(7, cfg)

    assert json.loads(env_probe["out"].read_text()) == {"PYTHONPATH": None, "PYTHONHOME": None}


def test_notmuch_does_not_inherit_it_either(env_probe):
    """notmuch is a compiled binary and survives it today. Stripped anyway: the next tool
    this package shells out to will not be, and one rule is cheaper than remembering."""
    cfg = mail_settings._merge(mail_settings.DEFAULTS, {"bin": env_probe["bin"]})

    notmuch.search("date:7d..", 3, cfg)

    assert json.loads(env_probe["out"].read_text()) == {"PYTHONPATH": None, "PYTHONHOME": None}


# ── the corpus ──────────────────────────────────────────────────────────────────
#
# No fake binary here: the corpus has no index and no helper process. What is tested is the
# answer's SHAPE (a search never carries a transcript, a record arrives in parts), the one
# path that takes input from a model, and the claim in the manifest: read-only by
# construction.

RECORD = """---
title: "Spotkanie KPITech"
id: 20261218-1430
source: recorder
device: vandilion-mini
started: 2026-12-18T14:30:00
ended: 2026-12-18T15:12:00
seconds: 2520.0
voice_activated: false
files:
  - {name: "R20261218-143000.WAV", start: "14:30:00", seconds: 2520.0}
model: ggml-large-v3-turbo-q8_0.bin
transcribed: 2026-12-18T19:00:00
---
Marek mówił, że przegląd Żabki trzeba zrobić do piątego.
Potem rozmawialiśmy o kampanii ad-hoc i o kodach operacji.
"""

OTHER = """---
title: ""
id: 20261217-0900
source: recorder
started: 2026-12-17T09:00:00
seconds: 120.0
---
Zupełnie inna rozmowa, o niczym.
"""


@pytest.fixture
def corpus_root(tmp_path, monkeypatch):
    root = tmp_path / "corpus"
    (root / "2026" / "12" / "18").mkdir(parents=True)
    (root / "2026" / "12" / "18" / "1430.md").write_text(RECORD, encoding="utf-8")
    (root / "2026" / "12" / "17").mkdir(parents=True)
    (root / "2026" / "12" / "17" / "0900.md").write_text(OTHER, encoding="utf-8")
    monkeypatch.setenv("TRISMEGISTOS_CORPUS_CONFIG", str(tmp_path / "corpus.yaml"))
    (tmp_path / "corpus.yaml").write_text(f"root: {root}\nchars: 60\n", encoding="utf-8")
    return root


def reader():
    from corpus.tool import Reader

    return Reader()


def test_corpus_search_finds_a_record_by_a_word_from_it(corpus_root):
    answer = json.loads(reader().search({"query": "kampanii"}))
    assert [r["id"] for r in answer["records"]] == ["20261218-1430"]
    assert answer["records"][0]["title"] == "Spotkanie KPITech"


def test_corpus_search_ignores_case_and_polish_diacritics(corpus_root):
    assert json.loads(reader().search({"query": "zabki"}))["count"] == 1


def test_corpus_search_requires_every_term(corpus_root):
    assert json.loads(reader().search({"query": "kampanii niczym"}))["count"] == 0


def test_corpus_search_never_returns_the_transcript(corpus_root):
    """The one thing decision 0007 says must not leave the corpus is its content. A search
    answer carries the lines that matched and the record's own description of itself."""
    answer = json.loads(reader().search({"query": "Marek"}))
    hit = answer["records"][0]
    assert hit["matches"] == ["Marek mówił, że przegląd Żabki trzeba zrobić do piątego."]
    assert "Potem rozmawialiśmy" not in json.dumps(answer, ensure_ascii=False)


def test_an_empty_query_is_the_most_recent_records_newest_first(corpus_root):
    answer = json.loads(reader().search({}))
    assert [r["id"] for r in answer["records"]] == ["20261218-1430", "20261217-0900"]
    assert "matches" not in answer["records"][0]


def test_corpus_search_bounds_the_count_whatever_was_asked_for(corpus_root):
    assert json.loads(reader().search({"limit": 10_000}))["count"] <= \
        corpus_settings.DEFAULTS["max_limit"]


def test_a_store_that_is_not_there_is_explained_rather_than_raised(tmp_path, monkeypatch):
    monkeypatch.setenv("TRISMEGISTOS_CORPUS_CONFIG", str(tmp_path / "corpus.yaml"))
    (tmp_path / "corpus.yaml").write_text(f"root: {tmp_path / 'absent'}\n", encoding="utf-8")
    answer = json.loads(reader().search({"query": "cokolwiek"}))
    assert answer["count"] == 0 and "nie ma jeszcze korpusu" in answer["note"]


def test_corpus_show_hands_one_record_over_in_parts(corpus_root):
    """`chars: 60` in the fixture: an hour of speech is ~50,000 characters, and a silent
    truncation would let a model summarise the first slice as the conversation."""
    first = json.loads(reader().show({"id": "20261218-1430"}))
    assert first["part"] == 1 and first["parts"] > 1
    assert first["text"].startswith("Marek mówił")
    second = json.loads(reader().show({"id": "20261218-1430", "part": 2}))
    assert second["text"] and second["text"] != first["text"]


def test_corpus_show_clamps_a_part_nobody_has(corpus_root):
    answer = json.loads(reader().show({"id": "20261218-1430", "part": 99}))
    assert answer["part"] == answer["parts"]


def test_corpus_show_refuses_an_identifier_that_is_not_one(corpus_root):
    for bad in ["../../../etc/passwd", "2026/12/18/1430", "20261218-1430/../../../x", ""]:
        answer = json.loads(reader().show({"id": bad}))
        assert "error" in answer, bad


def test_a_symlink_out_of_the_store_is_not_a_record(corpus_root, tmp_path):
    """The identifier cannot carry a path, so the remaining way out is a link somebody put in
    the store. `record_path` resolves before it compares."""
    secret = tmp_path / "secret.md"
    secret.write_text("---\ntitle: \"nie dla modelu\"\n---\ntajne\n", encoding="utf-8")
    day = corpus_root / "2026" / "12" / "16"
    day.mkdir(parents=True)
    (day / "1200.md").symlink_to(secret)
    assert store.record_path(corpus_root, "20261216-1200") is None


def test_reading_the_corpus_changes_nothing_in_it(corpus_root):
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns)
              for p in corpus_root.rglob("*.md")}
    reader().search({"query": "Marek"})
    reader().show({"id": "20261218-1430"})
    after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in corpus_root.rglob("*.md")}
    assert before == after


def test_no_code_path_in_the_corpus_plugin_can_write():
    """Read-only BY CONSTRUCTION is a claim about the source, so the source is what is
    checked: a future edit that adds a write has to delete this test to pass."""
    import corpus

    forbidden = {"write_text", "write_bytes", "unlink", "rename", "replace", "mkdir",
                 "rmdir", "touch", "remove", "rmtree", "symlink_to", "chmod", "run",
                 "Popen", "system"}
    for module in Path(corpus.__file__).parent.glob("*.py"):
        tree = ast.parse(module.read_text(encoding="utf-8"))
        called = {node.func.attr for node in ast.walk(tree)
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)}
        assert not called & forbidden, f"{module.name} calls {called & forbidden}"
        opened = [node for node in ast.walk(tree)
                  if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "open"]
        for node in opened:
            mode = next((a.value for a in node.args
                         if isinstance(a, ast.Constant) and isinstance(a.value, str)), "r")
            keyword = next((kw.value.value for kw in node.keywords if kw.arg == "mode"), mode)
            assert "r" in str(keyword) and "+" not in str(keyword), \
                f"{module.name} opens with {keyword!r}"


def test_the_corpus_registers_its_two_read_tools_into_the_coding_toolset():
    import corpus

    ctx = FakeCtx()
    corpus.register(ctx)
    assert list(ctx.tools) == ["corpus_search", "corpus_show"]
    assert {kw["toolset"] for kw in ctx.tools.values()} == {"coding"}
