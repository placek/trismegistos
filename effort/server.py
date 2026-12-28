"""Per-task reasoning effort for the orchestrator, by injection.

    Hermes ──► this shim (127.0.0.1:8090) ──► llama.cpp router (127.0.0.1:8088)

Qwen3.8's chat template reads `reasoning_effort` out of `chat_template_kwargs`, but
nothing in Hermes can put it there: a custom_providers entry in profile/config.yaml
carries name, base_url, model, models and api_key_env and no request parameters, which
is what the "Hermes sends no thinking switch to a custom provider" comment in
llama/presets.ini is about. The routing plugin only reaches the template because it
makes its own HTTP call (judge.py passes enable_thinking the same way).

So the dial lives here instead: point model.base_url at this shim, and every
/v1/chat/completions on the way through gets an effort. Everything else is forwarded
untouched, bytes in and bytes out, including streamed responses.

    EFFORT=xhigh|medium|low   one fixed value for every request -- the A/B instrument
    EFFORT=auto               ask Laya per request (needs effort/laya_judge.py's deps)

Only low, medium and xhigh exist. llama.cpp accepts minimal, high and max as well and
Qwen's template raises on them, so a wrong value here fails every request instead of
quietly doing less; the check at import time is deliberate.

    python server.py          serve on $EFFORT_PORT (8090)

It is also the one place a **logit_bias** reaches the model. The Qwen models drift into
CJK mid-answer and break the projects they write; `scripts/gen_no_cjk.py` writes a table of
those tokens per GGUF to `biases/<gguf stem>.json`, and every chat completion through here
gets the table for the model it names (presets.ini maps the name to the GGUF). A bias the
caller sent itself is kept and wins on the same token. No table for a model means no bias
and one line on stderr, never a failed turn.
"""
from __future__ import annotations

import configparser
import errno
import hashlib
import json
import os
import sys
import threading
import time
from collections import OrderedDict
import urllib.error
import urllib.request
from pathlib import Path
from typing import NamedTuple
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Qwen3.8's template knows these three and raises on anything else.
LEVELS = ("low", "medium", "xhigh")
# One mode below all of them. `low` is NOT the floor: the template reads two keys out of
# chat_template_kwargs, and measured against the live model on this host --
#   reasoning_effort=low   -> 155 chars of reasoning, 52 completion tokens
#   enable_thinking=false  ->   0 chars,              24 completion tokens
# -- so a turn whose answer is spoken aloud pays about twice the latency for thinking
# nobody hears. buddy's llm-proxy found the same numbers first and took the same road.
# Not a LEVEL, because it is not one: it reaches the template through a different key, and
# putting it in LEVELS would offer it to the Laya judge, which has no opinion about it.
NO_THINK = "none"
MODES = (*LEVELS, NO_THINK)
UPSTREAM = os.environ.get("LLAMA_URL", "http://127.0.0.1:8088").rstrip("/")
MODE = os.environ.get("EFFORT", "xhigh").strip().lower()
PORT = int(os.environ.get("EFFORT_PORT", "8090"))
MAX_BODY = 32 << 20  # a 128k-token context of JSON, with room to spare
# Headers that describe this hop and must not be replayed on the next one.
HOP = {"connection", "keep-alive", "transfer-encoding", "te", "trailer", "upgrade",
       "proxy-authorization", "proxy-authenticate"}
# On the way out, Content-Length is ours to recompute (the body may have grown by a
# chat_template_kwargs key) and Host belongs to the next hop. On the way back it is
# the opposite: dropping the response's Content-Length without putting a
# Transfer-Encoding in its place leaves the client with no end-of-body at all, so it
# reads until it times out. Two sets, because the same header is not hop-by-hop in
# both directions.
HOP_OUT = HOP | {"content-length", "host"}

if MODE not in MODES and MODE != "auto":
    raise SystemExit(f"EFFORT={MODE!r}: expected auto or one of {', '.join(MODES)}")

_judge = None
_judge_lock = threading.Lock()

