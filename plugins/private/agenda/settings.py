"""Agenda settings: ``$HERMES_HOME/agenda.yaml`` merged over the defaults below.

Outside Hermes' ``config.yaml`` for the same reason mail's and graft's are: Hermes
migrates and validates its own file, and this plugin should not depend on how it treats
a key it does not know.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    "bin": "gcalcli",
    "timeout_s": 60,
    # Days ahead, and the furthest the window may be stretched. A year of agenda is a
    # year of whereabouts in a model's context, which is the thing to keep bounded.
    "days": 7,
    "max_days": 60,
    # Empty means every calendar gcalcli is configured for. Named calendars narrow it.
    "calendars": [],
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
    """Defaults, overridden by agenda.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_AGENDA_CONFIG", str(hermes_home() / "agenda.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)
