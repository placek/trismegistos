"""The operator's yes, carried from the session that asked to the worker that spends it.

`claude_task` asks the human-approval gate before it spends the subscription, and that works
because somebody is sitting there. A kanban worker has nobody: the gate fails closed, so a
card-driven run would simply refuse. Moving the question into the worker does not help either --
it would hang for minutes on a prompt nobody can see.

So the yes is taken where the human is (the session that writes the card) and **carried** to
the worker as a one-time token. The alternative was a line in the card body saying "approved";
the card body is written by the model, so that line is forgeable by inattention rather than by
malice, which is worse -- a local 27B rewriting a brief would reproduce it without ever
deciding to.

Three properties, each the answer to a way this could be cheated or break:

* **Bound to the work.** The file records a digest of the brief and the workdir. A token minted
  for "sprawdź testy w X" cannot start "przepisz Y": the worker recomputes the digest and
  refuses a mismatch. Without that, one approval would authorise anything a later card asked.
* **One shot.** `consume` deletes before it returns True. A retried card, a second dispatcher,
  a card reopened by hand -- none of them get a second run on one yes.
* **Perishable.** A token nobody used in `TTL_S` is swept. Otherwise an abandoned card leaves a
  file on disk that means "you may spend money", indefinitely.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import uuid
from pathlib import Path
from typing import Optional, Tuple

from . import settings

logger = logging.getLogger(__name__)

#: How long an unused token stays valid. Long enough for a dispatcher tick, a queue and a
#: coffee; short enough that yesterday's abandoned card cannot authorise today's run.
TTL_S = 6 * 3600


def _dir() -> Path:
    return settings.state_dir() / "approvals"


def digest(brief: str, workdir: str) -> str:
    """What the token is bound to. Whitespace-normalised, because the brief that reaches the
    worker has been through a card body and may come back re-wrapped."""
    material = " ".join(str(brief or "").split()) + "\0" + str(workdir or "").rstrip("/")
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:32]


def mint(brief: str, workdir: str, *, now: Optional[float] = None) -> str:
    """Record an approval and return its id. Raises only if the state dir is unwritable --
    which must stop the card from being created at all, rather than yield a card nobody can
    run."""
    token = uuid.uuid4().hex[:16]
    path = _dir()
    path.mkdir(parents=True, exist_ok=True)
    (path / f"{token}.json").write_text(json.dumps({
        "at": now or time.time(),
        "digest": digest(brief, workdir),
        "workdir": str(workdir),
    }), encoding="utf-8")
    sweep(now=now)
    return token


def consume(token: str, brief: str, workdir: str, *,
            now: Optional[float] = None) -> Tuple[bool, str]:
    """``(True, "")`` once, for the work it was minted for. Otherwise ``(False, reason)``.

    Every refusal names itself, because the worker has to put the reason in the card: "no
    token", "stale" and "does not match this brief" send the operator to three different
    places.
    """
    name = "".join(ch for ch in str(token or "") if ch.isalnum())
    if not name:
        return False, "karta nie niesie tokenu zgody"
    path = _dir() / f"{name}.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return False, "token zgody już zużyty albo nigdy nie istniał"
    except (OSError, ValueError):
        return False, "token zgody jest nieczytelny"

    if (now or time.time()) - float(record.get("at") or 0) > TTL_S:
        _unlink(path)
        return False, f"token zgody przeterminowany (ważny {TTL_S // 3600} h)"
    if record.get("digest") != digest(brief, workdir):
        # NOT consumed: a mismatch means this token belongs to some other card, and eating it
        # here would also break the card it was minted for.
        return False, "token zgody nie pasuje do tego zadania ani katalogu"
    _unlink(path)
    return True, ""


def sweep(*, now: Optional[float] = None) -> int:
    """Remove expired tokens. Returns how many went."""
    gone = 0
    try:
        entries = list(_dir().glob("*.json"))
    except OSError:
        return 0
    for entry in entries:
        try:
            at = float(json.loads(entry.read_text(encoding="utf-8")).get("at") or 0)
        except (OSError, ValueError):
            at = 0.0
        if (now or time.time()) - at > TTL_S:
            _unlink(entry)
            gone += 1
    if gone:
        logger.info("escalate: swept %d expired approval token(s)", gone)
    return gone


def _unlink(path: Path) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass
