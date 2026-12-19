"""trismegistos gate: an orchestrator skill needs the user's yes, and scratch leaves no trace."""
from __future__ import annotations

from . import hook, sweep


def register(ctx) -> None:
    ctx.register_hook("pre_tool_call", hook.pre_tool_call)
    ctx.register_hook("post_tool_call", hook.post_tool_call)
    ctx.register_hook("on_session_end", hook.on_session_end)
    ctx.register_hook("on_session_end", sweep.on_session_end)
