"""The CJK ban: the table generator, the shim that sends it, and the regex on model output.

The live half (a real model at temperature 1.0) is `make cjk-check`, which needs the GPU
box; it runs here only when TRISMEGISTOS_CJK_LIVE names a shim URL.
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, path: Path):
    """By path, not through sys.path: scripts/ holds a corpus.py that would shadow the
    corpus plugin for every other test module."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gen = _load("gen_no_cjk", ROOT / "scripts" / "gen_no_cjk.py")
cjk_check = _load("cjk_check", ROOT / "scripts" / "cjk_check.py")

ENC = gen._bytes_to_unicode()


def bl(text: str) -> str:
    """A string as byte-level BPE stores it."""
    return "".join(ENC[b] for b in text.encode("utf-8"))


def vocab(*items):
    return [(i, t, normal) for i, (t, normal) in enumerate(items)]


def test_cjk_is_banned_and_polish_ascii_and_typography_are_not():
    v = vocab((bl("中文"), True), (bl("。"), True), (bl("，"), True), (bl("한국"), True),
              (bl("カ"), True), (bl("ą"), True), (bl(" żółw"), True), (bl("def"), True),
              (bl("“"), True), (bl("—"), True), (bl("…"), True), (bl("„"), True),
              ("<|im_start|>", False))
    banned, stats = gen.bans(v, byte_level=True, fragments=False)
    assert banned == [0, 1, 2, 3, 4]
    assert stats["skipped_special"] == 1


def test_a_token_with_a_polish_letter_is_kept_even_beside_cjk():
    banned, stats = gen.bans(vocab((bl("ż中"), True)), byte_level=True, fragments=False)
    assert banned == [] and stats["kept_polish_mixed"] == 1


def test_byte_fragments_only_with_the_flag_and_only_for_e3_to_e9():
    frag = lambda raw: "".join(ENC[b] for b in raw)  # noqa: E731
    v = vocab((frag(b"\xe4\xb8"), True),   # first two bytes of 中
              (frag(b"\xe9"), True),        # lead byte alone
              (frag(b"\xc4"), True),        # Polish lead byte (ą ć ę)
              (frag(b"\xc5"), True),        # Polish lead byte (ł ń ś ź ż)
              (frag(b"\xe2\x80"), True),    # typographic punctuation lead
              (frag(b"\xb8\xad"), True))    # a continuation tail
    assert gen.bans(v, byte_level=True, fragments=False)[0] == []
    assert gen.bans(v, byte_level=True, fragments=True)[0] == [0, 1]


def test_the_table_is_written_as_id_to_minus_100(tmp_path):
    path = gen.write("model-x", [5, 17], tmp_path)
    assert json.loads(path.read_text()) == {"5": -100, "17": -100}


def test_the_presets_name_the_models_to_ban_for(tmp_path):
    presets = tmp_path / "presets.ini"
    presets.write_text("[*]\nflash-attn = on\n\n[orchestrator]\n; a comment\n"
                       "model = /models/Qwen-x.gguf\nctx-size = 8\n")
    assert gen.models_in_presets(presets, Path("/srv/m")) == [Path("/srv/m/Qwen-x.gguf")]


def test_a_tokenizer_json_reads_the_same_way(tmp_path):
    tj = tmp_path / "tokenizer.json"
    tj.write_text(json.dumps({
        "model": {"type": "BPE", "vocab": {bl("中"): 0, bl("ą"): 1, "a": 2}},
        "added_tokens": [{"id": 3, "content": "<|endoftext|>"}],
        "decoder": {"type": "ByteLevel"}}))
    entries, byte_level = gen.vocab_from_tokenizer_json(tj)
    assert byte_level and gen.bans(entries, byte_level, False)[0] == [0]


# -- the shim --------------------------------------------------------------------------

