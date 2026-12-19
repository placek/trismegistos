"""The TUI approval gate, replayed in-process: the live wiring a plugin-tool approval
takes from a TUI session's dispatch thread to the TUI client and back.

Ticket: docs/issues/escalation/02-prove-the-tui-gate.md, acceptance criterion 1.

The pinned tui_gateway never calls ``set_approval_callback``: its wiring is
process-level (``server._enable_gateway_prompts`` latches ``HERMES_GATEWAY_SESSION``
so the approval gate routes to the gateway surface on every thread of the process)
plus per-session (``server._wire_session_agent`` registers the notify callback that
bridges ``tools.approval``'s queue to an ``approval`` server→client request on the
session's transport). This scenario replays both exactly as the TUI does, then
dispatches the same call the escalate plugin's gate makes
(``tools.approval.request_tool_approval``) on a worker thread that inherited the
turn's session context, and records what the fake TUI client receives.

Runs under the pinned Hermes venv (``make check-offline`` → ``scripts/check.py``);
raises :class:`Unavailable` where the pinned Hermes is not importable, so the pytest
wrapper (``tests/test_tui_gate.py``) skips cleanly under ``make test``.
"""
from __future__ import annotations

import contextvars
import os
import threading
import time
import types
from concurrent.futures import ThreadPoolExecutor

SID = "tui-gate-probe"
KEY = "tui:gate:probe"
TOOL = "tui_gate_probe"
RULE = "tui-gate-probe"
REASON = "TUI gate probe (escalate plugin rule tui-gate-probe)"
FRAME_TIMEOUT_S = 10.0


class Unavailable(RuntimeError):
    """The pinned Hermes is not importable in this environment."""


class _CapturingTransport:
    """Stands in for the TUI client connection: records every frame the backend writes."""

    def __init__(self) -> None:
        self.frames: list[dict] = []
        self._lock = threading.Lock()

    def write(self, frame) -> int:
        with self._lock:
            self.frames.append(frame)
            return len(self.frames)


def _require_hermes():
    try:
        from tui_gateway import server, server_requests
        from tools import approval
        from gateway import session_context
    except Exception as exc:
        raise Unavailable(f"{type(exc).__name__}: {exc}") from exc
    return server, server_requests, approval, session_context


def run(frame_timeout_s: float = FRAME_TIMEOUT_S) -> dict:
    """Replay the TUI approval wiring and dispatch one plugin-tool approval through it.

    Returns ``{"sid", "session_key", "frames", "result"}``: the frames the fake TUI
    client received and the gate's verdict after the client answered "allow once"
    (``result`` is None when the gate had not returned within the frame timeout).
    """
    server, server_requests, approval, session_context = _require_hermes()

    transport = _CapturingTransport()
    agent = types.SimpleNamespace(session_id=SID)
    session = {"session_key": KEY, "transport": transport, "agent": agent}
    env = os.environ
    saved_env = {name: env.get(name)
                 for name in ("HERMES_GATEWAY_SESSION", "HERMES_EXEC_ASK", "HERMES_INTERACTIVE")}
    tokens: list = []
    result: dict | None = None
    try:
        # 1. The process-level latch the TUI sets at session create: the approval gate
        #    routes to the gateway surface on every thread of this process.
        server._enable_gateway_prompts()
        # 2. A live session record: write_json routes frames to the session's transport.
        with server._sessions_lock:
            server._sessions[SID] = session
        server_requests.advertise(transport, True)
        # 3. The per-session wiring under test: registers the approval notify callback
        #    bridging tools.approval's queue to an `approval` request on this transport.
        server._wire_session_agent(SID, KEY, agent)
        # 4. The turn's session context, as the TUI turn path binds it on the dispatch
        #    thread (server._set_session_context's shape for a tui session).
        tokens = session_context.set_session_vars(
            session_key=KEY, session_id=SID, source="tui", profile="",
            cwd="", ui_session_id=SID, cron_session="")

        # 5. The plugin tool's gate, dispatched on a worker thread that inherited the
        #    turn context — the TUI's executor-dispatch semantics.
        def dispatch():
            return approval.request_tool_approval(TOOL, REASON, rule_key=RULE)

        ctx = contextvars.copy_context()
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(ctx.run, dispatch)
            deadline = time.monotonic() + frame_timeout_s
            frame = None
            while time.monotonic() < deadline:
                with transport._lock:
                    frame = next((f for f in transport.frames
                                 if f.get("method") == "approval"), None)
                if frame is not None:
                    break
                time.sleep(0.05)
            if frame is not None:
                # Answer "allow once" the way the TUI client does: a response frame on
                # the session transport carrying the request id.
                server_requests.resolve_response(
                    {"jsonrpc": "2.0", "id": frame["id"], "result": {"choice": "once"}},
                    transport)
            try:
                result = future.result(timeout=frame_timeout_s)
            except TimeoutError:
                result = None
    finally:
        if tokens:
            session_context.clear_session_vars(tokens)
        approval.unregister_gateway_notify(KEY)
        server_requests.cancel(sid=SID)
        with server._sessions_lock:
            server._sessions.pop(SID, None)
        server_requests.forget(transport)
        for name, value in saved_env.items():
            if value is None:
                env.pop(name, None)
            else:
                env[name] = value
    return {"sid": SID, "session_key": KEY, "frames": list(transport.frames), "result": result}
