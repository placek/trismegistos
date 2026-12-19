"""The orchestrator gate: a ``pre_tool_call`` hook over ``skill_view``.

Why a hook rather than an instruction. Hermes has no gate on loading a skill: frontmatter
carries no approval key and ``disable-model-invocation`` is ignored, so "ask before you
start an orchestrator" written in prose is a rule the model may skip. A ``pre_tool_call``
hook returning ``{"action": "approve", ...}`` routes the call to the same human gate that
guards dangerous shell commands, and the harness -- not the agent -- dispatches it.

Why the user's own slash command is not gated. ``/ship`` typed by a human goes through
``agent/skill_commands.py``, which calls ``skill_view`` as a function; hooks fire only on
model-issued tool calls. Asking a human to confirm what they just typed is noise, so this
asymmetry is the feature, not a gap.

Coverage. One yes covers the tree the orchestrator announced: a nested orchestrator passes
when a parent approved earlier in the session names it in its own ``SKILL.md`` body. Edges
and categories are read from ``<skills_root>/<name>/SKILL.md`` only -- never from
``.curated/`` or an external dir -- so a skill the agent wrote itself cannot grant passage.
"""
from __future__ import annotations

import logging
import re
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Set

from . import settings

logger = logging.getLogger(__name__)

SKILL_TOOL = "skill_view"

_lock = threading.Lock()
_approved: Dict[str, Set[str]] = {}      # session key -> orchestrators already approved
_edges: Dict[str, Set[str]] = {}         # orchestrator -> the skills its body names
_tags: Dict[str, Optional[str]] = {}     # skill -> its category tag


def _frontmatter(path: Path) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    data = settings._safe_load(parts[1]) or {}
    return data if isinstance(data, dict) else {}


def _skill_md(name: str, root: Path) -> Optional[Path]:
    """``<root>/<name>/SKILL.md``, and nothing else. A name that tries to climb out of the
    tree (a path separator, a leading dot, a plugin-qualified ``plugin:skill``) is not ours
    to judge: it gets no tag, so it is neither gated nor a source of coverage."""
    if not name or any(c in name for c in "/\\:") or name.startswith("."):
        return None
    candidate = root / name / "SKILL.md"
    try:
        resolved = candidate.resolve()
        if resolved.parent.parent != root.resolve():
            return None
    except OSError:
        return None
    return candidate if candidate.is_file() else None


def category(name: str, root: Path) -> Optional[str]:
    """The category tag the skill declares, read once per process."""
    with _lock:
        if name in _tags:
            return _tags[name]
    tag = None
    path = _skill_md(name, root)
    if path is not None:
        try:
            hermes_meta = (_frontmatter(path).get("metadata") or {}).get("hermes") or {}
            tags = hermes_meta.get("tags") or []
            tags = [tags] if isinstance(tags, str) else list(tags)
            known = [str(t).strip() for t in tags if str(t).strip() in
                     ("rule", "procedure", "orchestrator")]
            tag = known[0] if len(known) == 1 else None
        except Exception:
            logger.debug("gate: unreadable frontmatter for %s", name, exc_info=True)
    with _lock:
        _tags[name] = tag
    return tag


def announced(parent: str, root: Path) -> Set[str]:
    """The skills *parent*'s body names, so its one yes can cover them."""
    with _lock:
        if parent in _edges:
            return _edges[parent]
    names: Set[str] = set()
    path = _skill_md(parent, root)
    if path is not None:
        body = path.read_text(encoding="utf-8")
        for child in (p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
            if child != parent and re.search(rf"(?<![\w-]){re.escape(child)}(?![\w-])", body):
                names.add(child)
    with _lock:
        _edges[parent] = names
    return names


def _reason(name: str, root: Path) -> str:
    path = _skill_md(name, root)
    description = ""
    if path is not None:
        description = str(_frontmatter(path).get("description") or "").strip()
    first = description.split(". ")[0].rstrip(".")
    tail = f": {first}" if first else ""
    return f"/{name} is an orchestrator — it runs other skills and writes to the repo{tail}"


_warned_root = False


def _warn_root_once(root: Path) -> None:
    """A skills root that is not there reads every skill as untagged, which would disable
    the gate without a word. Said once per process, loudly enough to find in the log."""
    global _warned_root
    if not _warned_root:
        _warned_root = True
        logger.warning("gate: skills root %s does not exist, so no skill is gated; set "
                       "skills_root in gate.yaml", root)


def _session(session_id: str) -> str:
    return session_id or "-"


def mark_approved(session_id: str, name: str) -> None:
    """A ``skill_view`` that executed was either approved at the gate or never gated."""
    with _lock:
        _approved.setdefault(_session(session_id), set()).add(name)


def is_covered(session_id: str, name: str, root: Path) -> bool:
    with _lock:
        parents = set(_approved.get(_session(session_id), ()))
    if name in parents:
        return True
    return any(name in announced(parent, root) for parent in parents)


def forget_session(session_id: str) -> None:
    with _lock:
        _approved.pop(_session(session_id), None)


def _target(tool_name: str, args: Optional[Dict[str, Any]]) -> Optional[str]:
    """The skill whose ``SKILL.md`` this call loads, or None when the call is something
    else: another tool, a reference file of a skill already loaded, a malformed call."""
    if tool_name != SKILL_TOOL or not isinstance(args, dict):
        return None
    if str(args.get("file_path") or "").strip():
        return None
    name = str(args.get("name") or "").strip()
    return name or None


def pre_tool_call(tool_name: str = "", args: Optional[Dict[str, Any]] = None,
                  session_id: str = "", **_: Any) -> Optional[Dict[str, Any]]:
    """Escalate a model-issued load of an orchestrator to the human-approval gate."""
    try:
        cfg = settings.load()
        if not cfg.get("enabled", True):
            return None
        name = _target(tool_name, args)
        if name is None:
            return None
        root = settings.skills_root(cfg)
        if not root.is_dir():
            _warn_root_once(root)
            return None
        if category(name, root) != cfg.get("gated_tag", "orchestrator"):
            return None
        if is_covered(session_id, name, root):
            return None
        return {"action": "approve", "message": _reason(name, root),
                "rule_key": f"orchestrator:{name}"}
    except Exception:
        # An observer that cannot decide must not break the turn; the gate's own
        # fail-closed logic covers the case where it is reached and errors.
        logger.debug("gate: pre_tool_call failed", exc_info=True)
        return None


def post_tool_call(tool_name: str = "", args: Optional[Dict[str, Any]] = None,
                   session_id: str = "", error_type: str = "", error_message: str = "",
                   **_: Any) -> None:
    """Remember the orchestrator that actually loaded: a blocked call never gets here, so
    this is the yes, and the tree it announced rides on it for the rest of the session."""
    try:
        if error_type or error_message:
            return
        name = _target(tool_name, args)
        if name is None:
            return
        cfg = settings.load()
        root = settings.skills_root(cfg)
        if category(name, root) == cfg.get("gated_tag", "orchestrator"):
            mark_approved(session_id, name)
    except Exception:
        logger.debug("gate: post_tool_call failed", exc_info=True)


def on_session_end(session_id: str = "", **_: Any) -> None:
    forget_session(session_id)


def reset_caches() -> None:
    """Tests only: the tag and edge caches are process-lifetime by design."""
    with _lock:
        _approved.clear()
        _edges.clear()
        _tags.clear()
