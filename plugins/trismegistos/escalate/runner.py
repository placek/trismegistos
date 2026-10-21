"""Running ``claude -p`` on the Max subscription, and reading what came back.

Recovered from the two-rung stack deleted in bedf95b, which is why the limit patterns and
the reset parsing look over-engineered for one rung: they are the only parts of that stack
that were expensive to get right, and none of them were wrong. What changed:

- One rung, so no ``rung`` argument, no OpenRouter branch, no child-process preamble, and
  no temporary usage file that only the other rung ever read.
- **Synchronous.** The old ``run`` was ``asyncio.create_subprocess_exec`` under an async
  tool handler. Hermes runs an ``is_async=True`` handler on a fresh thread
  (``model_tools._run_async``), and the CLI's human-approval callback lives in a
  ``threading.local()`` slot that is invisible from there — so an async handler cannot ask
  the user anything. Confirmation matters more than non-blocking here.
- ``max_turns`` is clamped. The old code passed an agent-supplied value straight through.
- A timeout is a failed ``RunResult``, not an exception, exactly as before: a timed-out run
  is an attempt that happened and has to be recorded like any other.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# What Claude Code prints when a subscription limit is used up. Deliberately broad: a false
# positive only locks Claude Code out briefly, a miss fails every task until the reset.
LIMIT_PATTERN = re.compile(
    r"(usage|rate|weekly|session)[ -]limit|limit (reached|exceeded|hit)|out of (extra )?usage|"
    r"hit your (\w+ )?limit|resets? (at|on|in) ",
    re.IGNORECASE,
)

# The `-p` wording of the reset time is undocumented; these cover the shapes seen in the
# interactive CLI, and have never been confirmed against a real headless limit hit. Every
# hit keeps its raw text in the lockout file, so a new shape can be added here from a real
# error rather than guessed at.
_EPOCH = re.compile(r"limit reached\|(\d{10})", re.IGNORECASE)
_RELATIVE = re.compile(
    r"resets?\s+in\s+(?:(?P<d>\d+)\s*(?:d|days?)\b\s*)?(?:(?P<h>\d+)\s*(?:h|hrs?|hours?)\b\s*)?"
    r"(?:(?P<m>\d+)\s*(?:m|mins?|minutes?)\b)?",
    re.IGNORECASE,
)
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_ABSOLUTE = re.compile(
    r"resets?\s+(?:at\s+|on\s+)?"
    rf"(?:(?P<wd>{'|'.join(_WEEKDAYS)})[a-z]*,?\s+|(?P<mon>{'|'.join(_MONTHS)})[a-z]*\.?\s+(?P<day>\d{{1,2}}),?\s+)?"
    r"(?:at\s+)?(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<ampm>am|pm)?",
    re.IGNORECASE,
)
_TZ_IN_TEXT = re.compile(r"\((UTC|[A-Za-z]+(?:/[A-Za-z0-9_+-]+)+)\)")
_MAX_LOCKOUT_S = 8 * 24 * 3600

# Variables that would silently switch the Max path to pay-per-token API billing or to
# another endpoint. Stripped on every run. CLAUDE_CONFIG_DIR and HOME are deliberately
# NOT in here: the Max login lives in that directory, and stripping it was a bug once.
_AUTH_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL")


class EscalateError(RuntimeError):
    """A run could not be started. Distinct from a run that started and failed."""


def reset_time(text: str, now: float, default_tz: str) -> Optional[float]:
    """When a limit error says the limit resets (epoch seconds), or None if it does not say.

    Clock times without a date mean their next occurrence; anything that is not in the
    future, or more than about a week out, is treated as unreadable.
    """
    found = _parse_reset(text, now, default_tz)
    if found is None or not now < found <= now + _MAX_LOCKOUT_S:
        return None
    return found


def _parse_reset(text: str, now: float, default_tz: str) -> Optional[float]:
    m = _EPOCH.search(text)
    if m:
        return float(m.group(1))
    m = _RELATIVE.search(text)
    if m and any(m.group(k) for k in ("d", "h", "m")):
        return now + sum(int(m.group(k) or 0) * s for k, s in (("d", 86400), ("h", 3600), ("m", 60)))
    m = _ABSOLUTE.search(text)
    # Neither minutes nor am/pm is too ambiguous to act on: "resets 3" could be anything.
    if not m or (m.group("minute") is None and m.group("ampm") is None):
        return None
    tz_match = _TZ_IN_TEXT.search(text)
    try:
        zone = ZoneInfo(tz_match.group(1) if tz_match else default_tz)
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo(default_tz)
    hour, minute = int(m.group("hour")), int(m.group("minute") or 0)
    ampm = (m.group("ampm") or "").lower()
    if ampm == "pm" and hour < 12:
        hour += 12
    elif ampm == "am" and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    local_now = datetime.fromtimestamp(now, zone)
    if m.group("mon"):
        month = _MONTHS.index(m.group("mon").lower()[:3]) + 1
        try:
            at = local_now.replace(month=month, day=int(m.group("day")), hour=hour, minute=minute,
                                   second=0, microsecond=0)
        except ValueError:
            return None
        if at < local_now - timedelta(days=1):
            at = at.replace(year=at.year + 1)
        return at.timestamp()
    at = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if m.group("wd"):
        at += timedelta(days=(_WEEKDAYS.index(m.group("wd").lower()[:3]) - local_now.weekday()) % 7)
        if at <= local_now:
            at += timedelta(days=7)
    elif at <= local_now:
        at += timedelta(days=1)
    return at.timestamp()


def when(until: Optional[float], tz: str) -> Optional[str]:
    """A reset time as something to tell a person, in their timezone."""
    if not until:
        return None
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        zone = ZoneInfo("UTC")
    return datetime.fromtimestamp(until, zone).strftime("%a %d %b %H:%M %Z")


@dataclass
class RunResult:
    ok: bool
    limit_hit: bool
    cost: float
    turns: Optional[int]
    duration_s: float
    session_id: Optional[str]
    result: str
    exit_code: int

    def as_dict(self, result_chars: int) -> dict:
        d = asdict(self)
        if len(self.result) > result_chars:
            d["result"] = self.result[:result_chars] + f"\n…[truncated, {len(self.result)} chars total]"
        return d


def check_dir(path_str: str, roots: List[str], what: str = "workdir") -> Path:
    """A directory inside one of *roots*, resolved first so ``..`` and a symlink pointing
    out of the roots are both caught rather than only lexically compared."""
    path = Path(path_str).expanduser().resolve()
    if not path.is_dir():
        raise EscalateError(f"{what} does not exist: {path}")
    allowed = [Path(r).expanduser().resolve() for r in roots]
    if not any(path == root or root in path.parents for root in allowed):
        raise EscalateError(f"{what} {path} is outside the allowed roots {[str(r) for r in allowed]}")
    return path


def check_ticket(ticket_str: str, workdir: Path) -> Path:
    """The ticket file, which must sit inside the workdir.

    The path is agent-supplied and its contents are read into the judge state and the
    approval prompt. Without this it is an arbitrary-file-read oracle that prints a
    trimmed file wherever the user is looking.
    """
    path = Path(ticket_str).expanduser().resolve()
    if not path.is_file():
        raise EscalateError(f"ticket does not exist: {path}")
    if workdir != path.parent and workdir not in path.parents:
        raise EscalateError(f"ticket {path} is outside the workdir {workdir}")
    return path


def command(cfg: dict, brief: str, max_turns: Optional[int] = None) -> List[str]:
    """``claude -p``, with the turn cap clamped.

    No ``--add-dir``: its help is "additional directories to allow tool access to", so it
    widens access and cannot narrow it — with cwd already the workdir it would be a no-op
    at best. No ``--permission-mode`` unless configured; see settings.DEFAULTS for why.
    """
    ceiling = int(cfg["max_turns_ceiling"])
    turns = min(int(max_turns or cfg["max_turns"]), ceiling)
    cmd = [cfg["bin"], "-p", brief, "--output-format", "json",
           "--max-turns", str(turns),
           "--allowedTools", ",".join(cfg["allowed_tools"])]
    if cfg.get("permission_mode"):
        cmd += ["--permission-mode", str(cfg["permission_mode"])]
    return cmd


def environment(base: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """The child's environment with the API-billing switches removed.

    This is the one guard that makes it structurally impossible for a Max-subscription run
    to fall through to metered per-token billing or a different endpoint.
    """
    env = dict(base if base is not None else os.environ)
    return {k: v for k, v in env.items() if k not in _AUTH_VARS}


def parse(stdout: str, stderr: str, exit_code: int, duration_s: float) -> RunResult:
    """Read ``--output-format json``; tolerate a non-JSON failure.

    Scans stdout backwards for the first parseable JSON object, so banner and log noise
    printed before the result envelope does not hide it. A run that printed no JSON at all
    is an error by definition.
    """
    data: dict = {}
    for line in reversed(stdout.strip().splitlines()):
        try:
            data = json.loads(line)
            break
        except ValueError:
            continue
    text = str(data.get("result") or "") or (stderr.strip() or stdout.strip())
    is_error = bool(data.get("is_error")) or exit_code != 0 or not data
    limit_hit = is_error and bool(LIMIT_PATTERN.search(f"{text}\n{stderr}"))
    return RunResult(
        ok=not is_error, limit_hit=limit_hit,
        cost=float(data.get("total_cost_usd") or 0.0),
        turns=data.get("num_turns"), duration_s=round(duration_s, 1),
        session_id=data.get("session_id"), result=text, exit_code=exit_code,
    )


def run(cfg: dict, brief: str, workdir: Path, max_turns: Optional[int] = None,
        base_env: Optional[Dict[str, str]] = None) -> RunResult:
    """Run it and read the result. Raises EscalateError only when it could not start."""
    cmd = command(cfg, brief, max_turns)
    timeout = float(cfg["timeout_s"])
    started = time.monotonic()
    try:
        proc = subprocess.run(
            cmd, cwd=str(workdir), env=environment(base_env),
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            timeout=timeout, check=False,
        )
    except FileNotFoundError as exc:
        raise EscalateError(f"command not found: {cmd[0]} (is the claude CLI installed?)") from exc
    except subprocess.TimeoutExpired:
        return RunResult(False, False, 0.0, None, round(time.monotonic() - started, 1), None,
                         f"timed out after {timeout:.0f}s", -9)
    return parse(proc.stdout or "", proc.stderr or "", proc.returncode, time.monotonic() - started)
