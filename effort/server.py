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

It also answers POST /judge, which is not a proxy route: it exposes the Laya instance
this process already has preloaded so other things can ask it task-scoped questions
without their own 5.6 GB of torch. The escalation plugin uses it to ask whether a task
a local attempt already failed is beyond the local model. One Router, two scopes; see
effort/laya_judge.py.

Only low, medium and xhigh exist. llama.cpp accepts minimal, high and max as well and
Qwen's template raises on them, so a wrong value here fails every request instead of
quietly doing less; the check at import time is deliberate.

    python server.py          serve on $EFFORT_PORT (8090)
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Qwen3.8's template knows these three and raises on anything else.
LEVELS = ("low", "medium", "xhigh")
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

if MODE not in LEVELS and MODE != "auto":
    raise SystemExit(f"EFFORT={MODE!r}: expected auto or one of {', '.join(LEVELS)}")

_judge = None
_judge_lock = threading.Lock()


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

    def _judge_request(self, raw: bytes) -> None:
        """POST /judge {"question": ..., "state": ...} -> {"p", "threshold", "over"}.

        Ours to answer, not upstream's: llama.cpp has no such route. Errors are 4xx/503
        with a readable reason rather than a traceback, because the caller is a plugin
        deciding whether to propose spending quota and a stack trace tells it nothing.
        """
        try:
            body = json.loads(raw) if raw else {}
        except ValueError:
            self._send(400, {"error": "body is not JSON"})
            return
        question = str(body.get("question") or "").strip()
        state = str(body.get("state") or "").strip()
        if not question or not state:
            self._send(400, {"error": 'expected {"question": "<name>", "state": "<text>"}'})
            return
        try:
            from laya_judge import QUESTIONS, THRESHOLDS
        except ImportError as exc:
            # A shim running a fixed EFFORT may have no venv at all; say so plainly.
            self._send(503, {"error": f"Laya is not available in this process: {exc}. "
                                      "Start the shim from effort/.venv (make effort-run)."})
            return
        if question not in QUESTIONS:
            self._send(400, {"error": f"no such question: {question!r}",
                             "questions": sorted(QUESTIONS)})
            return
        try:
            p = judge().ask(question, state)
        except Exception as exc:  # noqa: BLE001 - the caller gets a reason, not a traceback
            self._send(503, {"error": f"{type(exc).__name__}: {exc}"})
            return
        threshold = THRESHOLDS[question]
        sys.stderr.write(f"judge {question}: p={p:.3f} threshold={threshold}\n")
        self._send(200, {"question": question, "p": round(p, 4), "threshold": threshold,
                         "over": p >= threshold})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if 0 < length <= MAX_BODY else b""
        if self.path.rstrip("/") == "/judge":
            self._judge_request(raw)
            return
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
            effort, why = effort_for(body)
        except Exception as exc:                       # noqa: BLE001 - never fail a turn over the dial
            effort, why = "xhigh", f"judge failed ({type(exc).__name__}: {exc})"
        kwargs = body.get("chat_template_kwargs")
        if not isinstance(kwargs, dict):
            kwargs = {}
        kwargs["reasoning_effort"] = effort
        body["chat_template_kwargs"] = kwargs
        self._effort = effort
        # The turn key makes this line joinable to the outcome ledger: without it the
        # decision here is a rate, not a fact we can read off per attempt.
        tkey = turn_key(body.get("messages") or [])
        sys.stderr.write(f"effort={effort} turn={tkey} ({why})\n")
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
    try:
        server.serve_forever()
    except KeyboardInterrupt:          # run in the foreground on purpose; Ctrl-C is how it stops
        sys.stderr.write("\nstopped\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
