"""``corpus_search(query, limit)`` and ``corpus_show(id, part)``: read the transcripts.

Read-only by construction, like mail and the calendar: nothing in `store.py` opens a file for
writing, and the pipeline (`scripts/corpus.py`) is the only writer there is. What this plugin
adds to that pattern is a bound on the ANSWER -- a transcript is an hour of somebody else's
speech, and decision 0007 says it does not leave the corpus. A search returns the lines that
matched; a record is handed over a part at a time, with its part count, so nothing is
truncated silently.
"""
from __future__ import annotations

import json
from typing import Any, Dict

from . import settings, store

SEARCH_SCHEMA = {
    "description": ("Search the transcripts of Paweł's own recordings, pasted conversations "
                    "and documents. Returns what each record is and the lines that matched "
                    "-- never a whole transcript."),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": ("Words that must all appear in the record. Diacritics and "
                                "case do not matter („zabka” finds „Żabka”). Leave it out "
                                "for the most recent recordings, which is what „co "
                                "nagrałem dzisiaj” asks for."),
            },
            "limit": {
                "type": "integer",
                "description": "How many records to return. Clamped to the configured maximum.",
            },
        },
    },
}

SHOW_SCHEMA = {
    "description": ("Read one record by its identifier. An hour of speech is handed over in "
                    "parts: the answer says which part this is and how many there are, so "
                    "ask for the next one rather than treating the first as the whole "
                    "conversation."),
    "parameters": {
        "type": "object",
        "properties": {
            "id": {
                "type": "string",
                "description": ("The record's identifier — the recording's start time, as "
                                "`20261218-1430`. This is what a journal item carries in "
                                "`src: corpus:<id>`."),
            },
            "part": {
                "type": "integer",
                "description": "Which part to read; 1 when left out.",
            },
        },
        "required": ["id"],
    },
}


class Reader:
    def search(self, args: Dict[str, Any], **_: Any) -> str:
        cfg = settings.load()
        asked = args.get("limit") or cfg["limit"]
        try:
            limit = max(1, min(int(asked), int(cfg["max_limit"])))
        except (TypeError, ValueError):
            limit = int(cfg["limit"])
        root = settings.root(cfg)
        hits = store.search(root, args.get("query") or "", limit=limit,
                            matches=int(cfg["matches"]), match_chars=int(cfg["match_chars"]))
        answer: Dict[str, Any] = {"records": hits, "count": len(hits)}
        if not hits:
            # A store that is not there and a store with nothing in it are the same answer to
            # the model and a different thing to say to Paweł.
            answer["note"] = ("korpus jest pusty" if store.records(root)
                              else f"nie ma jeszcze korpusu pod {root}")
        return json.dumps(answer, ensure_ascii=False)

    def show(self, args: Dict[str, Any], **_: Any) -> str:
        cfg = settings.load()
        return json.dumps(store.show(settings.root(cfg), args.get("id") or "",
                                     part=args.get("part") or 1, chars=int(cfg["chars"])),
                          ensure_ascii=False)


def register(ctx, reader: Reader | None = None) -> Reader:
    """Into the ``coding`` toolset, because `agent.coding_context: focus` collapses the tool
    list to that toolset and a tool registered anywhere else disappears."""
    reader = reader or Reader()
    ctx.register_tool(name="corpus_search", toolset="coding", schema=SEARCH_SCHEMA,
                      handler=reader.search, description="Search the transcripts.", emoji="🎙️")
    ctx.register_tool(name="corpus_show", toolset="coding", schema=SHOW_SCHEMA,
                      handler=reader.show, description="Read one transcript.", emoji="📝")
    return reader
