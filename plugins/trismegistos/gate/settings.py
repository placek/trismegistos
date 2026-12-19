"""Gate settings: ``$HERMES_HOME/gate.yaml`` merged over the defaults below.

Outside Hermes' ``config.yaml`` for the same reason as the other local plugins: Hermes
migrates and validates its own file, and this plugin should not depend on how it treats a
key it does not know.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # The category tag that needs the user's yes. Skills declare their category in
    # metadata.hermes.tags; `rule` and `procedure` never reach the gate.
    "gated_tag": "orchestrator",
    # Where the categories are read from. Only `<root>/<name>/SKILL.md` is consulted, so a
    # skill the agent wrote into `.curated/` can neither be gated nor grant coverage.
    "skills_root": "",
    # Scratch root swept at session end; `<root>/<session>/` moves to `<root>/.last/`.
    "scratch_root": "/srv/data/projects/.scratch",
    "sweep_on_session_end": True,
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
    """Defaults, overridden by gate.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_GATE_CONFIG", str(hermes_home() / "gate.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)


def skills_root(cfg: Dict[str, Any] | None = None) -> Path:
    """The skills tree the categories are read from: the setting, else the profile's own."""
    cfg = cfg if cfg is not None else load()
    configured = str(cfg.get("skills_root") or "").strip()
    return Path(configured).expanduser() if configured else hermes_home() / "skills"


def scratch_root(cfg: Dict[str, Any] | None = None) -> Path:
    """The ephemeral workspace root: $TRISMEGISTOS_SCRATCH wins, then the setting."""
    cfg = cfg if cfg is not None else load()
    return Path(os.environ.get("TRISMEGISTOS_SCRATCH") or cfg["scratch_root"]).expanduser()
