"""The gcalcli calls this plugin is allowed to make. Read-only, by construction.

`agenda` is the only subcommand named in this file. `add`, `delete`, `edit` and `import`
are not reachable from any code path here, so no prompt reaches them either -- changing
somebody's calendar is an outward-facing act and does not belong behind a read tool.
"""
from __future__ import annotations

import os
import subprocess
from datetime import date, timedelta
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
        raise RuntimeError(f"gcalcli failed ({proc.returncode}): {proc.stderr.strip()[:400]}")
    return proc.stdout


def _window(days: Any, cfg: Dict[str, Any], today: date | None = None) -> tuple[str, str]:
    try:
        asked = int(days)
    except (TypeError, ValueError):
        asked = cfg["days"]
    span = max(1, min(asked, cfg["max_days"]))
    start = today or date.today()
    return start.isoformat(), (start + timedelta(days=span)).isoformat()


# `--tsv` puts its column names in the first row. gcalcli's own formatter consumes them;
# everyone else parses them as an event called "title" starting on "start_date".
_HEADER = ("start_date", "start_time")


def _event(row: str) -> Dict[str, Any] | None:
    """One `--tsv` row: start date, start time, end date, end time, title. A title may
    itself contain a tab, so the split is bounded to four and the rest is the title."""
    parts = row.split("\t", 4)
    if len(parts) < 5:
        return None
    sd, st, ed, et, title = (p.strip() for p in parts)
    if (sd, st) == _HEADER:
        return None
    # An all-day event comes back with BOTH time columns empty -- not as 00:00, which is
    # what this code assumed until the installed gcalcli was asked. The joined string is
    # then "2026-12-16 " with a trailing space, which reads as midnight to a model and
    # makes it schedule around a day that is actually unavailable.
    all_day = not st and not et
    return {"start": " ".join(x for x in (sd, st) if x),
            "end": " ".join(x for x in (ed, et) if x),
            "title": title, "all_day": all_day}


def agenda(days: Any, cfg: Dict[str, Any], today: date | None = None) -> Dict[str, Any]:
    """Events between today and *days* ahead, bounded by ``max_days``."""
    start, end = _window(days, cfg, today)
    argv = ["--nocolor"]
    for name in cfg.get("calendars") or []:
        argv += ["--calendar", name]
    argv += ["agenda", "--tsv", "--details=end", start, end]
    rows = [_event(line) for line in _run(cfg, argv).splitlines() if line.strip()]
    return {"start": start, "end": end, "events": [e for e in rows if e]}
