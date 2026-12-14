"""Stack-chan settings: ``$HERMES_HOME/stackchan.yaml`` merged over the defaults below.

Outside Hermes' own config.yaml for the reason graft's, mail's and agenda's are: Hermes
migrates and validates that file, and this plugin should not depend on how it treats a key it
does not know.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # The device is on the LAN, so this binds beyond localhost -- the one place in this stack
    # that does. buddy's bridge made the same exception for the same reason (BRIDGE_BIND).
    "bind": "0.0.0.0",
    "port": 8700,
    # Shared secret in `X-Buddy-Token`. Empty disables the check, which is what buddy shipped;
    # on a LAN with an ESP32 that cannot do TLS it is a doorbell, not a lock.
    "token": "",
    # How many commands may wait for a device that has stopped polling. The oldest are dropped
    # first -- a robot coming back from an hour asleep wants the newest face, not the backlog.
    "queue_limit": 64,
    # Seconds the device may take to collect a finished reply before it is dropped. Past this
    # the answer is stale enough that speaking it would be confusing rather than late.
    "reply_ttl_s": 120,
    # Longest clip the device may upload. 16 kHz mono 16-bit is 32 kB/s, so this is ~60s.
    "max_upload_bytes": 2_000_000,
}


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes"))).expanduser()


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in (over or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _safe_load(text: str) -> Any:
    try:
        from hermes_yaml import safe_load
    except ImportError:
        from yaml import safe_load
    return safe_load(text)


def load(path: Path | None = None) -> Dict[str, Any]:
    """Defaults, overridden by stackchan.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_STACKCHAN_CONFIG",
                                       str(hermes_home() / "stackchan.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)
