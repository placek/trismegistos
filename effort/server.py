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
"""
from __future__ import annotations

import errno
import json
import os
import sys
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


def effort_for(body: dict) -> tuple[str, str]:
    """The effort for this request, and why -- the reason is logged, never sent."""
    if MODE != "auto":
        return MODE, "fixed"
    global _judge
    if _judge is None:
        from laya_judge import LayaEffort  # deferred: fixed modes need no torch
        _judge = LayaEffort()
    return _judge.effort(body.get("messages") or [])


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    _effort = ""        # set per request, reported back as X-Effort

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.command, fmt % args))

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
            self.send_response(502)
            payload = json.dumps({"error": f"llama.cpp at {UPSTREAM} is not answering: {exc}"}).encode()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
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

    def do_POST(self):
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
            effort, why = effort_for(body)
        except Exception as exc:                       # noqa: BLE001 - never fail a turn over the dial
            effort, why = "xhigh", f"judge failed ({type(exc).__name__}: {exc})"
        kwargs = body.get("chat_template_kwargs")
        if not isinstance(kwargs, dict):
            kwargs = {}
        kwargs["reasoning_effort"] = effort
        body["chat_template_kwargs"] = kwargs
        self._effort = effort
        sys.stderr.write(f"effort={effort} ({why})\n")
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