_ROOT = Path(__file__).resolve().parent.parent
BIAS_DIR = Path(os.environ.get("LOGIT_BIAS_DIR") or _ROOT / "biases")
PRESETS = Path(os.environ.get("LLAMA_PRESETS") or _ROOT / "llama" / "presets.ini")
_biases: dict | None = None
_bias_pairs: dict | None = None
# The judge's verdict for a turn, keyed by turn_key. A turn is not one request: measured
# over 399 real turns in the journal it is ~11, because every tool-call round trip is
# another request carrying the same last user message -- and the judge was re-deciding the
# same question each time at ~0.146 s a go. Bounded, because a long-lived shim would
# otherwise hold every turn it ever saw.
_verdicts: "OrderedDict[str, tuple[str, str]]" = OrderedDict()
_verdict_lock = threading.Lock()
_VERDICT_CAP = 64
_bias_lock = threading.Lock()


def _model_stems(presets: Path) -> dict:
    """Preset section (the name a client sends as `model`) -> the GGUF's file stem."""
    cfg = configparser.ConfigParser(interpolation=None, comment_prefixes=(";", "#"),
                                    inline_comment_prefixes=(";",), strict=False)
    try:
        cfg.read(presets, encoding="utf-8")
    except (OSError, configparser.Error) as exc:
        sys.stderr.write(f"logit_bias: cannot read {presets}: {exc}\n")
        return {}
    return {name: Path(cfg[name]["model"]).stem
            for name in cfg.sections() if cfg[name].get("model")}


def biases() -> dict:
    """Model name -> {token id (str): bias}, read once. A model with no file is absent."""
    global _biases
    with _bias_lock:
        if _biases is None:
            table = {}
            for name, stem in _model_stems(PRESETS).items():
                path = BIAS_DIR / f"{stem}.json"
                try:
                    table[name] = {str(k): v for k, v in json.loads(path.read_text()).items()}
                    sys.stderr.write(f"logit_bias: {name} -> {path.name}, "
                                     f"{len(table[name])} tokens banned\n")
                except FileNotFoundError:
                    sys.stderr.write(f"logit_bias: no {path} -- {name} runs WITHOUT the CJK "
                                     f"ban (make cjk-bias)\n")
                except (OSError, ValueError, AttributeError) as exc:
                    sys.stderr.write(f"logit_bias: {path} unreadable ({exc}); {name} unbiased\n")
            _biases = table
        return _biases


def bias_pairs() -> dict:
    """The same tables as ``[[token id, bias], ...]``, built once.

    The shape is not cosmetic. Measured against the pinned llama.cpp on 2026-12-25, same
    ban, same body, same count: 65,932 entries as a JSON **object** cost 4.40-4.67 s per
    request before a single token is generated, and as a **list of pairs** 0.09 s, against
    a 0.05 s floor with no bias at all. Decoding is unaffected either way -- the cost is
    the server turning the object into its own table, once per request. So the map is what
    the file on disk holds, because a map is what is natural to generate and to diff, and
    the list is what goes on the wire.
    """
    tables = biases()                      # takes the lock itself; do not hold it here
    global _bias_pairs
    with _bias_lock:
        if _bias_pairs is None:
            _bias_pairs = {name: [[int(k), v] for k, v in t.items()]
                           for name, t in tables.items()}
        return _bias_pairs


def apply_bias(body: dict) -> int:
    """Merge the model's table into ``body["logit_bias"]``; returns how many entries it
    added. The caller's own entries are kept and win, and what goes out is always the list
    shape (``bias_pairs``) whatever shape the caller used."""
    table = biases()
    name = body.get("model")
    if name not in table and len(table) == 1:
        name = next(iter(table))           # one model behind the router: it is that one
    ours = table.get(name)
    if not ours:
        return 0
    pairs = bias_pairs()[name]
    theirs = body.get("logit_bias")
    if isinstance(theirs, list):
        seen = {str(pair[0]) for pair in theirs if isinstance(pair, (list, tuple)) and pair}
        add = [p for p in pairs if str(p[0]) not in seen]
        body["logit_bias"] = theirs + add
        return len(add)
    if isinstance(theirs, dict):
        # The caller's object becomes pairs too, so one request never carries both shapes.
        # A key that is not a token id is left to the server to reject, in the shape it
        # came in: silently dropping a caller's bias would be worse than forwarding it.
        try:
            mine = [[int(k), v] for k, v in theirs.items()]
        except (TypeError, ValueError):
            merged = {**ours, **{str(k): v for k, v in theirs.items()}}
            body["logit_bias"] = merged
            return len(merged) - len(theirs)
        seen = {str(k) for k in theirs}
        add = [p for p in pairs if str(p[0]) not in seen]
        body["logit_bias"] = mine + add
        return len(add)
    body["logit_bias"] = list(pairs)       # a copy: the cache outlives the request
    return len(pairs)


