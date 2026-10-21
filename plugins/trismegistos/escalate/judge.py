"""Asking the effort shim what it thinks, over loopback.

The shim holds the one preloaded Laya instance (effort/laya_judge.py). This is a stdlib
client so the plugin needs no torch of its own: the alternative was a second 5.6 GB venv,
or paying Laya's ~16 s cold build on the critical path while the user waits for a proposal.

A judge that cannot be reached is **not** a silent yes and **not** a silent no. It returns
`down` with a reason, and the caller still puts the proposal to the user — saying there is
no number and why. Escalation must not become unavailable because a classifier is.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Optional


@dataclass
class Verdict:
    p: Optional[float]          # None when the judge could not answer
    threshold: Optional[float]
    over: Optional[bool]
    error: Optional[str] = None

    @property
    def down(self) -> bool:
        return self.error is not None

    def sentence(self) -> str:
        """How this reads to a person deciding whether to spend quota."""
        if self.down:
            return f"Laya could not be asked ({self.error}), so there is no number for this one."
        side = "at or above" if self.over else "below"
        return (f"Laya puts P(beyond the local model) at {self.p:.2f}, {side} the "
                f"{self.threshold:.2f} threshold.")


def ask(cfg: dict, question: str, state: str) -> Verdict:
    body = json.dumps({"question": question, "state": state}).encode()
    req = urllib.request.Request(cfg["judge_url"], data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=float(cfg["judge_timeout_s"])) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode()).get("error", "")
        except (ValueError, AttributeError, OSError):
            detail = ""
        return Verdict(None, None, None, f"the judge returned {exc.code}: {detail or exc.reason}")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return Verdict(None, None, None, f"the effort shim is not answering: {exc}")
    try:
        # The threshold comes from the shim, never from this plugin: one owner, so the two
        # cannot drift and a proposal can always show the number it was compared against.
        return Verdict(float(data["p"]), float(data["threshold"]), bool(data["over"]))
    except (KeyError, TypeError, ValueError) as exc:
        return Verdict(None, None, None, f"the judge's answer was malformed ({exc}): {str(data)[:200]}")
