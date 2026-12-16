"""Pin the TUI approval wiring: a plugin tool dispatched on a TUI session must present
its approval to the TUI client and resolve with the client's choice, never fail-closed.

Ticket: docs/issues/escalation/02-prove-the-tui-gate.md, acceptance criterion 1. The scenario
replays the pinned tui_gateway's live wiring in-process (tests/tui_gate_scenario.py);
it skips where the pinned Hermes is not importable (``make test``) and runs for real
under the pinned venv (``make check-offline`` → scripts/check.py ``check_tui_gate``).
"""

import pytest

from tui_gate_scenario import RULE, SID, TOOL, REASON, Unavailable, run


def test_tui_approval_reaches_the_client_and_resolves():
    try:
        outcome = run()
    except Unavailable as exc:
        pytest.skip(str(exc))

    frames = outcome["frames"]
    assert frames, ("the TUI client received no frames at all: the gateway did not route "
                    "the plugin-tool approval to a human (it would fail closed)")
    frame = next((f for f in frames if f.get("method") == "approval"), None)
    assert frame is not None, (
        f"no `approval` request reached the TUI client, only: "
        f"{[f.get('method') for f in frames]}")
    params = frame.get("params", {})
    assert params.get("session_id") == SID
    assert params.get("pattern_key") == f"plugin_rule:{RULE}", (
        "the approval frame is not the probe's plugin rule")
    assert params.get("description") == REASON
    assert params.get("request_id"), "the approval frame carries no request_id"

    result = outcome["result"]
    assert result is not None, "the approval gate never returned (blocked or hung)"
    assert result.get("approved") is True, (
        f"the gate did not resolve with the client's 'allow once': {result}")
