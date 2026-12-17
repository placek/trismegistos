"""Announcement settings: ``$HERMES_HOME/announce.yaml`` merged over the defaults below.

Outside Hermes' own config.yaml for the reason graft's, gate's and escalate's are: Hermes
migrates and validates that file, and this plugin should not depend on how it treats a key it
does not know.

Sectioned, unlike escalate's flat file, because the four triggers have nothing in common
except the socket they speak through -- a floor in seconds means a different thing to a
delegated run than it does to a prompt waiting for an answer.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # The `buddy` platform's own socket, which is loopback by design (stackchan.yaml: bind).
    # Not the bridge on 8700: the bridge's /api/clip takes a finished WAV, bypasses the turn
    # window, and is documented there as the operator's diagnostic way in. This address is
    # the robot's brain, and the brain is what knows whether it is mid-sentence.
    "url": "http://127.0.0.1:8701/announce",
    # Must match `token` in stackchan.yaml. Empty on both sides means the check is off, which
    # is what a loopback socket behind a LAN bridge already is.
    "token": "",
    # Short. Every caller here is a hook on somebody's critical path -- a tool that just
    # finished, a prompt about to be shown -- and none of them may wait on a robot.
    "timeout_s": 3.0,
    # Platforms whose own answer is already spoken through this speaker. Announcing to the
    # robot what the robot is about to say is the one duplicate this cannot take back.
    "skip_platforms": ["buddy"],
    "decisions": {
        "enabled": True,
        # How long a prompt may sit before the robot mentions it. The whole point of the
        # delay: an approval answered in two seconds is one you were already looking at, and
        # being told about it afterwards is noise. Measured against nothing but taste -- turn
        # it down if the robot feels slow, up if it feels chatty.
        "delay_s": 20,
        # The kinds `approval/human_input_hooks.py` fires. `approval` is the dangerous-command
        # gate and the orchestrator gate; `clarify` is the agent's own closed questions;
        # `sudo` is a password prompt; `elicitation` is an MCP server asking.
        "kinds": ["approval", "clarify", "sudo", "elicitation"],
    },
    "work": {
        "enabled": True,
        # The floor `announce_done` is refused below, measured from the first tool call of the
        # current stretch. BOTH have to be crossed: a long wait with two tool calls in it is a
        # model thinking, and thirty greps in ninety seconds is a model searching. Work worth
        # announcing is long AND busy.
        "floor_s": 600,
        "floor_tools": 25,
    },
    "cards": {
        "enabled": True,
        # The board and the prefix that say "nobody is listening for this one any more".
        # `kanban_await` marks a card when it stops waiting for it, and only those are read
        # out: a card the orchestrator waited through to the end has already been reported in
        # the conversation, and saying it again out loud is the chatter this plugin avoids.
        #
        # buddy no longer writes cards at all -- it reads mail, the calendar and the journal
        # itself, read-only (the sixth amendment to docs/decisions/0006). So the only board
        # here is the one heavy and claude work on.
        "board": "default",
        "title_prefix": "await:",
        "poll_s": 20,
        # The worker's summary is "1-3 sentences" by its own schema; this is the backstop for
        # one that wrote an essay, and it truncates rather than refusing.
        "max_chars": 220,
    },
    "runs": {
        "enabled": True,
        # How often the watcher reads the run records. A hand-off runs for tens of minutes;
        # being told within half a minute of it finishing is immediate enough, and the read is
        # a handful of stats on a directory that holds a few files.
        "poll_s": 20,
        # A run whose record has not been touched in this long is claimed WITHOUT speaking.
        # It is what stops a gateway restart -- or this plugin being enabled for the first
        # time -- from reciting a week of finished hand-offs into the room.
        "stale_s": 3600,
        # escalate's own `settings.state_dir()/runs`. Named here rather than imported so that
        # one plugin's settings never load another's; if escalate's state dir moves, this is
        # the line that follows it.
        "runs_dir": "",
    },
}


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes"))).expanduser()


def state_dir() -> Path:
    """Where the claim files live: one empty file per run already announced.

    Beside escalate's state rather than inside it, because it is this plugin's memory of what
    it has said and nothing else reads it.
    """
    return hermes_home() / "announce"


def runs_dir(cfg: Dict[str, Any]) -> Path:
    configured = str(((cfg.get("runs") or {}).get("runs_dir") or "")).strip()
    return Path(configured).expanduser() if configured else hermes_home() / "escalation" / "runs"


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
    """Defaults, overridden by announce.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_ANNOUNCE_CONFIG",
                                       str(hermes_home() / "announce.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)
