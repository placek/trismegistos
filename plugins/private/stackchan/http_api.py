"""The HTTP surface the firmware talks to.

A ``ThreadingHTTPServer`` in a thread rather than asyncio+uvicorn: the stack already runs one
of these in ``effort/server.py``, it adds no dependency, and the device makes four kinds of
request. The handler holds no logic of its own -- it is a translation of HTTP into the window
and the queue in ``device.py``, so that the part worth testing has no socket in it.

The contract is deliberately simpler than buddy's bridge, which the operator allowed by
agreeing the firmware may change:

    POST /turn        wav body        -> 202 accepted | 409 busy | 400 no audio
    GET  /reply                      -> 200 audio/wav (once) | 204 nothing yet
    GET  /commands                   -> 200 {"commands": [...]}
    POST /telemetry   JSON           -> 200 {"ok": true}
    POST /interrupt                  -> 200 {"ok": true}

Gone from buddy's version, and why: the two-call `/turn` + `/answer` split (one window flag
replaces it), `/audio/{id}` (the reply IS the audio), `/say` and `/text` (test affordances that
belong in a test), and the transcript wake gate (the on-device wake word superseded it).
"""
from __future__ import annotations

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)


class DeviceAPI:
    """Owns the socket; delegates every decision to the callbacks it is given."""

    def __init__(self, cfg: Dict[str, Any], *, on_turn: Callable[[bytes], bool],
                 on_reply: Callable[[], Optional[str]], on_commands: Callable[[], list],
                 on_telemetry: Callable[[Dict[str, Any]], None],
                 on_interrupt: Callable[[], None]) -> None:
        self._cfg = cfg
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._hooks = {"turn": on_turn, "reply": on_reply, "commands": on_commands,
                       "telemetry": on_telemetry, "interrupt": on_interrupt}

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

        def _empty(self, code: int) -> None:
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _body(self) -> bytes:
            length = int(self.headers.get("Content-Length") or 0)
            if length > max_upload:
                return b""
            return self.rfile.read(length) if length else b""

        def do_POST(self):  # noqa: N802
            if not self._authorized():
                return self._empty(401)
            if self.path.startswith("/turn"):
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
            return self._empty(404)

        def do_GET(self):  # noqa: N802
            if not self._authorized():
                return self._empty(401)
            if self.path.startswith("/reply"):
                path = hooks["reply"]()
                if not path:
                    return self._empty(204)
                try:
                    with open(path, "rb") as fh:
                        data = fh.read()
                except OSError as exc:
                    logger.warning("[buddy] the reply audio vanished: %s", exc)
                    return self._empty(204)
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return None
            if self.path.startswith("/commands"):
                return self._json(200, {"commands": hooks["commands"]()})
            if self.path.startswith("/health"):
                return self._json(200, {"ok": True})
            return self._empty(404)

    return Handler
