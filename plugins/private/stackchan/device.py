"""The half of buddy's bridge that is not speech: the turn window and the command queue.

Hermes owns STT and TTS now, so what is left here is the part no model and no Hermes feature
covers -- that there is ONE robot having ONE conversation, and that whatever the agent queued
mid-turn reaches a device which only ever polls.

Deliberately free of HTTP and of asyncio: both are a transport over this, and both are much
harder to test than a window and a deque. The adapter owns the sockets.
"""
from __future__ import annotations

import threading
from collections import deque
from typing import Any, Deque, Dict, List, Optional


class CommandQueue:
    """Faces, gestures and clips waiting for the device's next poll.

    Bounded, and the bound drops the OLDEST: a full queue means nobody collected for a while,
    and when the robot comes back the newest face is the true one. buddy's bridge made the same
    choice (`enqueue`, app.py:1224) after the opposite one left a robot working through a
    backlog of expressions it no longer had any reason to wear.
    """

    def __init__(self, limit: int = 64) -> None:
        self._items: Deque[Dict[str, Any]] = deque(maxlen=max(1, limit))
        self._lock = threading.Lock()

    def put(self, command: Dict[str, Any]) -> None:
        with self._lock:
            self._items.append(command)        # maxlen evicts from the left

    def drain(self) -> List[Dict[str, Any]]:
        """Everything queued, in one go. The device polls on its own task; handing it one
        command per round trip would show a face and a gesture seconds apart."""
        with self._lock:
            items, self._items = list(self._items), deque(maxlen=self._items.maxlen)
        return items

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)


class TurnWindow:
    """One turn at a time, and one delivery of its answer.

    A second clip arriving while the agent is still thinking must not start a second turn: the
    model would answer both and the speaker would read them over each other. The device cannot
    know that -- it records whenever somebody speaks -- so the refusal lives here.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._busy = False
        self._reply: Optional[str] = None
        self._generation = 0

    def begin(self) -> bool:
        """True when this turn may run; False when one already is."""
        with self._lock:
            if self._busy:
                return False
            self._busy = True
            self._reply = None
            return True

    def finish(self) -> None:
        with self._lock:
            self._busy = False

    def offer_reply(self, audio_path: str) -> None:
        """Hand the finished audio over for the device to collect."""
        with self._lock:
            self._reply = audio_path

    def take_reply(self) -> Optional[str]:
        """The pending reply, once. A second fetch must not replay the answer -- the device
        retries a failed read, and hearing it twice is worse than not hearing it."""
        with self._lock:
            reply, self._reply = self._reply, None
            return reply

    def interrupt(self) -> None:
        """Screen touch: the person changed their mind mid-answer. Drop the reply AND free
        the window, so the next thing they say is heard rather than refused as a double turn.
        """
        with self._lock:
            self._reply = None
            self._busy = False
            self._generation += 1

    @property
    def busy(self) -> bool:
        with self._lock:
            return self._busy
