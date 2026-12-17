"""The HTTP surface the firmware talks to.

A ``ThreadingHTTPServer`` in a thread rather than asyncio+uvicorn: the stack already runs one
of these in ``effort/server.py``, it adds no dependency, and the device makes four kinds of
request. The handler holds no logic of its own -- it is a translation of HTTP into the window
and the queue in ``device.py``, so that the part worth testing has no socket in it.

The contract is deliberately simpler than buddy's bridge, which the operator allowed by
agreeing the firmware may change:

    POST /turn        wav body        -> 202 accepted | 409 busy | 400 no audio | 413 too big
    GET  /reply                      -> 200 audio/wav + X-Buddy-Rate (once)
                                     -> 204 + X-Buddy-Turn: running | idle
    GET  /clip/<id>                  -> 200 audio/wav + X-Buddy-Rate (once) | 404 expired
    GET  /commands?wait=  seconds    -> 200 {"commands": [...]}, long poll
    POST /telemetry   JSON           -> 200 {"ok": true}
    POST /interrupt                  -> 200 {"ok": true}
    POST /announce    JSON           -> 200 {"spoken": bool, ...} | 400 not an object
    GET  /health                     -> 200 {"ok": true}

Gone from buddy's version, and why: the two-call `/turn` + `/answer` split (one window flag
replaces it), `/audio/{id}` (the reply IS the audio), `/say` and `/text` (test affordances that
belong in a test), and the transcript wake gate (the on-device wake word superseded it).

Added to it, and not for the device: ``POST /announce``. The firmware never calls it. It is
how the rest of the stack -- a hook in a TUI session, a watcher in the gateway, a cron job --
reaches this speaker from a process that has no adapter in it, which is every process but one.
The policy it feeds is `announcer.Announcer`; this handler only turns a request into a call.
"""
from __future__ import annotations

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional
from urllib.parse import parse_qs, urlsplit

logger = logging.getLogger(__name__)

#: Longest a poll may hold a handler thread. The device asks for 25 (`POLL_WAIT_S`,
#: config.h:314) and cannot usefully ask for more: its own `POLL_TIMEOUT_MS` is a `uint16_t`
#: (config.h:344), so a wait above ~55 s wraps the firmware's timeout rather than extending it.
MAX_POLL_WAIT_S = 55.0


def _poll_seconds(path: str) -> float:
    """``?wait=`` in seconds, clamped. Absent, unparseable or negative means "answer now",
    which is what every caller that is not this firmware wants."""
    raw = (parse_qs(urlsplit(path).query).get("wait") or ["0"])[0]
    try:
        return max(0.0, min(float(raw), MAX_POLL_WAIT_S))
    except ValueError:
        return 0.0


class DeviceAPI:
    """Owns the socket; delegates every decision to the callbacks it is given."""

    def __init__(self, cfg: Dict[str, Any], *, on_turn: Callable[[bytes], bool],
                 on_reply: Callable[[], Optional[Any]], on_commands: Callable[[], list],
                 on_telemetry: Callable[[Dict[str, Any]], None],
                 on_interrupt: Callable[[], None],
                 on_wait: Optional[Callable[[float], None]] = None,
                 is_busy: Optional[Callable[[], bool]] = None,
                 on_clip: Optional[Callable[[str], Optional[Any]]] = None,
                 on_announce: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None) -> None:
        self._cfg = cfg
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._hooks = {"turn": on_turn, "reply": on_reply, "commands": on_commands,
                       "telemetry": on_telemetry, "interrupt": on_interrupt,
                       "wait": on_wait or (lambda _timeout: None),
                       "busy": is_busy or (lambda: False),
                       "clip": on_clip or (lambda _clip_id: None),
                       # Says so rather than 404s: a trigger whose announcements vanish into
                       # a socket that answered 200 is the bug this whole path exists to avoid.
                       "announce": on_announce or (lambda _payload: {
                           "spoken": False, "reason": "announcements are not wired"})}

    def start(self) -> None:
        handler = _make_handler(self._cfg, self._hooks)
        self._server = ThreadingHTTPServer((self._cfg["bind"], int(self._cfg["port"])), handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever,
                                        name="stackchan-http", daemon=True)
        self._thread.start()
        logger.info("[buddy] listening for the robot on %s:%s",
                    self._cfg["bind"], self._cfg["port"])

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        self._thread = None


