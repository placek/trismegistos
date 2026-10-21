"""One escalated run at a time, across processes.

Two `escalate` calls in one assistant message already cannot overlap: a plugin tool is not
in Hermes' parallel-safe sets, so the dispatcher serialises them. Two Hermes *sessions* can,
and nothing else stops two `claude` processes editing one checkout at once -- which is the
failure that turns a half-applied change into an unreadable one.

O_EXCL, with the holder's pid in the file so a crashed run does not wedge the rung forever.
A stale holder is taken over rather than reported, because the alternative is a lock nobody
can clear without knowing it exists.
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
class Holder:
    pid: int
    ticket: str
    started_at: float

    @property
    def alive(self) -> bool:
        """Whether the process holding this is still running.

        signal 0 checks for existence without touching the process. EPERM means it exists
        and belongs to someone else, which still counts as held.
        """
        try:
            os.kill(self.pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except OSError:
            return True
        return True

    def waiting(self) -> str:
        return f"pid {self.pid} on {self.ticket}, started {int(time.time() - self.started_at)}s ago"


def path() -> Path:
    return settings.state_dir() / "run.lock"


def _read() -> Optional[Holder]:
    try:
        d = json.loads(path().read_text(encoding="utf-8"))
        return Holder(int(d["pid"]), str(d.get("ticket") or "?"), float(d.get("started_at") or 0))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def holder() -> Optional[Holder]:
    """The live holder, or None. A read, never a take: `escalation_status` and `make check`
    both need to say what is running without becoming the thing that runs."""
    h = _read()
    return h if h is not None and h.alive else None


def acquire(ticket: str) -> Optional[Holder]:
    """None when the lock is ours. The current holder when it is not."""
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({"pid": os.getpid(), "ticket": ticket, "started_at": time.time()})
    try:
        fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        holder = _read()
        if holder is not None and holder.alive:
            return holder
        # Stale, or unreadable: take it over. An unparseable lock left by a crash must not
        # disable escalation permanently.
        try:
            target.unlink()
            fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except (OSError, FileExistsError):
            return holder or Holder(0, "?", time.time())
    with os.fdopen(fd, "w") as fh:
        fh.write(payload)
    return None


def release() -> None:
    """Never raises: a lock we cannot remove is a stale one the next caller takes over."""
    try:
        path().unlink()
    except OSError:
        pass
