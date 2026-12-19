"""Running ``claude -p`` on the Max subscription, and reading what came back.

Recovered from the two-rung stack deleted in bedf95b, which is why the limit patterns and
the reset parsing look over-engineered for one rung: they are the only parts of that stack
that were expensive to get right, and none of them were wrong. What changed:

- One rung, so no ``rung`` argument, no OpenRouter branch, no child-process preamble, and
  no temporary usage file that only the other rung ever read.
- **Synchronous.** The old ``run`` was ``asyncio.create_subprocess_exec`` under an
  ``is_async=True`` handler. Hermes bridges those through ``model_tools._run_async``, which
  waits on ``future.result(timeout=300)`` — a hardcoded cap below this plugin's own 380 s
  timeout, so an async handler would be abandoned before the subprocess it started. (The
  thread-local approval callback, which an earlier draft blamed, turned out not to matter:
  the gate prompts from a worker thread too.)
- ``max_turns`` is clamped. The old code passed an agent-supplied value straight through.
- A timeout is a failed ``RunResult``, not an exception, exactly as before: a timed-out run
  is an attempt that happened and has to be recorded like any other.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# What Claude Code prints when a subscription limit is used up. Deliberately broad: a false
# positive only locks Claude Code out briefly, a miss fails every task until the reset.
# Note what is NOT here: a bare "resets at/in". The recovered pattern included it, and
# because parse() matches against the model's own final message, any failed run whose
# report happened to contain "resets in" locked the rung out for up to eight days. That was
# survivable when there were other rungs to fall to; with one rung a false positive is the
# expensive direction. Detecting a limit and reading when it resets are separate jobs:
# this decides the former, reset_time the latter.
LIMIT_PATTERN = re.compile(
    r"(usage|rate|weekly|session)[ -]limit|limit (reached|exceeded|hit)|out of (extra )?usage|"
    r"hit your (\w+ )?limit",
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

# Everything that outranks the /login subscription credential in Claude Code's auth
# precedence. The stack this recovers stripped only the first three, which does not
# enforce "the Max plan is what pays" -- a Bedrock or Vertex flag, an OAuth token or a
# federation id in the environment would all have won instead.
#
# A denylist cannot be complete, so `deny_env_extra` in escalate.yaml exists to add to it
# without a code change. An allowlist would be stronger but risks breaking auth in ways
# that cannot be tested without spending real quota.
#
# HOME is deliberately NOT here, and neither is CLAUDE_CONFIG_DIR: the subscription
# credential lives in ~/.claude/.credentials.json, reached through HOME when
# CLAUDE_CONFIG_DIR is unset (it is unset on this box). Stripping either was a bug once.
_AUTH_VARS = (
    "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
    "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_PROFILE",
    "ANTHROPIC_FEDERATION_RULE_ID", "ANTHROPIC_ORGANIZATION_ID",
    "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY",
)


class EscalateError(RuntimeError):
    """A run could not be started. Distinct from a run that started and failed."""


# Where `claude` lives when PATH does not say. The run is a subprocess of HERMES, and
# Hermes under systemd has the unit's PATH -- graft, the system bins and the baked FHS
# list -- not the login shell's. On this box the binary is in the user's nix profile,
# which is on no login-independent PATH at all, so `which` inside the gateway found
# nothing while `which` in a terminal found 2.1.223. The result was `failed_to_start:
# command not found`, and the model read the message as "install it" and reached for its
# terminal -- which is the container, where installing it would change nothing.
#
# Searched in order, after PATH. Set `bin` to an absolute path in escalate.yaml to skip
# all of this.
_BIN_FALLBACKS = (
    "~/.nix-profile/bin", "~/.local/bin", "~/.local/share/trismegistos/tools/claude/bin",
    "~/.claude/local", "~/.bun/bin", "~/.npm-global/bin", "~/node_modules/.bin",
    "/run/current-system/sw/bin", "/usr/local/bin", "/usr/bin",
)


def resolve_bin(bin_setting: str) -> str:
    """The absolute path to the CLI, or EscalateError naming what was searched.

    An absolute or relative path in `bin` is taken as given (and must be executable); a
    bare name is looked up on PATH first, then in _BIN_FALLBACKS.
    """
    raw = (bin_setting or "claude").strip()
    candidate = Path(raw).expanduser()
    if os.sep in raw or raw.startswith("~"):
        if os.access(candidate, os.X_OK):
            return str(candidate)
        raise EscalateError(f"escalate.bin is {raw}, which is not an executable file")
    found = shutil.which(raw)
    if found:
        return found
    for directory in _BIN_FALLBACKS:
        candidate = Path(directory).expanduser() / raw
        if os.access(candidate, os.X_OK):
            return str(candidate)
    raise EscalateError(
        f"{raw} is not on this process's PATH and not in any known location. This runs as a "
        "subprocess of Hermes ON THE HOST, so the terminal's container is the wrong place to "
        "look and installing it there changes nothing. Either put its directory on the "
        "gateway's PATH (`make enable-gateway` writes that drop-in) or set `bin` to the "
        f"absolute path in escalate.yaml. PATH searched: {os.environ.get('PATH', '')}")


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
    subtype: Optional[str] = None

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


def git_state(workdir: Path) -> tuple:
    """``(commit_sha, dirty_file_count)`` for the checkout, or ``(None, None)``.

    The dirty count is for the approval prompt. Hermes' own checkpoints cover edits Hermes
    makes; they do not cover a subprocess's, so an escalated run editing a tree that
    already has uncommitted work is exactly the thing a person should know before saying
    yes -- and exactly the thing they cannot see from the tool call.
    """
    def git(*argv: str) -> str:
        return subprocess.run(["git", "-C", str(workdir), *argv], capture_output=True,
                              text=True, timeout=15, check=True).stdout
    try:
        sha = git("rev-parse", "HEAD").strip()[:12]
        dirty = len([l for l in git("status", "--porcelain").splitlines() if l.strip()])
        return sha, dirty
    except (OSError, subprocess.SubprocessError):
        return None, None


def command(cfg: dict, brief: str, max_turns: Optional[int] = None, *,
            stream: bool = False) -> List[str]:
    """``claude -p``, with the turn cap clamped.

    No ``--add-dir``: its help is "additional directories to allow tool access to", so it
    widens access and cannot narrow it — with cwd already the workdir it would be a no-op
    at best. No ``--permission-mode`` unless configured; see settings.DEFAULTS for why.

    *stream* is the backgrounded door (``background.py``). It swaps the single envelope for
    ``stream-json``, which prints an event per turn as it happens, so a run nobody is
    waiting on still has progress to report; ``parse`` reads the final ``result`` event out
    of that JSONL with the same reverse scan. It also takes its turn cap from the
    ``background_*`` keys, because a run given an hour is given more turns than one given
    six minutes.
    """
    if stream:
        turns = min(int(max_turns or cfg["background_max_turns"]),
                    int(cfg["background_max_turns_ceiling"]))
    else:
        turns = min(int(max_turns or cfg["max_turns"]), int(cfg["max_turns_ceiling"]))
    cmd = [resolve_bin(cfg["bin"]), "-p", brief,
           "--output-format", "stream-json" if stream else "json",
           "--max-turns", str(turns),
           "--allowedTools", ",".join(cfg["allowed_tools"])]
    if stream:
        # `-p --output-format stream-json` has historically refused to run without it, and
        # it is what makes the per-turn events appear rather than only the final envelope.
        cmd.append("--verbose")
    if cfg.get("permission_mode"):
        cmd += ["--permission-mode", str(cfg["permission_mode"])]
    if cfg.get("max_budget_usd"):
        cmd += ["--max-budget-usd", str(cfg["max_budget_usd"])]
    return cmd


def environment(base: Optional[Dict[str, str]] = None, extra=()) -> Dict[str, str]:
    """The child's environment with the API-billing switches removed.

    This is the one guard that makes it structurally impossible for a Max-subscription run
    to fall through to metered per-token billing or a different endpoint.
    """
    env = dict(base if base is not None else os.environ)
    deny = set(_AUTH_VARS) | {str(k) for k in (extra or ())}
    return {k: v for k, v in env.items() if k not in deny}


def parse(stdout: str, stderr: str, exit_code: int, duration_s: float) -> RunResult:
    """Read ``--output-format json``; tolerate a non-JSON failure.

    Scans stdout backwards for the first parseable JSON object, so banner and log noise
    printed before the result envelope does not hide it. A run that printed no JSON at all
    is an error by definition.
    """
    data: dict = {}
    body = stdout.strip()
    # Whole-body first: whether `--output-format json` emits compact or pretty-printed
    # JSON on a given version is undocumented, and a reverse LINE scan finds nothing in a
    # multi-line object -- which would make every run report ok=False with no cost, turns
    # or session id. Then the line scan, which is what tolerates banner noise before the
    # envelope.
    try:
        whole = json.loads(body)
        data = whole if isinstance(whole, dict) else {}
    except ValueError:
        for line in reversed(body.splitlines()):
            try:
                parsed = json.loads(line)
            except ValueError:
                continue
            if isinstance(parsed, dict):
                data = parsed
                break
    text = str(data.get("result") or "") or (stderr.strip() or stdout.strip())
    is_error = bool(data.get("is_error")) or exit_code != 0 or not data
    limit_hit = is_error and bool(LIMIT_PATTERN.search(f"{text}\n{stderr}"))
    return RunResult(
        ok=not is_error, limit_hit=limit_hit,
        cost=float(data.get("total_cost_usd") or 0.0),
        turns=data.get("num_turns"), duration_s=round(duration_s, 1),
        session_id=data.get("session_id"), result=text, exit_code=exit_code,
        # "ran out of turns" and "tried and failed" are different things to whoever reads
        # this next: the first says raise the cap, the second says the ticket is wrong.
        subtype=str(data.get("subtype") or "") or None,
    )


def run(cfg: dict, brief: str, workdir: Path, max_turns: Optional[int] = None,
        base_env: Optional[Dict[str, str]] = None) -> RunResult:
    """Run it and read the result. Raises EscalateError only when it could not start."""
    cmd = command(cfg, brief, max_turns)
    timeout = float(cfg["timeout_s"])
    started = time.monotonic()
    try:
        proc = subprocess.run(
            cmd, cwd=str(workdir), env=environment(base_env, cfg.get("deny_env_extra") or ()),
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
            timeout=timeout, check=False,
        )
    except FileNotFoundError as exc:
        # resolve_bin ran before this, so reaching here means the path it returned went
        # away between resolution and exec.
        raise EscalateError(f"{cmd[0]} disappeared between resolving it and running it") from exc
    except subprocess.TimeoutExpired:
        # Keyword-constructed on purpose: the recovered code built this positionally with
        # nine arguments, so dropping or reordering a field silently shifted every value.
        return RunResult(ok=False, limit_hit=False, cost=0.0, turns=None,
                         duration_s=round(time.monotonic() - started, 1), session_id=None,
                         result=f"timed out after {timeout:.0f}s", exit_code=-9,
                         subtype="timeout")
    return parse(proc.stdout or "", proc.stderr or "", proc.returncode, time.monotonic() - started)