def _make_handler(cfg: Dict[str, Any], hooks: Dict[str, Callable]):
    token = str(cfg.get("token") or "")
    max_upload = int(cfg["max_upload_bytes"])

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        # The device's own log is the journal; this one would repeat every poll.
        def log_message(self, fmt, *args):  # noqa: A003
            logger.debug("[buddy] %s", fmt % args)

        def _authorized(self) -> bool:
            return not token or self.headers.get("X-Buddy-Token") == token

        def _json(self, code: int, payload: Dict[str, Any]) -> None:
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _empty(self, code: int, headers: Optional[Dict[str, str]] = None) -> None:
            self.send_response(code)
            self.send_header("Content-Length", "0")
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()

        def _oversize(self) -> bool:
            return int(self.headers.get("Content-Length") or 0) > max_upload

        def _too_large(self) -> None:
            """413 and hang up. Reading the body would be the point of the cap, and answering
            without reading it leaves the unread bytes in front of the next request on a
            keep-alive connection -- the device would then get an answer to the wrong call."""
            self.send_response(413)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

        def _body(self) -> bytes:
            length = int(self.headers.get("Content-Length") or 0)
            return self.rfile.read(length) if length else b""

        def do_POST(self):  # noqa: N802
            if not self._authorized():
                return self._empty(401)
            if self.path.startswith("/turn"):
                if self._oversize():
                    return self._too_large()
                audio = self._body()
                if not audio:
                    return self._empty(400)
                # False = a turn is already running. 409 and not 500: the device did nothing
                # wrong, and the firmware should stay quiet rather than show an error face.
                return self._empty(202 if hooks["turn"](audio) else 409)
            if self.path.startswith("/telemetry"):
                try:
                    hooks["telemetry"](json.loads(self._body() or b"{}"))
                except ValueError:
                    return self._empty(400)
                return self._json(200, {"ok": True})
            if self.path.startswith("/interrupt"):
                hooks["interrupt"]()
                return self._json(200, {"ok": True})
            if self.path.startswith("/announce"):
                if self._oversize():
                    return self._too_large()
                try:
                    payload = json.loads(self._body() or b"{}")
                except ValueError:
                    return self._empty(400)
                if not isinstance(payload, dict):
                    return self._empty(400)
                # 200 even for a refusal, with the reason in the body. The caller is a trigger,
                # not a person: a 4xx would be retried or logged as broken, when "cooldown" is
                # the policy working.
                return self._json(200, hooks["announce"](payload))
            return self._empty(404)

        def do_GET(self):  # noqa: N802
            if not self._authorized():
                return self._empty(401)
            if self.path.startswith("/reply"):
                reply = hooks["reply"]()
                if reply is None:
                    # 204 answers two different questions -- "not yet" and "there will never
                    # be one, the agent chose silence" -- and a client polling for audio has
                    # to tell them apart or it waits out a timeout for an answer that is not
                    # coming. The window already knows which it is.
                    return self._empty(204, {"X-Buddy-Turn": "running" if hooks["busy"]() else "idle"})
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(reply.audio)))
                # The rate rides a header as well as the WAV body, because buddy's bridge
                # re-chunks this into raw PCM for the device and there is no header left in
                # that stream to carry it (firmware reads it at net.cpp:146).
                self.send_header("X-Buddy-Rate", str(reply.rate))
                self.send_header("X-Buddy-Channels", str(reply.channels))
                self.end_headers()
                self.wfile.write(reply.audio)
                return None
            if self.path.startswith("/clip/"):
                clip = hooks["clip"](self.path.rsplit("/", 1)[-1].split("?")[0])
                if clip is None:
                    return self._empty(404)
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(clip.audio)))
                self.send_header("X-Buddy-Rate", str(clip.rate))
                self.send_header("X-Buddy-Channels", str(clip.channels))
                self.end_headers()
                self.wfile.write(clip.audio)
                return None
            if self.path.startswith("/commands"):
                hooks["wait"](_poll_seconds(self.path))
                return self._json(200, {"commands": hooks["commands"]()})
            if self.path.startswith("/health"):
                return self._json(200, {"ok": True})
            return self._empty(404)

    return Handler
