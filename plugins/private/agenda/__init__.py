"""trismegistos agenda: read the local calendar through gcalcli, as a Hermes tool."""
from __future__ import annotations

from .tool import register as _register


def register(ctx) -> None:
    _register(ctx)
