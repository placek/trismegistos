"""The scratch sweep: one generation, moved rather than deleted.

The `scratch` rule skill puts everything temporary under
``$TRISMEGISTOS_SCRATCH/<session>/``. This clears it at session end so nothing is left
behind, and keeps exactly one generation in ``<root>/.last/`` so a session that died
mid-run has not taken its work with it.
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any, Optional

from . import settings

logger = logging.getLogger(__name__)

LAST = ".last"


def session_dir(session_id: str, root: Path) -> Optional[Path]:
    """``<root>/<session>``, or None when the id could name anything else. The sweep moves
    a directory, so the only paths it may ever resolve to are children of the root."""
    name = (session_id or "").strip()
    if not name or any(c in name for c in "/\\:") or name.startswith("."):
        return None
    candidate = root / name
    try:
        if candidate.resolve().parent != root.resolve():
            return None
    except OSError:
        return None
    return candidate


def sweep(session_id: str, root: Path | None = None) -> Optional[Path]:
    """Move this session's scratch directory to ``<root>/.last/``, replacing the previous
    generation. Returns where it went, or None when there was nothing to sweep."""
    root = root if root is not None else settings.scratch_root()
    source = session_dir(session_id, root)
    if source is None or not source.is_dir():
        return None
    if not any(source.iterdir()):
        source.rmdir()
        return None
    last = root / LAST
    if last.exists():
        shutil.rmtree(last)
    source.rename(last)
    return last


def on_session_end(session_id: str = "", **_: Any) -> None:
    try:
        cfg = settings.load()
        if not cfg.get("sweep_on_session_end", True):
            return
        moved = sweep(session_id, settings.scratch_root(cfg))
        if moved is not None:
            logger.info("gate: swept scratch for session %s into %s", session_id, moved)
    except Exception:
        logger.debug("gate: scratch sweep failed", exc_info=True)
