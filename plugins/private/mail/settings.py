"""Mail settings: ``$HERMES_HOME/mail.yaml`` merged over the defaults below.

Kept outside Hermes' ``config.yaml`` for the same reason graft's are: Hermes migrates and
validates its own file, and this plugin should never depend on how it treats a key it does
not know.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    "bin": "notmuch",
    "timeout_s": 60,
    # How many threads a search returns, and how many characters of one message body
    # mail_show will hand the model. Both are bounds, not preferences: every byte that
    # crosses here enters a model's context, and a 200-message thread would put the
    # entire correspondence there in one tool call.
    "limit": 20,
    "max_limit": 100,
    "body_chars": 4000,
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
    """Defaults, overridden by mail.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_MAIL_CONFIG", str(hermes_home() / "mail.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)
