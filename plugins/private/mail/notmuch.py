"""The notmuch calls this plugin is allowed to make. Read-only, by construction.

Read-only is enforced by what is here, not by inspecting what is asked for: the
subcommand is a literal in this file, and the only value that ever comes from the model
is the query string. There is no code path that reaches `notmuch new`, `notmuch tag`,
`notmuch insert` or `notmuch reindex`, so no prompt can reach one either.
"""
from __future__ import annotations

import json
import os
import subprocess
from typing import Any, Dict, List

#: Variables that make a tool import the wrong interpreter's packages. The gateway runs with
#: PYTHONPATH pointing at Hermes' own tree and a pm venv for python 3.14; gcalcli is a Nix
#: script for 3.13, inherited that, and died before reading a single event:
#:   ImportError: cannot import name 'ArgsKwargs' from 'pydantic_core._pydantic_core'
#: The Makefile already strips PYTHONPATH for every venv invocation, for the same reason in
#: the other direction -- "PYTHONPATH outranks a venv's site-packages".
_PYTHON_ENV_VARS = ("PYTHONPATH", "PYTHONHOME")


def _clean_env() -> dict:
    """This process' environment, minus the variables that belong to THIS interpreter."""
    return {k: v for k, v in os.environ.items() if k not in _PYTHON_ENV_VARS}


def _run(cfg: Dict[str, Any], argv: List[str]) -> str:
    proc = subprocess.run([cfg["bin"], *argv], capture_output=True, text=True,
                          timeout=cfg["timeout_s"], env=_clean_env())
    if proc.returncode != 0:
        raise RuntimeError(f"notmuch {argv[0]} failed ({proc.returncode}): {proc.stderr.strip()[:400]}")
    return proc.stdout


def _bounded(limit: Any, cfg: Dict[str, Any]) -> int:
    """The asked-for count, clamped into [1, max_limit]. A model asking for 10000 threads
    is asking for its own context window, and gets max_limit instead of an error: the
    bound is the plugin's business, not something to negotiate over a turn."""
    try:
        asked = int(limit)
    except (TypeError, ValueError):
        asked = cfg["limit"]
    return max(1, min(asked, cfg["max_limit"]))


def search(query: str, limit: Any, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Thread summaries for *query*: subject, authors, tags, counts. No message bodies."""
    count = _bounded(limit, cfg)
    # `--` first, then the query: notmuch parses a leading dash as its own option, so
    # without the separator a query of `--output=files` turns a search into a maildir
    # listing. The separator is what makes "the only free value is the query" true.
    out = _run(cfg, ["search", "--format=json", f"--limit={count}", "--", query])
    return {"query": query, "limit": count, "threads": json.loads(out or "[]")}


def _walk(forest: Any, out: List[Dict[str, Any]]) -> None:
    """notmuch show returns a forest: every node is ``[message, [replies]]`` and the
    nesting follows the reply graph, not the order anyone reads in. Flattened depth-first,
    which is reply order."""
    if isinstance(forest, dict):
        out.append(forest)
        return
    if not isinstance(forest, list):
        return
    for node in forest:
        _walk(node, out)


def _part_text(body: Any) -> str:
    """The text/plain parts, concatenated. A multipart/alternative mail carries the same
    message twice; taking text/plain only is what keeps the HTML copy out of the context."""
    chunks: List[str] = []
    stack = list(body or [])
    while stack:
        part = stack.pop(0)
        if not isinstance(part, dict):
            continue
        if isinstance(part.get("content"), list):
            stack = list(part["content"]) + stack
        elif part.get("content-type") == "text/plain" and isinstance(part.get("content"), str):
            chunks.append(part["content"])
    return "\n".join(chunks).strip()


def show(query: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """The messages of a thread: headers and the text body of each, bounded.

    `filename` is deliberately dropped. notmuch reports it, and it is an absolute path
    into the mail store -- the one piece of this output that would help anything locate
    the maildir rather than read a message out of it.
    """
    out = _run(cfg, ["show", "--format=json", "--entire-thread=true", "--body=true", "--", query])
    nodes: List[Dict[str, Any]] = []
    _walk(json.loads(out or "[]"), nodes)

    cap = int(cfg["body_chars"])
    messages = []
    for node in nodes:
        headers = node.get("headers") or {}
        text = _part_text(node.get("body"))
        messages.append({
            "id": node.get("id"),
            "subject": headers.get("Subject"),
            "from": headers.get("From"),
            "to": headers.get("To"),
            "date": headers.get("Date"),
            "tags": node.get("tags") or [],
            "body": text[:cap],
            "truncated": len(text) > cap,
        })
    return {"query": query, "messages": messages}
