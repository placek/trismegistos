"""Does Hermes' human-approval gate reach a person from a plugin tool?

THROWAWAY. The escalation plugin's whole safety model rests on
``tools.approval.request_tool_approval`` -- the gate that also guards Tier-2 dangerous
shell commands, which its docstring says "the LLM cannot skip". Before building on it,
two things have to be true and neither is traceable from the source alone:

1. The gate reaches a human in *this* profile's TUI (display.interface: tui routes
   through tui_gateway). If it does not, `fail_closed_when_no_human=True` makes every
   escalation BLOCKED -- safe, but useless.
2. It only works from a SYNCHRONOUS handler. The CLI's approval callback lives in a
   `threading.local()` slot, and Hermes runs an `is_async=True` handler on a fresh thread
   (`model_tools._run_async`), where that slot is invisible. The deleted escalate() was
   async, so a faithful recovery of it would have broken the gate silently.

So there are two tools here with identical bodies, one sync and one async. Run both:

    approval_probe()         expect a prompt, then your answer back
    approval_probe_async()   expect BLOCKED with no prompt, if the theory holds

That turns a source-reading argument into a measurement. Delete this plugin once the
answer is in the escalation spec.
"""
from __future__ import annotations

import json
import os
import threading
import time
from typing import Any, Dict


def _diagnostics() -> Dict[str, Any]:
    """Everything that decides the gate's behaviour, read before asking it anything.

    Private Hermes internals on purpose: this file exists to find out what they do here,
    and each is wrapped so a rename reports itself instead of raising.
    """
    out: Dict[str, Any] = {
        "thread": threading.current_thread().name,
        "is_main_thread": threading.current_thread() is threading.main_thread(),
        "env": {k: os.environ.get(k) for k in
                ("HERMES_EXEC_ASK", "HERMES_INTERACTIVE", "HERMES_YOLO_MODE", "HERMES_DISPLAY")},
    }
    try:
        from tools import approval
        callback, is_cli, is_gateway, is_ask = approval._presence()
        out["presence"] = {
            # The callback is the thing the thread-local holds; only its presence matters.
            "approval_callback": None if callback is None else repr(callback)[:120],
            "is_interactive_cli": is_cli, "is_gateway": is_gateway, "is_ask": is_ask,
        }
        out["yolo_active"] = approval._yolo_active()
    except Exception as exc:  # noqa: BLE001
        out["presence_error"] = f"{type(exc).__name__}: {exc}"
    try:
        from tools import approval_context
        out["approvals_mode"] = approval_context._get_approval_mode()
    except Exception as exc:  # noqa: BLE001
        out["approvals_mode_error"] = f"{type(exc).__name__}: {exc}"
    return out


def _ask(flavour: str) -> str:
    before = _diagnostics()
    # A unique rule_key per call: the gate's [a]lways answer is remembered per key, and a
    # constant one here would let a single "always" silently disable the prompt for every
    # later run -- including, if the name were ever reused, the real escalation tool.
    rule_key = f"probe:{flavour}:{int(time.time())}"
    result: Dict[str, Any]
    try:
        from tools.approval import request_tool_approval
        result = request_tool_approval(
            f"approval_probe_{flavour}",
            "PROBE ONLY -- nothing will run. Answering tests whether a plugin tool can "
            "reach you for confirmation before spending Claude Code quota.",
            rule_key=rule_key,
        )
    except Exception as exc:  # noqa: BLE001
        result = {"error": f"{type(exc).__name__}: {exc}"}
    return json.dumps({"flavour": flavour, "rule_key": rule_key,
                       "diagnostics": before, "gate_result": result}, indent=1, default=str)


class Probe:
    def sync(self, args: Dict[str, Any], **_: Any) -> str:
        return _ask("sync")

    async def asynchronous(self, args: Dict[str, Any], **_: Any) -> str:
        # Deliberately async: Hermes will run this on a fresh thread, which is the
        # condition under test.
        return _ask("async")


SCHEMA = {"type": "object", "properties": {}}


def register(ctx, probe: Probe | None = None) -> Probe:
    probe = probe or Probe()
    ctx.register_tool(name="approval_probe", toolset="coding", schema=SCHEMA,
                      handler=probe.sync,
                      description="THROWAWAY probe: ask the human-approval gate from a sync handler.",
                      emoji="🧪")
    ctx.register_tool(name="approval_probe_async", toolset="coding", schema=SCHEMA,
                      handler=probe.asynchronous, is_async=True,
                      description="THROWAWAY probe: the same, from an async handler.",
                      emoji="🧪")
    return probe
