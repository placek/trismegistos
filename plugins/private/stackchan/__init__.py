"""trismegistos stackchan: the robot as a Hermes gateway platform.

Hermes owns the voice loop now -- STT on the way in, auto-TTS on the way out -- so this plugin
is the transport and the body, and nothing else. See docs/decisions/0006.

`adapter` is imported INSIDE register() rather than here: it needs `gateway.*`, and importing
it at package level would make `speech_text`, `device`, `audio` and `body` unimportable without
Hermes -- which is exactly how the tests reach them.
"""
from __future__ import annotations


def register(ctx) -> None:
    from . import adapter, body
    adapter.register_platform(ctx)
    # The body toolset. Registered here and bound to the adapter later, in `connect` -- at this
    # point the gateway has not built one, and may never (a bare session against this profile
    # has the tools and no robot, which the tools answer for rather than crash on).
    body.register(ctx)
