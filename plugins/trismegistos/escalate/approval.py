"""Hermes' human-approval gate, in one place for the card and hand-off doors."""
from __future__ import annotations


def request_approval(tool_name: str, reason: str, rule_key: str) -> dict:
    """Imported lazily so the plugin loads outside Hermes and so a test can replace this
    one function."""
    from tools.approval import request_tool_approval
    return request_tool_approval(tool_name, reason, rule_key=rule_key)