def warm_judge() -> None:
    """Build the judge before a turn needs it, in `auto` mode only.

    `Router(preload=True)` loads a 421M checkpoint, and measured on this box the first
    request after a restart paid 8.4 s of it with the orchestrator waiting -- a cost that
    is per process, not per turn, and therefore belongs at startup rather than in the first
    answer somebody is waiting for.

    In a thread, and never fatal: a shim that cannot build a judge must still proxy, which
    is the same promise `judge()` keeps by deferring the import. A request that arrives
    mid-build waits on the one lock rather than starting a second Router, so the worst case
    is the old behaviour and never two models.
    """
    def build() -> None:
        started = time.monotonic()
        try:
            judge()
        except Exception as exc:       # noqa: BLE001 - a dead judge must not kill the proxy
            sys.stderr.write(f"judge: warm-up failed ({exc}); the first turn will build it\n")
        else:
            sys.stderr.write(f"judge: warm in {time.monotonic() - started:.1f}s\n")

    threading.Thread(target=build, daemon=True, name="judge-warmup").start()


def judge():
    """The one Laya instance, built on first use. Deferred so the fixed effort modes
    never need torch, and so a shim started without the venv still proxies.

    Locked because this is a ThreadingHTTPServer: an unguarded check-then-set lets two
    requests arriving together each build a Router, and a second 421M model is both 2.4 GB
    of RAM and a second ~16 s cold load while the orchestrator waits.
    """
    global _judge
    with _judge_lock:
        if _judge is None:
            from laya_judge import LayaJudge
            _judge = LayaJudge()
        return _judge


# Off-policy exploration (ticket 03). The greedy policy observes every turn at exactly one
# effort -- the one it picked -- so the ledger can bucket pass rate either side of the
# threshold and still never show what the OTHER effort would have done. A fraction of turns
# deliberately take the other level to produce that second column.
#
# Off by default, and deliberately so: an explored turn runs real work at a non-greedy
# effort, so a hard task can fail because of the experiment rather than the model. Turning
# it on is a human decision.
EXPLORE = float(os.environ.get("EFFORT_EXPLORE", "0") or 0)
if not 0.0 <= EXPLORE <= 1.0:
    raise SystemExit(f"EFFORT_EXPLORE={EXPLORE!r}: expected a fraction between 0 and 1")
# Keyed on the turn, not the clock: the same turn must get the same verdict however often
# it is replayed, or `make test` could not reproduce a decision and a retried turn would
# silently change effort mid-task. The seed is what lets a run be repeated or varied.
EXPLORE_SEED = os.environ.get("EFFORT_EXPLORE_SEED", "trismegistos")
# The live set the flip moves between. `low` is not in it: the greedy policy never picks
# low, so flipping into it would compare against a level the policy would never choose.
EXPLORE_PAIR = ("medium", "xhigh")


def explore(greedy: str, tkey: str) -> tuple[str, bool]:
    """The effort this turn actually runs at, and whether that deviated from the greedy
    pick. A flip, not a random level: the other member of the live pair is the clean A/B.

    Returns the greedy pick untouched when the knob is off, when the turn has no key to be
    deterministic on, or when the greedy pick is outside the pair -- a fixed-mode `low`
    has no counterfactual this experiment is asking about.
    """
    if EXPLORE <= 0 or not tkey or greedy not in EXPLORE_PAIR:
        return greedy, False
    digest = hashlib.sha256(f"{EXPLORE_SEED}:{tkey}".encode("utf-8")).digest()
    draw = int.from_bytes(digest[:8], "big") / float(1 << 64)
    if draw >= EXPLORE:
        return greedy, False
    other = EXPLORE_PAIR[0] if greedy == EXPLORE_PAIR[1] else EXPLORE_PAIR[1]
    return other, True


