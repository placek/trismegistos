"""``calendar_agenda(days)``: what is on the calendar between today and *days* ahead.

Read-only. Writing to a calendar is an outward-facing action: it sends invitations and
changes what other people see, so it is not something a read tool should grow into. If
it is ever wanted it belongs behind the human gate (plugins/trismegistos/gate), as its
own tool, with its own decision record.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from . import gcalcli, settings

AGENDA_SCHEMA = {
    "description": "The calendar agenda from today forward. Returns events with start, end, title and an all-day flag.",
    "parameters": {
        "type": "object",
        "properties": {
            "days": {
                "type": "integer",
                "description": "How many days ahead to read. Clamped to the configured maximum.",
            },
        },
    },
}


class Reader:
    def agenda(self, args: Dict[str, Any], **_: Any) -> str:
        cfg = settings.load()
        return json.dumps(gcalcli.agenda(args.get("days", cfg["days"]), cfg), ensure_ascii=False)


def register(ctx, reader: Reader | None = None) -> Reader:
    """Register into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes
    collapses the tool list to that toolset, so a tool anywhere else disappears."""
    reader = reader or Reader()
    ctx.register_tool(name="calendar_agenda", toolset="coding", schema=AGENDA_SCHEMA,
                      handler=reader.agenda, description="Read the calendar agenda.", emoji="📅")
    return reader
