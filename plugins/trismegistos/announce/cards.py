"""The answer to a question the robot asked, spoken when it finally arrives.

A card outlives the turn that asked for it. `kanban_await` blocks a turn for up to 380 s --
Hermes abandons any tool call at 420 s -- and a Claude Code run takes as long as it takes, so
the asking session often stops waiting, and sometimes ends altogether. The answer then sits on
a board nobody is looking at.

So: every 20 s, in the gateway, read the board; for a card that is done and that `kanban_await`
MARKED as abandoned, say its summary out loud. A card waited through to the end is not
announced -- the conversation already reported it, and saying it twice is the chatter this
plugin exists to avoid.

Three decisions worth keeping:

* **The CLI, not the database.** `hermes kanban --board personal list --json` is a contract
  Hermes maintains; `<root>/kanban/boards/personal/kanban.db` is a schema that can change
  under a plugin with no warning at all. Two subprocesses per finished card, at a 20-second
  tick, against a board that holds a handful of rows.
* **The title carries the mark.** A card has no field for "nobody is waiting on this", and
  `tenant` means something else (multi-project isolation, which the dispatcher reads). A
  title prefix is visible to a person scanning the board, needs no schema, and is what
  `kanban_await` already writes when it gives up.
* **A claim file per card**, exactly as `runs.py` does it: the plugin loads in every process
  that uses this profile, and the same answer spoken twice is worse than late.

What is NOT announced: a card the asking turn waited out, a card still running, and a card
whose worker left no words. The last one is deliberate -- "zrobione" with nothing to report is
a sentence that makes somebody walk to a screen for nothing.
"""
from __future__ import annotations

import json
import logging
import os
import subprocess
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from . import settings

logger = logging.getLogger(__name__)

#: Longest a board read may take before it is abandoned. The CLI opens a SQLite file; a
#: second is already generous, and this runs on a timer nobody is waiting for.
TIMEOUT_S = 20.0


class Cards:
    """One pass is ``tick()``. The board reader is injected, so the deciding is testable
    against a list of dictionaries and no Hermes at all."""

    def __init__(self, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]], *,
                 read_board: Optional[Callable[[], List[dict]]] = None,
                 read_card: Optional[Callable[[str], dict]] = None,
                 claims_dir: Optional[Path] = None) -> None:
        section = dict(cfg.get("cards") or {})
        self._enabled = bool(section.get("enabled", True))
        self._poll_s = float(section.get("poll_s", 20))
        self._board = str(section.get("board", "personal"))
        self._prefix = str(section.get("title_prefix", "buddy:"))
        self._max_chars = int(section.get("max_chars", 220))
        self._read_board = read_board or self._list_done
        self._read_card = read_card or self._show
        self._claims = Path(claims_dir) if claims_dir else settings.state_dir() / "cards"
        self._speak = speak
        self._stop = threading.Event()

    # -- one pass --------------------------------------------------------------

    def tick(self) -> List[str]:
        """Announce every finished card the robot asked for. Returns their ids."""
        spoken: List[str] = []
        try:
            cards = self._read_board()
        except Exception:                                   # noqa: BLE001 - a timer
            logger.debug("announce: the board could not be read", exc_info=True)
            return spoken
        for card in cards or []:
            try:
                if self._consider(card):
                    spoken.append(str(card.get("id")))
            except Exception:                               # noqa: BLE001 - one bad row
                logger.debug("announce: card %s could not be read", card.get("id"),
                             exc_info=True)
        return spoken

    def _consider(self, card: dict) -> bool:
        card_id = str(card.get("id") or "")
        title = str(card.get("title") or "")
        if not card_id or not title.lower().startswith(self._prefix.lower()):
            return False
        if str(card.get("status") or "") != "done":
            return False
        if self._claimed(card_id):
            return False
        answer = self._answer(card_id, card)
        if not answer:
            # Finished with nothing to say. Claimed anyway: the next pass would reach the
            # same conclusion, and "gotowe" with no content sends somebody to a screen for
            # nothing.
            self._claim(card_id)
            logger.info("announce: card %s finished with no words to read out", card_id)
            return False
        if not self._claim(card_id):
            return False
        self._speak(answer, kind="card", key=f"card:{card_id}")
        return True

    def _answer(self, card_id: str, card: dict) -> str:
        """What the worker left: its run's `summary`, else the card's `result`.

        Two fields because they are two things. `kanban_complete`'s `summary` is the
        "human-readable handoff, 1-3 sentences" and lands on the RUN; `result` is its legacy
        one-liner and lands on the TASK. A worker that used either should be heard.
        """
        try:
            detail = self._read_card(card_id) or {}
        except Exception:                                   # noqa: BLE001
            detail = {}
        runs = detail.get("runs") or []
        summary = ""
        if isinstance(runs, list):
            for run in reversed(runs):
                if isinstance(run, dict) and str(run.get("summary") or "").strip():
                    summary = str(run["summary"]).strip()
                    break
        text = summary or str(detail.get("result") or card.get("result") or "").strip()
        return " ".join(text.split())[: self._max_chars]

    # -- the board ---------------------------------------------------------------

    def _hermes(self, args: Sequence[str]) -> Any:
        """`hermes kanban …`, as JSON. Returns None when the CLI said nothing usable."""
        done = subprocess.run(["hermes", "kanban", "--board", self._board, *args, "--json"],
                              capture_output=True, text=True, timeout=TIMEOUT_S)
        if done.returncode != 0:
            logger.debug("announce: hermes kanban %s exited %d: %s",
                         " ".join(args), done.returncode, done.stderr.strip()[:200])
            return None
        try:
            return json.loads(done.stdout or "null")
        except ValueError:
            return None

    def _list_done(self) -> List[dict]:
        rows = self._hermes(["list", "--status", "done"])
        return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []

    def _show(self, card_id: str) -> dict:
        row = self._hermes(["show", card_id])
        return row if isinstance(row, dict) else {}

    # -- the claim ---------------------------------------------------------------

    def _claimed(self, card_id: str) -> bool:
        return (self._claims / card_id).exists()

    def _claim(self, card_id: str) -> bool:
        try:
            self._claims.mkdir(parents=True, exist_ok=True)
            handle = os.open(str(self._claims / card_id),
                             os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            return False
        except OSError:
            logger.warning("announce: cannot write the claim for card %s; staying quiet",
                           card_id)
            return False
        os.close(handle)
        return True

    # -- the thread ----------------------------------------------------------------

    def start(self) -> Optional[threading.Thread]:
        if not self._enabled:
            return None
        thread = threading.Thread(target=self._loop, name="announce-cards", daemon=True)
        thread.start()
        return thread

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        while not self._stop.wait(self._poll_s):
            self.tick()


def register(ctx, cfg: Dict[str, Any], speak: Callable[..., Dict[str, Any]]) -> Optional[Cards]:
    from . import runs

    # The gateway only, for the same reason the run watcher is: every other process that
    # loads this plugin is gone long before a dispatched worker finishes.
    if not runs.is_gateway_process():
        return None
    cards = Cards(cfg, speak)
    cards.start()
    return cards