class Decision(NamedTuple):
    """One turn's effort decision, and everything `make report` has to join it on.

    `actual` is what the turn runs at; `greedy` is what the policy would have picked. They
    differ exactly when `explored` -- which is the whole point, since without the pair the
    report cannot tell an experiment from a policy that chose differently, and the
    on-policy pass rate would quietly absorb the exploration it exists to be compared with.
    """

    actual: str
    greedy: str
    explored: bool
    turn_key: str
    why: str

    def log_line(self) -> str:
        """`effort=<level> turn=<key> (<why>)` first, unchanged: scripts/report.py matches
        those two adjacently, so the new fields go after the reason rather than between
        them. Rearranging the prefix would unread every line already in the journal."""
        flag = "true" if self.explored else "false"
        return (f"effort={self.actual} turn={self.turn_key} ({self.why})"
                f" greedy={self.greedy} explored={flag}")


def decide(body: dict) -> Decision:
    """The greedy pick, the exploration flip, and the key that joins them to an outcome.

    The turn key is computed FIRST: the flip is derived from it (a turn with no key cannot
    be explored deterministically), and so is the verdict cache below -- the judge is asked
    once per turn rather than once per request.
    """
    tkey = turn_key(body.get("messages") or [])
    greedy, why = cached_verdict(tkey, body)
    actual, explored = explore(greedy, tkey)
    return Decision(actual=actual, greedy=greedy, explored=explored, turn_key=tkey, why=why)


def cached_verdict(tkey: str, body: dict) -> tuple[str, str]:
    """`effort_for` once per turn key, not once per request.

    A turn's last user message does not change while the agent works through its tool
    calls, which is exactly why the key is stable enough to join a ledger row to -- so the
    judge's answer cannot change either, and asking it again is 0.146 s of recomputing a
    number already known. Measured against the no-judge floor: 0.192 s per repeat request
    with the judge, 0.046 s without it.

    The verdict is cached, never the flip: `explore` stays per request and derives from the
    key, so exploration is unchanged. A turn with no key (no user message) is not cached,
    because every such request would collide on the empty string.
    """
    if not tkey:
        return effort_for(body)
    with _verdict_lock:
        hit = _verdicts.get(tkey)
        if hit is not None:
            _verdicts.move_to_end(tkey)
            return hit
    verdict = effort_for(body)              # outside the lock: this can take 150 ms
    with _verdict_lock:
        _verdicts[tkey] = verdict
        _verdicts.move_to_end(tkey)
        while len(_verdicts) > _VERDICT_CAP:
            _verdicts.popitem(last=False)
    return verdict


def template_kwargs(effort: str) -> dict:
    """What this effort looks like inside ``chat_template_kwargs``.

    Two keys, one choice: a LEVEL is `reasoning_effort`, and `none` is
    `enable_thinking: false`. Never both -- sending a level alongside it would have the
    template think at that level, which is the thing `none` exists not to do.
    """
    if effort == NO_THINK:
        return {"enable_thinking": False}
    return {"reasoning_effort": effort}


def effort_for(body: dict) -> tuple[str, str]:
    """The effort for this request, and why -- the reason is logged, never sent."""
    if MODE != "auto":
        return MODE, "fixed"
    return judge().effort(body.get("messages") or [])


# Must match effort/laya_judge.TAIL_CHARS: the turn key is the sha256 of the last user
# turn's tail, and the ledger (escalate/outcomes.turn_key) joins on it, so both sides
# must normalize identically or the join silently finds nothing.
_TURN_TAIL = 3000


def _last_user_turn(messages: list) -> str:
    """The last user turn, normalized the way laya_judge.state() does -- WITHOUT building
    the Router. The fixed effort modes have no Laya, but every request still needs a turn
    key to be joined to, so this must not depend on the judge (and must not import it,
    which is what keeps the fixed modes stdlib-only)."""
    for message in reversed(messages or []):
        if not isinstance(message, dict) or message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            text = content
        elif isinstance(content, list):   # the content-parts shape
            text = "\n".join(p.get("text", "") for p in content if isinstance(p, dict))
        else:
            continue
        if text.strip():
            return text.strip()[-_TURN_TAIL:]
    return ""


