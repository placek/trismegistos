"""Repo-picker settings: ``$HERMES_HOME/repo.yaml`` merged over the defaults below.

Outside Hermes' ``config.yaml`` for the same reason graft's are: Hermes migrates and
validates its own file, and this plugin should not depend on how it treats an unknown key.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    # Each root holds organisation folders, each holding repositories: <root>/<org>/<repo>.
    # It is also the only place a session's cwd may be moved to: the sandbox container
    # mounts these paths and nothing else, so a cwd outside them resolves to /root there,
    # and nothing reports it.
    "roots": ["/srv/data/projects"],
    # A search that matches more than this lists the first ones and asks for a longer query.
    "list_limit": 40,
}


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes"))).expanduser()


def _safe_load(text: str) -> Any:
    try:
        from hermes_yaml import safe_load
    except ImportError:
        from yaml import safe_load
    return safe_load(text)


def load(path: Path | None = None) -> Dict[str, Any]:
    """Defaults, overridden by repo.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_REPO_CONFIG", str(hermes_home() / "repo.yaml")))
    out = copy.deepcopy(DEFAULTS)
    if not path.is_file():
        return out
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    out.update(data)
    return out
