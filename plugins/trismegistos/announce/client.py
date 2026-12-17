"""The socket out: one POST, three seconds, no exceptions.

``urllib`` and not ``httpx``, which Hermes ships and the bridge uses: every caller here is a
hook running on somebody else's thread -- a tool that has just returned, a prompt about to be
drawn, a watcher loop -- and the standard library is the one dependency that cannot be absent
from whichever process that thread belongs to.

Failure is always an answer and never an exception. A robot that is unplugged, a gateway that
is restarting, a platform that was never connected: each of those is a normal Tuesday for this
plugin, and none of them may reach the thing that triggered the announcement. The answer is
logged at debug and dropped.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Any, Callable, Dict

logger = logging.getLogger(__name__)

#: What a caller gets when the announcement never left this process.
Speaker = Callable[..., Dict[str, Any]]


def speaker(cfg: Dict[str, Any]) -> Speaker:
    """A callable that pushes one line at the robot. Bound to *cfg*, so the triggers carry no
    configuration of their own beyond their own section."""
    url = str(cfg.get("url") or "")
    token = str(cfg.get("token") or "")
    timeout = float(cfg.get("timeout_s") or 3.0)

    def speak(text: str, *, kind: str = "", key: str = "") -> Dict[str, Any]:
        if not url:
            return {"spoken": False, "reason": "no announce url configured"}
        payload = json.dumps({"text": text, "kind": kind, "key": key}).encode("utf-8")
        request = urllib.request.Request(url, data=payload, method="POST")
        request.add_header("Content-Type", "application/json")
        if token:
            request.add_header("X-Buddy-Token", token)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                answer = json.loads(response.read() or b"{}")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            # The robot's brain is in another process and may be down. Not this plugin's
            # problem to solve and not the trigger's problem to hear about.
            logger.debug("announce: %s did not take %r: %s", url, kind or text[:40], exc)
            return {"spoken": False, "reason": str(exc)}
        if isinstance(answer, dict):
            if not answer.get("spoken"):
                logger.debug("announce: the robot refused %r: %s", kind or text[:40],
                             answer.get("reason"))
            return answer
        return {"spoken": False, "reason": "an answer that is not an object"}

    return speak
