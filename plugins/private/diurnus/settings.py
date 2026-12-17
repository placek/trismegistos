"""Diurnus settings: ``$HERMES_HOME/diurnus.yaml`` merged over the defaults below.

Outside Hermes' own config.yaml for the same reason mail's and agenda's are: Hermes migrates
and validates that file, and this plugin should not depend on how it treats a key it does not
know.

**The file is per profile and that is the whole point of this module.** `$HERMES_HOME` of a
named profile IS that profile's own home, so `read_only: true` in buddy's `diurnus.yaml`
takes `diurnus_note` out of the robot's hands while the orchestrator, reading its own copy,
keeps it. No second plugin, no toolset gymnastics, no branch in the handler: the tool is
simply never registered where it must not be called.

Why that switch exists at all: buddy answers out loud in about two seconds, which it can only
do with `enable_thinking: false`. A model that does not think has no business committing to a
git repository — and `diurnus_note` appends a line, commits and pushes. Mail and the calendar
need no such switch, because neither can write anything: the subcommand is a literal in each
of those plugins and no path reaches `notmuch tag` or `gcalcli add`.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # When true, only the readers are registered: `diurnus_today` and `diurnus_backlog`.
    # Default false, so the orchestrator -- whose home has no diurnus.yaml at all -- keeps the
    # full set, and a profile that must not write says so explicitly in its own file.
    "read_only": False,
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
    """Hermes' own YAML loader (ruamel-based; Hermes does not ship PyYAML), PyYAML as the
    fallback for running the tests outside Hermes."""
    try:
        from hermes_yaml import safe_load
    except ImportError:
        from yaml import safe_load
    return safe_load(text)


def load(path: Path | None = None) -> Dict[str, Any]:
    """Defaults, overridden by diurnus.yaml when it exists. Never raises on a missing file.

    A file that cannot be parsed is the one case this does NOT swallow: a typo in the profile
    that is supposed to be read-only would otherwise hand the robot a writer, which is the
    exact failure this switch exists to prevent.
    """
    path = path or Path(os.environ.get("TRISMEGISTOS_DIURNUS_CONFIG",
                                       str(hermes_home() / "diurnus.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)


def read_only(cfg: Dict[str, Any] | None = None) -> bool:
    return bool((cfg if cfg is not None else load()).get("read_only", False))
