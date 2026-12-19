"""Corpus settings: ``$HERMES_HOME/corpus.yaml`` merged over the defaults below.

Outside Hermes' own ``config.yaml`` for the reason mail's and graft's are: Hermes migrates
and validates its file, and this plugin must not depend on how it treats a key it does not
know.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # Written by scripts/corpus.py and by nothing else; no code path in this plugin writes.
    "root": str(Path.home() / ".corpus"),
    # How many records a search returns, and how many matching lines it shows per record.
    # Bounds, not preferences: a search that returned whole transcripts would put an hour of
    # somebody else's conversation into a model's context, which is the one thing decision
    # 0007 says must not leave the corpus.
    "limit": 10,
    "max_limit": 50,
    "matches": 5,
    "match_chars": 300,
    # One slice of a record. An hour of speech is some 50,000 characters: `corpus_show` hands
    # over a part at a time and says how many parts there are, rather than one answer nothing
    # can hold.
    "chars": 6000,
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
    """Hermes' own YAML loader (ruamel-based; Hermes ships no PyYAML), PyYAML as the fallback
    for running the tests outside Hermes."""
    try:
        from hermes_yaml import safe_load
    except ImportError:
        from yaml import safe_load
    return safe_load(text)


def load(path: Path | None = None) -> Dict[str, Any]:
    """Defaults, overridden by corpus.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_CORPUS_CONFIG",
                                       str(hermes_home() / "corpus.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)


def root(cfg: Dict[str, Any] | None = None) -> Path:
    cfg = cfg if cfg is not None else load()
    return Path(str(cfg.get("root") or DEFAULTS["root"])).expanduser()
