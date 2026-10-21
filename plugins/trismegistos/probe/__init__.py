"""trismegistos probe: a throwaway experiment on the human-approval gate."""
from __future__ import annotations

from .tool import register as _register


def register(ctx) -> None:
    _register(ctx)
