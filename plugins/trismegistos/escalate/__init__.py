"""trismegistos escalate: Claude Code as the rung above the local model."""
from __future__ import annotations

from .tool import register as _register


def register(ctx) -> None:
    _register(ctx)
