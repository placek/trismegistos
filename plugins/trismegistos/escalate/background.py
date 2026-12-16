"""Claude Code runs that outlive the tool call that started them.

``escalate`` waits for its subprocess, which is why it is capped at 380 s: past Hermes'
420 s tool deadline the call is abandoned while the process keeps editing the checkout.
A hand-off the user asked for is the opposite shape -- the work is handed over whole, and
an hour is a normal length for it -- so here the subprocess is *not* waited on. The call
launches it, writes a record, and returns a handle; ``collect`` reads the outcome later,
possibly in a different Hermes session.

Three consequences of not waiting, each deliberate:

- **The transcript is the channel.** ``--output-format stream-json`` appends a JSON object
  per event to ``runs/<id>.jsonl``, so a run in flight has observable progress (turns
  taken, the tool it is in) instead of nothing until the end. The final event is the same
  ``result`` envelope ``--output-format json`` would have printed, and ``runner.parse``'s
  reverse line scan already finds the last JSON object in the output -- so the parser,
  the limit detection and the reset reading are reused unchanged.
- **The run-lock names the claude pid, not Hermes'.** ``escalate`` holds the lock for the
  duration of its own call, so its pid is the right holder; here the holder has to be the
  thing whose death frees the rung.
- **The exit code is lost.** A detached process cannot be reaped by a later session, so
  ``collect`` passes 0 and lets the envelope's own ``is_error`` decide. A run killed
  before it printed one has no envelope at all, which ``parse`` already reports as an
  error rather than a success.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import runner, runlock, settings

# How long a SIGTERM is given before SIGKILL. Claude Code writes its transcript as it goes,
# so there is nothing to flush; this is only so a child of its own gets a chance to die.
_GRACE_S = 3.0

# The Popen objects of runs this process launched, by run id. Held for one reason: poll()
# reaps the child, and an unreaped child is a zombie that still answers signal 0 -- so
# without this a finished run reads as "still working" until Hermes exits. A record read
# from disk by a later session has no entry here and falls back to /proc.
_LAUNCHED: Dict[str, subprocess.Popen] = {}

# Progress is read from the transcript on every poll. A long run's transcript is a few MB
# at most, but a runaway one must not be read whole into a tool response.
_TAIL_BYTES = 1_000_000


@dataclass
class Run:
    """What a later session needs to know about a run it did not start."""
    id: str
    pid: int
    workdir: str
    brief: str
    started_at: float
    max_turns: int
    ticket: Optional[str] = None
    session_id: Optional[str] = None        # the Hermes session that launched it
    commit_sha: Optional[str] = None
    dirty: Optional[int] = None
    collected: bool = False
    outcome: Dict[str, Any] = field(default_factory=dict)

    @property
    def alive(self) -> bool:
        """Whether the run is still going.

        Three readings, in order, because the obvious one alone is wrong:

        1. **The Popen, when this process launched it.** `poll()` reaps the child. Without
           that reaping the exited child stays a **zombie**, `os.kill(pid, 0)` keeps
           succeeding, and the run looks like it is still working forever -- which is
           exactly what this looked like before the first test run.
        2. **`/proc/<pid>` state Z**, for a zombie whose Popen this process does not hold
           (another thread's launch, a reload).
        3. **signal 0**: existence without touching it. EPERM means someone else's, which
           still counts as alive -- the same reading `runlock.Holder` uses.
        """
        if self.pid <= 1:
            return False
        proc = _LAUNCHED.get(self.id)
        if proc is not None:
            return proc.poll() is None
        try:
            stat_line = Path(f"/proc/{self.pid}/stat").read_text(encoding="utf-8", errors="replace")
            if stat_line.rsplit(") ", 1)[-1].split(" ", 1)[0] == "Z":
                return False
        except (OSError, IndexError):
            pass
        try:
            os.kill(self.pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except OSError:
            return True
        return True

    def elapsed(self, now: Optional[float] = None) -> float:
        return round((now if now is not None else time.time()) - self.started_at, 1)


def runs_dir() -> Path:
    return settings.state_dir() / "runs"


def record_path(run_id: str) -> Path:
    return runs_dir() / f"{run_id}.json"


def transcript_path(run_id: str) -> Path:
    return runs_dir() / f"{run_id}.jsonl"


def stderr_path(run_id: str) -> Path:
    return runs_dir() / f"{run_id}.err"


def _write(run: Run) -> None:
    """Atomically: a half-written record read by the next poll would look like a run with
    no pid, which is indistinguishable from one that never started."""
    target = record_path(run.id)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(run), indent=1, default=str), encoding="utf-8")
    os.replace(tmp, target)


def read(run_id: str) -> Optional[Run]:
    """A run by id, or None when the id is unknown or its record is unreadable."""
    try:
        data = json.loads(record_path(run_id).read_text(encoding="utf-8"))
        return Run(**{k: v for k, v in data.items() if k in Run.__dataclass_fields__})
    except (OSError, ValueError, TypeError):
        return None


def listing() -> List[Run]:
    """Every readable run, newest first. The id sorts chronologically by construction."""
    try:
        files = sorted(runs_dir().glob("*.json"), reverse=True)
    except OSError:
        return []
    found = [read(p.stem) for p in files]
    return [r for r in found if r is not None]


def latest() -> Optional[Run]:
    """The run a bare ``claude_status`` means: whatever is in flight, else the last one.

    Not simply the newest record, because a run launched after an uncollected one would
    hide it -- and an uncollected outcome is the thing a poll exists to find.
    """
    runs = listing()
    return next((r for r in runs if r.alive), None) or next((r for r in runs), None)


def progress(run: Run) -> Dict[str, Any]:
    """Turns taken and the tool it is in, read from the transcript.

    Leniently: the stream's event shapes are not a contract this plugin can pin, so an
    unreadable line is skipped rather than reported. Counting nothing is a worse answer
    than counting approximately.
    """
    path = transcript_path(run.id)
    turns, last_tool = 0, None
    try:
        size = path.stat().st_size
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            if size > _TAIL_BYTES:
                fh.seek(size - _TAIL_BYTES)
                fh.readline()
            for line in fh:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(event, dict):
                    continue
                if event.get("type") == "assistant":
                    turns += 1
                content = ((event.get("message") or {}).get("content")
                           if isinstance(event.get("message"), dict) else None)
                for item in content or []:
                    if isinstance(item, dict) and item.get("type") == "tool_use":
                        last_tool = str(item.get("name") or "") or last_tool
    except OSError:
        pass
    return {"turns": turns, "last_tool": last_tool}


def launch(cfg: dict, brief: str, workdir: Path, *, ticket: Optional[Path] = None,
           max_turns: Optional[int] = None, session_id: Optional[str] = None,
           commit_sha: Optional[str] = None, dirty: Optional[int] = None) -> Run:
    """Start it and return the handle. Raises EscalateError only when it could not start.

    The run-lock is taken by the caller (before the gate, so two sessions cannot both be
    proposing) and handed to the child's pid here, so that the lock expires with the run
    rather than with the Hermes session that launched it.
    """
    started = time.time()
    run_id = datetime.fromtimestamp(started).strftime("%Y%m%d-%H%M%S")
    cmd = runner.command(cfg, brief, max_turns, stream=True)
    runs_dir().mkdir(parents=True, exist_ok=True)
    try:
        out = transcript_path(run_id).open("wb")
        err = stderr_path(run_id).open("wb")
    except OSError as exc:
        raise runner.EscalateError(f"could not open the run's output files: {exc}") from exc
    try:
        proc = subprocess.Popen(
            cmd, cwd=str(workdir),
            env=runner.environment(None, cfg.get("deny_env_extra") or ()),
            stdin=subprocess.DEVNULL, stdout=out, stderr=err,
            # Its own process group, so a Ctrl-C in the TUI does not reach it and so
            # stopping it can take its children (a pytest it started) with it.
            start_new_session=True,
        )
    except FileNotFoundError as exc:
        raise runner.EscalateError(
            f"command not found: {cmd[0]} (is the claude CLI installed?)") from exc
    except OSError as exc:
        raise runner.EscalateError(f"could not start {cmd[0]}: {exc}") from exc
    finally:
        out.close()
        err.close()

    _LAUNCHED[run_id] = proc
    run = Run(id=run_id, pid=proc.pid, workdir=str(workdir), brief=brief,
              started_at=started, max_turns=_turns(cmd), ticket=str(ticket) if ticket else None,
              session_id=session_id, commit_sha=commit_sha, dirty=dirty)
    try:
        _write(run)
    except OSError as exc:
        # A running process nobody has a record of is the one outcome worse than a failed
        # launch: it edits the checkout with no handle, no poll and no stop.
        stop(run)
        raise runner.EscalateError(f"could not record the run, so it was stopped: {exc}") from exc
    runlock.adopt(proc.pid)
    return run


def _turns(cmd: List[str]) -> int:
    """The cap that actually went to the child, read back off argv rather than recomputed."""
    try:
        return int(cmd[cmd.index("--max-turns") + 1])
    except (ValueError, IndexError):
        return 0


def stop(run: Run) -> bool:
    """SIGTERM the run's process group, SIGKILL what survives. True when it had to be killed.

    The group, not the pid: Claude Code starts processes of its own (the acceptance command
    among them), and killing only the parent leaves those running in the checkout.
    """
    if not run.alive:
        return False
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(os.getpgid(run.pid), sig)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                os.kill(run.pid, sig)
            except OSError:
                return True
        deadline = time.time() + (_GRACE_S if sig == signal.SIGTERM else 1.0)
        while time.time() < deadline:
            if not run.alive:
                return True
            time.sleep(0.05)
    return True


def collect(cfg: dict, run: Run, now: Optional[float] = None) -> Optional[runner.RunResult]:
    """None while it is still running; the parsed outcome once it is not.

    Also the timeout: a run past ``background_timeout_s`` is killed here, because nothing
    else is watching it. The caller writes the lockout and the decision line -- what a
    limit hit or a failure *means* is policy, and this module is mechanics.
    """
    now = time.time() if now is None else now
    elapsed = run.elapsed(now)
    timed_out = False
    if run.alive:
        if elapsed < float(cfg["background_timeout_s"]):
            return None
        timed_out = True
        stop(run)

    def text(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    if timed_out:
        # Not parsed: a killed run's transcript ends mid-turn, so there is no envelope to
        # read and the honest report is that it was stopped, with the partial work left in
        # the tree for whoever collects it.
        result = runner.RunResult(
            ok=False, limit_hit=False, cost=0.0, turns=progress(run)["turns"],
            duration_s=elapsed, session_id=None, exit_code=-9, subtype="timeout",
            result=f"stopped after {elapsed:.0f}s, at the background_timeout_s ceiling of "
                   f"{int(cfg['background_timeout_s'])}s; whatever it had done is in the "
                   f"checkout uncommitted",
        )
    else:
        # exit_code 0, not the real one: a detached process cannot be reaped by a later
        # session. The envelope's own is_error is what decides, and a run that printed no
        # envelope is already an error to parse().
        result = runner.parse(text(transcript_path(run.id)), text(stderr_path(run.id)),
                              0, elapsed)

    run.collected = True
    run.outcome = result.as_dict(int(cfg["result_chars"]))
    _LAUNCHED.pop(run.id, None)
    try:
        _write(run)
    except OSError:
        pass
    holder = runlock.holder()
    if holder is None or holder.pid == run.pid:
        runlock.release()
    return result
