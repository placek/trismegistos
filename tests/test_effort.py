"""The effort shim's own behaviour: the judge, and asking it once per turn.

The CJK ban that rides on the same requests is `tests/test_no_cjk.py`; what is here is the
dial -- when the judge runs, and what happens when it cannot.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def shim(tmp_path, monkeypatch):
    """effort/server.py loaded by path, with its caches cleared and no table on disk."""
    spec = importlib.util.spec_from_file_location("effort_server_dial", ROOT / "effort" / "server.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["effort_server_dial"] = mod
    spec.loader.exec_module(mod)
    presets = tmp_path / "presets.ini"
    presets.write_text("[*]\njinja = true\n\n[orchestrator]\nmodel = /models/Q-mtp.gguf\n")
    (tmp_path / "biases").mkdir()
    monkeypatch.setattr(mod, "PRESETS", presets)
    monkeypatch.setattr(mod, "BIAS_DIR", tmp_path / "biases")
    monkeypatch.setattr(mod, "_biases", None)
    monkeypatch.setattr(mod, "_bias_pairs", None)
    mod._verdicts.clear()
    return mod


def _turn(text: str) -> dict:
    return {"model": "orchestrator", "messages": [{"role": "user", "content": text}]}


def test_the_judge_is_asked_once_per_turn_not_once_per_request(shim, monkeypatch):
    """A turn is ~11 requests, measured over 399 real turns in the journal: every tool-call
    round trip carries the same last user message. The judge's answer cannot change across
    them -- that stability is why the turn key can join a ledger row -- so asking again was
    0.146 s of recomputing a known number, 0.192 s against a 0.046 s no-judge floor per
    repeat request. Cached it lands on the floor at 0.044 s
    (docs/log/2026-12-28-asking-the-judge-once.md)."""
    asked = []

    def fake_effort_for(body):
        asked.append((body.get("messages") or [{}])[-1].get("content"))
        return "xhigh", "P(hard)=0.9 >= 0.5"

    monkeypatch.setattr(shim, "effort_for", fake_effort_for)
    for _ in range(5):
        assert shim.decide(_turn("refactor the routing plugin")).actual == "xhigh"
    assert asked == ["refactor the routing plugin"], "the judge ran more than once for one turn"

    shim.decide(_turn("a different turn entirely"))
    assert len(asked) == 2, "a different turn must get its own verdict"


def test_a_turn_with_no_key_is_never_cached(shim, monkeypatch):
    """Every keyless request would otherwise collide on the empty string and inherit a
    verdict from an unrelated one."""
    asked = []
    monkeypatch.setattr(shim, "effort_for", lambda body: (asked.append(1), ("medium", "x"))[1])
    for _ in range(3):
        shim.decide({"model": "orchestrator", "messages": [{"role": "assistant", "content": "hi"}]})
    assert len(asked) == 3


def test_the_verdict_cache_is_bounded(shim, monkeypatch):
    monkeypatch.setattr(shim, "effort_for", lambda body: ("medium", "x"))
    for i in range(shim._VERDICT_CAP + 20):
        shim.decide(_turn(f"turn number {i}"))
    assert len(shim._verdicts) == shim._VERDICT_CAP


def test_the_judge_warms_in_the_background_and_a_dead_judge_still_proxies(shim, monkeypatch):
    """Here because this is where `effort/server.py` is already loaded.

    `warm_judge` exists so the first turn after a restart does not pay Laya's cold
    `Router(preload=True)` build -- 8.4 s measured with the orchestrator waiting, 5.6 s at
    startup now, off the critical path. It must never take the shim down with it: a box
    with no `effort/.venv` has no torch, and that shim still has to forward every request.
    """
    import threading

    calls = []

    def boom():
        calls.append(1)
        raise RuntimeError("no torch here")

    monkeypatch.setattr(shim, "judge", boom)
    shim.warm_judge()                       # must not raise, here or in the thread
    for thread in threading.enumerate():
        if thread.name == "judge-warmup":
            thread.join(timeout=20)
    assert calls == [1], "the warm-up never tried to build the judge"
    source = (ROOT / "effort" / "server.py").read_text()
    assert 'if MODE == "auto":' in source, (
        "a fixed-effort shim must not warm a judge it never asks: that is the promise that "
        "keeps torch out of the fixed modes")


