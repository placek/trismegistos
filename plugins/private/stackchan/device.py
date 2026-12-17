"""The half of buddy's bridge that is not speech: the turn window and the command queue.

Hermes owns STT and TTS now, so what is left here is the part no model and no Hermes feature
covers -- that there is ONE robot having ONE conversation, and that whatever the agent queued
mid-turn reaches a device which only ever polls.

Deliberately free of HTTP and of asyncio: both are a transport over this, and both are much
harder to test than a window and a deque. The adapter owns the sockets.

The window holds the reply as BYTES. It used to hold the path auto-TTS wrote, and that was the
bug that made every spoken turn end in silence: ``base.py:4300-4307`` wraps the delivery in
``finally: os.remove(_tts_path)``, so the file is gone before the device's ``GET /reply`` ever
arrives. Holding a path here means holding a path to a file Hermes has already deleted.
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from collections import OrderedDict, deque
from typing import Any, Deque, Dict, List, NamedTuple, Optional

logger = logging.getLogger(__name__)


class Reply(NamedTuple):
    """A finished answer, ready to hand over: the audio and what the speaker needs to play it.

    ``rate`` travels with the bytes because the device needs it before the first sample. The
    firmware reads it from a response header (``net.h:11``, ``net.cpp:146``) and buddy's bridge
    re-chunks this into raw PCM, where there is no header left to carry it.
    """

    audio: bytes
    rate: int
    channels: int = 1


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
        #: Set while something is queued, so a caller can block instead of spinning. See `wait`.
        self._arrived = threading.Event()

    def put(self, command: Dict[str, Any]) -> None:
        with self._lock:
            self._items.append(command)        # maxlen evicts from the left
            self._arrived.set()

    def put_first(self, command: Dict[str, Any]) -> None:
        """Ahead of whatever is already queued. For a face, which is a STATE and not an event:
        the expression belongs on the robot before the mouth moves, and auto-TTS hands the
        audio over (``send_voice``) before the reply text that carries the emotion
        (``send``) -- so the face would otherwise land in the same drain, one step too late.
        """
        with self._lock:
            self._items.appendleft(command)    # maxlen evicts from the right here
            self._arrived.set()

    def drain(self) -> List[Dict[str, Any]]:
        """Everything queued, in one go. The device polls on its own task; handing it one
        command per round trip would show a face and a gesture seconds apart."""
        with self._lock:
            items, self._items = list(self._items), deque(maxlen=self._items.maxlen)
            self._arrived.clear()
        return items

    def wait(self, timeout: float) -> None:
        """Block until something is queued, or *timeout* passes. Returns nothing: the caller
        drains afterwards either way, because an empty list is a valid answer to a poll.

        This is what makes ``GET /commands?wait=`` a long poll rather than a hot loop. The
        device polls on its own FreeRTOS task with a 25-second blocking GET
        (``POLL_WAIT_S``, config.h:314); answering instantly would spin it at full speed.
        """
        if timeout > 0:
            self._arrived.wait(timeout)

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)


class ClipStore:
    """Audio the agent asked to be spoken outside a turn, waiting to be fetched.

    Separate from the turn window because it answers a different question. The window holds
    THE answer to what was just asked and hands it over once; this holds a line the agent chose
    to interject -- `stackchan_say`, a scheduled job -- which is not an answer to anything and
    must not displace one that is still being collected.

    Bounded and one-shot, like the window's reply: the device retries a failed fetch, and
    hearing an interjection twice is worse than not hearing it.
    """

    def __init__(self, limit: int = 8) -> None:
        self._clips: "OrderedDict[str, Reply]" = OrderedDict()
        self._limit = max(1, limit)
        self._lock = threading.Lock()

    def put(self, audio: bytes, rate: int, channels: int = 1) -> str:
        clip_id = uuid.uuid4().hex[:12]
        with self._lock:
            self._clips[clip_id] = Reply(audio=audio, rate=int(rate), channels=int(channels))
            while len(self._clips) > self._limit:
                self._clips.popitem(last=False)
        return clip_id

    def take(self, clip_id: str) -> Optional[Reply]:
        with self._lock:
            return self._clips.pop(clip_id, None)


class TurnWindow:
    """One turn at a time, and one delivery of its answer.

    A second clip arriving while the agent is still thinking must not start a second turn: the
    model would answer both and the speaker would read them over each other. The device cannot
    know that -- it records whenever somebody speaks -- so the refusal lives here.

    Both expiries live here rather than in the adapter, because this is what owns the reply and
    the clock it is measured against. Splitting them led to a pop-then-check ordering in the
    adapter that discarded a stale reply by taking it first.
    """

    def __init__(self, turn_ttl_s: float = 180.0, reply_ttl_s: float = 120.0) -> None:
        self._lock = threading.Lock()
        self._busy = False
        self._started = 0.0
        self._reply: Optional[Reply] = None
        self._reply_at = 0.0
        self._turn_ttl_s = float(turn_ttl_s)
        self._reply_ttl_s = float(reply_ttl_s)

    def begin(self) -> bool:
        """True when this turn may run; False when one already is.

        A turn that ended without ever calling ``send`` or ``send_voice`` leaves ``_busy`` set
        and nothing else clears it -- the adapter's ``except`` only covers a raised exception.
        That wedge used to be permanent: every later clip got 409 and the robot was deaf until
        the gateway restarted. So a window held past ``turn_ttl_s`` is treated as abandoned and
        taken over. Checked here rather than on a timer because this is the moment it matters:
        somebody is speaking again.
        """
        with self._lock:
            now = time.monotonic()
            if self._busy and (now - self._started) <= self._turn_ttl_s:
                return False
            self._busy = True
            self._started = now
            if self._reply is not None:
                logger.info("[buddy] window %04x: a new turn cleared %d bytes nobody collected",
                            id(self) & 0xffff, len(self._reply.audio))
            self._reply = None
            return True

    def finish(self) -> None:
        with self._lock:
            self._busy = False

    def offer_reply(self, audio: bytes, rate: int, channels: int = 1) -> None:
        """Hand the finished audio over for the device to collect.

        Logged, because this window was the one part of the turn with no record at all: the
        adapter logs what it synthesised and the base logs what it sent, and when the robot
        started speaking audio neither of them had produced, there was nothing to read. The
        stack is there for exactly that question -- WHO filled it -- and comes out once it has
        been answered.
        """
        with self._lock:
            self._reply = Reply(audio=audio, rate=int(rate), channels=int(channels))
            self._reply_at = time.monotonic()
        logger.info("[buddy] window %04x: %d bytes offered at %d Hz", id(self) & 0xffff,
                    len(audio), int(rate))

    def take_reply(self) -> Optional[Reply]:
        """The pending reply, once, and only while it is still worth hearing.

        A second fetch must not replay the answer -- the device retries a failed read, and
        hearing it twice is worse than not hearing it. Past ``reply_ttl_s`` the answer is stale
        enough that speaking it would be confusing rather than late, so it is dropped on the
        way out rather than handed over.
        """
        with self._lock:
            reply, self._reply = self._reply, None
            age = time.monotonic() - self._reply_at
        if reply is None:
            return None
        if age > self._reply_ttl_s:
            logger.info("[buddy] window: dropped %d bytes that had waited %.0fs",
                        len(reply.audio), age)
            return None
        logger.info("[buddy] window %04x: handed over %d bytes after %.1fs",
                    id(self) & 0xffff, len(reply.audio), age)
        return reply

    def interrupt(self) -> None:
        """Screen touch: the person changed their mind mid-answer. Drop the reply AND free
        the window, so the next thing they say is heard rather than refused as a double turn.
        """
        with self._lock:
            self._reply = None
            self._busy = False

    @property
    def busy(self) -> bool:
        with self._lock:
            return self._busy
