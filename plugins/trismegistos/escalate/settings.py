"""Escalation settings: ``$HERMES_HOME/escalate.yaml`` merged over the defaults below.

Kept outside Hermes' ``config.yaml`` on purpose: Hermes migrates and validates its own
file, and this plugin should never depend on how it treats a key it does not know.

Flat, not sectioned. The stack this replaces kept ``result_chars`` and ``workdir_roots``
under a ``claude`` section and then read them for the OpenRouter rung too; with one rung
there is no section to read from the wrong one.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    "bin": "claude",
    # 380, not the 1800 the deleted stack used, because 1800 was never achievable.
    # Hermes abandons a sequential tool call at 420 s
    # (agent/tool_executor.py: _DEFAULT_CONCURRENT_TOOL_TIMEOUT_S), and the exemption list
    # is a hardcoded frozenset of {delegate_task, manage_connections} that a plugin cannot
    # join. Past the deadline the model is told the tool timed out while the claude
    # subprocess is NOT killed -- it keeps editing the checkout as an orphan, and the
    # orchestrator is instructed to retry, which asks for approval again and starts a
    # second claude in the same tree.
    #
    # So the subprocess must always die before Hermes gives up on it. Raising this means
    # raising timeouts.tools.sequential_call in profile/config.yaml too, which raises the
    # deadline for every other tool as well.
    "timeout_s": 380,
    # The backgrounded door (`claude_task`) is not subject to any of that: nothing waits on
    # it, so Hermes' deadline never applies and the process is the plugin's to kill. An
    # hour is a normal length for work handed over whole, and the ceiling is only there so
    # a wedged run is eventually ended by something other than the user noticing.
    "background_timeout_s": 7200,
    "background_max_turns": 60,
    "background_max_turns_ceiling": 200,
    # The brief is the user's own words, passed through to argv. Capped because a model
    # that pastes a whole conversation in here would hand it to the receiver whole.
    "brief_chars": 8000,
    "max_turns": 15,
    # An agent-supplied max_turns is clamped to this. The stack this replaces passed
    # int(args["max_turns"]) straight through with no ceiling.
    "max_turns_ceiling": 40,
    # Bash is SCOPED, not bare. This run is not sandboxed: the orchestrator's own
    # terminal() goes to trismegistos-sandbox, but `claude` is a subprocess of Hermes on
    # the host with your user's privileges -- a strictly larger blast radius than the
    # orchestrator has. A bare "Bash" entry would hand that over whole.
    #
    # These are the commands a ticket's acceptance check plausibly needs here. Tune them
    # per project: a ticket needing something absent fails visibly, which is the right
    # direction. Note `git push` is deliberately absent while commit and stash are not --
    # local history is recoverable, a push is not.
    #
    # mcp__graft stays because `claude -p` loads a project's .mcp.json itself and this
    # allow-list would otherwise deny the graft tools docs/issues/graft/02 was closed on.
    "allowed_tools": [
        "Read", "Edit", "Write", "Grep", "Glob", "mcp__graft",
        "Bash(pytest *)", "Bash(make *)", "Bash(uv *)", "Bash(python3 *)",
        "Bash(ls *)", "Bash(cat *)", "Bash(rg *)", "Bash(grep *)",
        "Bash(git status)", "Bash(git diff *)", "Bash(git log *)",
        "Bash(git add *)", "Bash(git commit *)", "Bash(git stash *)",
    ],
    # escalate refuses any workdir outside these roots. It commits nothing itself, but it
    # hands a strong model a shell there, so this is the blast radius.
    "workdir_roots": ["/srv/data/projects"],
    "result_chars": 8000,
    # A limit error with no readable reset locks Claude Code out this long; the next task
    # after that tries again and re-locks if the limit still holds.
    "limit_fallback_s": 3600,
    # For reading a stated reset time and printing it back.
    "timezone": "Europe/Warsaw",
    # dontAsk: reads inside the working dirs plus pre-approved tools, and ANYTHING that
    # would prompt is denied rather than hanging. That is behaviourally what `-p` already
    # does on 2.1.223, but stated rather than inherited -- the `-p` default is a moving
    # target across versions, and a later one hands the decision to the `auto` classifier.
    # Pinning it makes allowed_tools the boundary by contract.
    #
    # The others are wrong here: `manual`/`default` runs reads only; `acceptEdits` still
    # prompts for arbitrary Bash, so with nobody to answer the acceptance command is
    # denied; `plan` executes nothing; `auto` replaces the allow-list with a classifier's
    # judgement; `bypassPermissions` is refused outright unless the session was launched
    # with --dangerously-skip-permissions, and would make allowed_tools decorative.
    "permission_mode": "dontAsk",
    # Optional per-run cost ceiling (--max-budget-usd). Subagent spend counts toward it.
    # A cheaper and more legible control than any lockout machinery; empty leaves it off.
    "max_budget_usd": "",
    # The effort shim's judge endpoint. Must name the shim's port: see scripts/stack.py.
    "judge_url": "http://127.0.0.1:8090/judge",
    "judge_timeout_s": 20,
    # The judge state is ticket + failure, and laya_judge.ask keeps the TAIL of whatever
    # it is handed (TAIL_CHARS = 3000). Budget both halves here so that slice is a no-op;
    # left to ask(), the ticket is what would silently disappear.
    "ticket_chars": 2000,
    "failure_chars": 900,
}


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes"))).expanduser()


def state_dir() -> Path:
    """Where the lockout and the decision log live. Two files, one of them growing."""
    return hermes_home() / "escalation"


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in (over or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _safe_load(text: str) -> Any:
    """Hermes' own YAML loader (ruamel-based; Hermes does not ship PyYAML), PyYAML as the
    fallback for running the tests outside Hermes."""
    try:
        from hermes_yaml import safe_load
    except ImportError:
        from yaml import safe_load
    return safe_load(text)


def load(path: Path | None = None) -> Dict[str, Any]:
    """Defaults, overridden by escalate.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_ESCALATE_CONFIG",
                                       str(hermes_home() / "escalate.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)
