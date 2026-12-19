"""The hand-off that finished while nobody was looking.

``claude_task`` launches Claude Code and does not wait on it: the call writes a record and
returns a handle, and the outcome is read later by ``claude_status``, possibly in a different
Hermes session (escalate/background.py's docstring says exactly this, and it is the right
shape -- an hour is a normal length for work handed over whole). The consequence is the gap
this trigger fills: **when the run ends, nothing happens.** No hook fires, no session is
woken, no message is sent. The work sits finished until somebody thinks to ask.

So this is a watcher, and it is a watcher over FILES rather than a process:

* **Not the pid.** ``background.py`` documents the trap and this would walk straight into it:
  a child launched by this same process stays a zombie until its ``Popen`` is reaped, and a
  zombie answers ``os.kill(pid, 0)`` forever. A run would read as "still working" for as long
  as Hermes lived.
* **The transcript's last word instead.** ``--output-format stream-json`` appends one JSON
  object per event, and the final one is the ``result`` envelope ``runner.parse`` already
  reads. Its presence is the run having finished, and its ``is_error`` is how it went. A run
  killed before it printed one is never announced, which is the honest answer: there is no
  evidence it finished, and ``claude_status`` says so better than a robot can.
* **A claim file per run, created with O_EXCL.** The watcher runs in the gateway, but the
  plugin loads in every process that uses this profile, and a TUI session is a process. The
  claim is what makes a second watcher harmless rather than a second announcement, and it
  survives a restart -- which is also what stops a run from being announced twice when the
  gateway comes back up.
* **Stale runs are claimed in silence.** Anything whose record has not been touched in
  ``stale_s`` is marked as said without saying it. Otherwise enabling this plugin, or a
  gateway that was down for an afternoon, would walk into the room and recite history.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import lines, settings

logger = logging.getLogger(__name__)

#: How much of a transcript's tail is read looking for the result envelope. The envelope is
#: the last object in the file; a megabyte is far more than the slack needed to find it, and
#: bounded so a runaway transcript is not read whole on every poll.
TAIL_BYTES = 200_000


class Watcher:
    """One pass is ``tick()``; the thread is just ``tick()`` on a timer, so the deciding is
    testable against a directory of files and no clock of its own."""

    def __init__(self, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]], *,
                 runs_dir: Optional[Path] = None, claims_dir: Optional[Path] = None,
                 clock: Callable[[], float] = time.time) -> None:
        section = dict(cfg.get("runs") or {})
        self._enabled = bool(section.get("enabled", True))
        self._poll_s = float(section.get("poll_s", 20))
        self._stale_s = float(section.get("stale_s", 3600))
        self._runs = Path(runs_dir) if runs_dir else settings.runs_dir(cfg)
        self._claims = Path(claims_dir) if claims_dir else settings.state_dir() / "announced"
        self._speak = speak
        self._clock = clock
        self._stop = threading.Event()

    # -- one pass --------------------------------------------------------------

    def tick(self) -> List[str]:
        """Announce every run that has finished since the last pass. Returns their ids.

        Never raises: this runs on a thread nobody reads the result of, and a directory that
        is not there yet (no hand-off has ever been made) is the normal first state.
        """
        spoken: List[str] = []
        try:
            records = sorted(self._runs.glob("*.json"))
        except OSError:
            return spoken
        for record in records:
            try:
                if self._consider(record):
                    spoken.append(record.stem)
            except Exception:                               # noqa: BLE001 - one bad record
                logger.debug("announce: run record %s could not be read", record, exc_info=True)
        return spoken

    def _consider(self, record: Path) -> bool:
        run_id = record.stem
        if self._claimed(run_id):
            return False
        try:
            data = json.loads(record.read_text(encoding="utf-8"))
            touched = record.stat().st_mtime
        except (OSError, ValueError):
            return False
        if not isinstance(data, dict):
            return False

        # Already read back to the agent, which told whoever asked. Claimed so the next pass
        # does not look at it again.
        if data.get("collected"):
            self._claim(run_id)
            return False

        outcome = self._outcome(run_id)
        if outcome is None:
            return False                                    # still working, or died unsaid
        if self._clock() - touched > self._stale_s:
            self._claim(run_id)
            logger.info("announce: %s finished long ago; claimed without speaking", run_id)
            return False
        if not self._claim(run_id):
            return False                                    # somebody else got there first
        self._speak(lines.run_finished(str(data.get("brief") or ""),
                                       data.get("ticket"), ok=outcome),
                    kind="claude_run", key=f"run:{run_id}")
        return True

    def _outcome(self, run_id: str) -> Optional[bool]:
        """``True`` finished well, ``False`` finished badly, ``None`` has not finished.

        Read leniently, exactly as ``background.progress`` reads the same file: the stream's
        event shapes are not a contract this plugin can pin, and a line that does not parse
        is a line to skip rather than a run to call broken.
        """
        path = self._runs / f"{run_id}.jsonl"
        try:
            size = path.stat().st_size
            with path.open("r", encoding="utf-8", errors="replace") as fh:
                if size > TAIL_BYTES:
                    fh.seek(size - TAIL_BYTES)
                    fh.readline()
                envelope = None
                for line in fh:
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(event, dict) and event.get("type") == "result":
                        envelope = event
        except OSError:
            return None
        if envelope is None:
            return None
        return not bool(envelope.get("is_error"))

    # -- the claim ---------------------------------------------------------------

    def _claimed(self, run_id: str) -> bool:
        return (self._claims / run_id).exists()

    def _claim(self, run_id: str) -> bool:
        """True when THIS process took the claim. O_EXCL, so two watchers cannot both win."""
        try:
            self._claims.mkdir(parents=True, exist_ok=True)
            fd = os.open(str(self._claims / run_id), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            return False
        except OSError:
            # A state directory that cannot be written means no memory of what was said, and
            # announcing a finished run on every poll is worse than not announcing it.
            logger.warning("announce: cannot write the claim for %s; staying quiet", run_id)
            return False
        os.close(fd)
        return True

    # -- the thread ----------------------------------------------------------------

    def start(self) -> Optional[threading.Thread]:
        if not self._enabled:
            return None
        thread = threading.Thread(target=self._loop, name="announce-runs", daemon=True)
        thread.start()
        return thread

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.wait(self._poll_s):
            self.tick()


def is_gateway_process() -> bool:
    """Whether this process is the long-lived one.

    The plugin loads wherever the profile is used -- the gateway, a TUI session, the desktop
    app's backend, a one-shot ``hermes -p`` -- and only one of those is still running when a
    hand-off finishes forty minutes later. Everything else would start a thread, poll twice
    and exit. Read off argv rather than the gateway's state file, which is written at startup
    and is not reliably there yet when plugins load; the claim files make a wrong guess
    harmless either way.
    """
    import sys
    return "gateway" in sys.argv


def register(ctx, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]]) -> Optional[Watcher]:
    if not is_gateway_process():
        return None
    watcher = Watcher(cfg, speak)
    watcher.start()
    return watcher