@pytest.fixture
def shim(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("effort_server", ROOT / "effort" / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    presets = tmp_path / "presets.ini"
    presets.write_text("[*]\njinja = true\n\n[orchestrator]\nmodel = /models/Q-mtp.gguf\n")
    (tmp_path / "biases").mkdir()
    (tmp_path / "biases" / "Q-mtp.json").write_text(json.dumps({"10": -100, "11": -100}))
    monkeypatch.setattr(mod, "PRESETS", presets)
    monkeypatch.setattr(mod, "BIAS_DIR", tmp_path / "biases")
    monkeypatch.setattr(mod, "_biases", None)
    monkeypatch.setattr(mod, "_bias_pairs", None)
    return mod


def test_the_shim_adds_the_table_for_the_named_model(shim):
    body = {"model": "orchestrator", "messages": []}
    assert shim.apply_bias(body) == 2
    assert body["logit_bias"] == [[10, -100], [11, -100]]


def test_the_ban_goes_out_as_pairs_whatever_shape_it_was_stored_in(shim):
    """The on-disk table is a map and the wire form is a list, and that is a measurement,
    not a preference: 65,932 entries as a JSON object cost the pinned llama.cpp 4.40-4.67 s
    per request before a token is generated, against 0.09 s for the identical ban as pairs
    (docs/log/2026-12-25-the-shape-of-a-ban.md). A regression here is invisible -- every
    answer is still correct, every turn is just seconds slower."""
    body = {"model": "orchestrator", "messages": []}
    shim.apply_bias(body)
    out = body["logit_bias"]
    assert isinstance(out, list), "the object shape costs seconds per request"
    assert all(isinstance(p, list) and isinstance(p[0], int) for p in out)


def test_the_callers_own_bias_is_kept_and_wins(shim):
    body = {"model": "orchestrator", "logit_bias": {"11": 5, "99": 1}}
    assert shim.apply_bias(body) == 1
    assert body["logit_bias"] == [[11, 5], [99, 1], [10, -100]]
    pairs = {"model": "orchestrator", "logit_bias": [[11, 5]]}
    assert shim.apply_bias(pairs) == 1
    assert pairs["logit_bias"] == [[11, 5], [10, -100]]


def test_a_model_with_no_table_is_forwarded_unbiased(shim, monkeypatch, tmp_path):
    (tmp_path / "biases" / "Q-mtp.json").unlink()
    monkeypatch.setattr(shim, "_biases", None)
    body = {"model": "orchestrator"}
    assert shim.apply_bias(body) == 0 and "logit_bias" not in body


def test_every_shim_mode_sends_the_ban(shim):
    """The fixed shims (buddy's `none`, claudius' `low`) run the same file, so the ban
    rides on every profile without a second copy of the configuration."""
    for unit in ("trismegistos-effort.service.in", "trismegistos-effort-fixed.service.in"):
        assert "effort/server.py" in (ROOT / "systemd" / unit).read_text()


# -- the output regex, and the live check ----------------------------------------------

def test_the_output_regex_catches_cjk_and_passes_polish_and_code():
    assert cjk_check.find_cjk("def f():  # 计算 total") == ["计", "算"]
    assert cjk_check.find_cjk("Zażółć gęślą jaźń — „cytat” … ok") == []
    assert cjk_check.find_cjk('{"title": "zapłacić za żłobek"}') == []


@pytest.mark.skipif(not os.environ.get("TRISMEGISTOS_CJK_LIVE"),
                    reason="needs the model: TRISMEGISTOS_CJK_LIVE=http://127.0.0.1:8090/v1")
def test_the_live_model_writes_no_cjk(tmp_path):
    url = os.environ["TRISMEGISTOS_CJK_LIVE"]
    assert cjk_check.main(["--url", url, "--limit", "3", "--report", str(tmp_path / "r.json")]) == 0


def test_a_request_through_the_shim_reaches_llama_with_the_ban(shim, monkeypatch):
    """End to end over HTTP: what llama.cpp receives, and what the caller is told."""
    import threading
    import urllib.request
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    seen = {}

    class Llama(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            out = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    llama = ThreadingHTTPServer(("127.0.0.1", 0), Llama)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), shim.Handler)
    monkeypatch.setattr(shim, "UPSTREAM", f"http://127.0.0.1:{llama.server_port}")
    for srv in (llama, proxy):
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{proxy.server_port}/v1/chat/completions",
            data=json.dumps({"model": "orchestrator", "tools": [{"type": "function"}],
                             "messages": [{"role": "user", "content": "zażółć"}]}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as resp:
            assert resp.headers["X-Logit-Bias"] == "2"
            assert json.loads(resp.read())["choices"][0]["message"]["content"] == "ok"
    finally:
        llama.shutdown()
        proxy.shutdown()
    assert seen["body"]["logit_bias"] == [[10, -100], [11, -100]]
    assert seen["body"]["messages"][0]["content"] == "zażółć"
    assert seen["body"]["tools"] == [{"type": "function"}]
