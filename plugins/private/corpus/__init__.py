"""trismegistos corpus: read the transcripts of Paweł's own recordings, as a Hermes tool."""
from __future__ import annotations

from .tool import register as _register


def register(ctx) -> None:
    _register(ctx)