def turn_key(messages: list) -> str:
    """The join key the ledger row carries for this turn (escalate/outcomes.turn_key)."""
    turn = _last_user_turn(messages)
    return hashlib.sha256(turn.encode("utf-8")).hexdigest()[:16] if turn else ""


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    _effort = ""        # set per request, reported back as X-Effort
    _banned = 0         # logit_bias entries this shim added, reported as X-Logit-Bias

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.command, fmt % args))

    def _send(self, code: int, body: dict) -> None:
        """A JSON response of our own, for the routes this shim answers rather than
        proxies. Content-Length always set: see HOP_OUT on why a body with neither that
        nor chunked framing hangs the client."""
        payload = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _forward(self, body: bytes | None) -> None:
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP_OUT}
        if body is not None:
            headers["Content-Length"] = str(len(body))
        req = urllib.request.Request(UPSTREAM + self.path, data=body,
                                     headers=headers, method=self.command)
        try:
            resp = urllib.request.urlopen(req, timeout=None)
        except urllib.error.HTTPError as exc:          # upstream said no; relay it verbatim
            resp = exc
        except (urllib.error.URLError, OSError) as exc:
            self._send(502, {"error": f"llama.cpp at {UPSTREAM} is not answering: {exc}"})
            return
        with resp:
            # Content-Length is kept when upstream sent one, and chunked framing is
            # added when it did not (a streamed completion). One or the other must be
            # present or the client never learns the body ended.
            chunked = resp.headers.get("Content-Length") is None
            self.send_response(resp.status)
            for k, v in resp.headers.items():
                if k.lower() not in HOP:
                    self.send_header(k, v)
            if chunked:
                self.send_header("Transfer-Encoding", "chunked")
            # The level this request was given. Nothing downstream reads it, but it is the
            # only way to see from outside that the shim injected anything at all: the
            # value the caller sent is replaced, so a probe cannot tell by sending one.
            if self._effort:
                self.send_header("X-Effort", self._effort)
            if self._banned:
                self.send_header("X-Logit-Bias", str(self._banned))
            self.end_headers()
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                # Token-by-token SSE must reach Hermes as it arrives, not at the end.
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk) if chunked else chunk)
                self.wfile.flush()
            if chunked:
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()

    def do_GET(self):
        self._forward(None)

    def do_POST(self):
        self._banned = 0               # one keep-alive connection serves many requests
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if 0 < length <= MAX_BODY else b""
        # Only chat completions carry a template to configure; /v1/models and the rest
        # go through as they came, so this stays a proxy and not a rewriter.
        if not self.path.startswith("/v1/chat/completions") or not raw:
            self._forward(raw or None)
            return
        try:
            body = json.loads(raw)
        except ValueError:
            self._forward(raw)                         # not ours to validate
            return
        try:
            decision = decide(body)
        except Exception as exc:                       # noqa: BLE001 - never fail a turn over the dial
            decision = Decision("xhigh", "xhigh", False, "",
                                f"judge failed ({type(exc).__name__}: {exc})")
        kwargs = body.get("chat_template_kwargs")
        if not isinstance(kwargs, dict):
            kwargs = {}
        kwargs.update(template_kwargs(decision.actual))
        body["chat_template_kwargs"] = kwargs
        self._effort = decision.actual
        try:
            self._banned = apply_bias(body)
        except Exception as exc:                       # noqa: BLE001 - never fail a turn over the ban
            sys.stderr.write(f"logit_bias: not applied ({type(exc).__name__}: {exc})\n")
        # The turn key makes this line joinable to the outcome ledger: without it the
        # decision here is a rate, not a fact we can read off per attempt. greedy and
        # explored are what separate the experiment from the policy.
        sys.stderr.write(decision.log_line() + "\n")
        self._forward(json.dumps(body).encode())


def main() -> int:
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        # The usual cause is the other mode of this same shim: qwen-shim and
        # qwen-laya both default to 8090, and only one of them can serve Hermes.
        raise SystemExit(
            f"port {PORT} is already in use, most likely by another effort shim.\n"
            f"  what has it:   ss -ltnp | grep :{PORT}\n"
            f"  stop that one (Ctrl-C in its terminal), or move this one:\n"
            f"                 make qwen-laya EFFORT_PORT={PORT + 1}\n"
            f"  profile/config.yaml's model.base_url must point at whichever port serves."
        ) from exc
    sys.stderr.write(f"effort shim on :{PORT} -> {UPSTREAM}, EFFORT={MODE}\n")
    biases()                           # load (and report) the CJK tables before the first turn
    if MODE == "auto":                 # and the judge, off the first turn's critical path
        warm_judge()
    try:
        server.serve_forever()
    except KeyboardInterrupt:          # run in the foreground on purpose; Ctrl-C is how it stops
        sys.stderr.write("\nstopped\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
