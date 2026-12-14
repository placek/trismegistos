"""``mail_search(query, limit)`` and ``mail_show(query)``: read the local notmuch store.

Both are read-only and both are bounded. The bound is the point: mail is the most
sensitive data on this machine, and a tool that returns a whole mailbox has put it in a
model's context whatever the prompt said afterwards.

These are registered in ONE profile (see docs/decisions/0006). The restriction is not
enforced here -- a tool cannot see which model is about to receive its output -- it is
enforced by the plugin's manifest not being discoverable from the profile that talks to
a remote provider.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from . import notmuch, settings

SEARCH_SCHEMA = {
    "description": "Search the local mail store. Returns thread summaries (subject, authors, tags, counts) -- no message bodies.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                # The examples are this store's actual tags. `tag:inbox` and `tag:unread`
                # are the obvious guesses and BOTH return zero here -- notmuch only has
                # the tags the mail delivery applies, which are account:*, attachment,
                # flagged, github, gitlab, passed, replied, signed.
                "description": "A notmuch query. Date ranges and headers always work: 'date:7d..', 'from:bank', 'subject:faktura'. Available tags here: account:pawel, account:placzynski, account:binarapps, account:silquenarmo, attachment, flagged, github, gitlab, replied.",
            },
            "limit": {
                "type": "integer",
                "description": "How many threads to return. Clamped to the configured maximum.",
            },
        },
        "required": ["query"],
    },
}

SHOW_SCHEMA = {
    "description": "Read the messages of one thread: headers and text body of each, truncated to the configured length.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A notmuch query naming one thread or message, e.g. 'thread:0000000000001a2b' or 'id:...'.",
            },
        },
        "required": ["query"],
    },
}


class Reader:
    def search(self, args: Dict[str, Any], **_: Any) -> str:
        cfg = settings.load()
        limit = args.get("limit", cfg["limit"])
        return json.dumps(notmuch.search(args.get("query") or "", limit, cfg), ensure_ascii=False)

    def show(self, args: Dict[str, Any], **_: Any) -> str:
        cfg = settings.load()
        return json.dumps(notmuch.show(args.get("query") or "", cfg), ensure_ascii=False)


def register(ctx, reader: Reader | None = None) -> Reader:
    """Register into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes
    collapses the tool list to that toolset, so a tool anywhere else disappears."""
    reader = reader or Reader()
    ctx.register_tool(name="mail_search", toolset="coding", schema=SEARCH_SCHEMA,
                      handler=reader.search, description="Search the local mail store.", emoji="📬")
    ctx.register_tool(name="mail_show", toolset="coding", schema=SHOW_SCHEMA,
                      handler=reader.show, description="Read one mail thread.", emoji="✉️")
    return reader
