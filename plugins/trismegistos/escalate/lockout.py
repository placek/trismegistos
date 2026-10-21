"""Is Claude Code rate-limited, and until when.

One file, no history, because the question is only ever "can it run right now". Written on
a limit hit and read before every run, so a limit becomes a fast refusal with a time rather
than another wasted attempt into the same wall.

`raw` is not optional. The reset shapes in runner.py were written against the interactive
CLI and have never been confirmed against a real headless limit hit. With no ledger, this
file is the only place a real limit error is ever recorded — and without it the parser can
never be corrected from evidence instead of guesswork.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import settings


@dataclass
class Lockout:
    until: float
    source: str                 # "stated" (the error said when) or "fallback" (it did not)
    raw: str = ""

    def in_force(self, now: Optional[float] = None) -> bool:
        return self.until > (now if now is not None else time.time())


def path() -> Path:
    return settings.state_dir() / "lockout.json"


def read(now: Optional[float] = None) -> Optional[Lockout]:
    """The lockout if one is in force, else None. Missing, unparseable and expired all mean
    None: this is consulted before every run and must never be the thing that raises."""
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
        lock = Lockout(float(data["until"]), str(data.get("source") or "fallback"),
                       str(data.get("raw") or ""))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return lock if lock.in_force(now) else None


def write(lock: Lockout) -> None:
    """Atomically, via a sibling temp file and os.replace: a crash mid-write must not leave
    a half-written file that parses as a lockout until someone notices."""
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps({"until": lock.until, "at": time.time(),
                               "source": lock.source, "raw": lock.raw[:2000]}, indent=1),
                   encoding="utf-8")
    os.replace(tmp, target)
