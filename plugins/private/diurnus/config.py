"""Where the journal snapshot is, where notes go, and the Polish buddy speaks.

Ported from placek/buddy, where this ran inside a container against two bind
mounts. Here it runs host-side in the gateway process, so the defaults are the
host paths the same systemd units already write and drain -- nothing else in
the package changed, because nothing else in it was container-bound.

Nothing here reaches anything. No credential, no git, no network: the journal
lives in Paweł's own checkout with the SSH key that pushes it, and this package
sees one JSON file it only reads plus one directory it may drop text into. That
asymmetry is the whole design -- reading cannot be stale-by-surprise and writing
cannot corrupt a file that the diurnus app parses strictly.

Two producers of notes is FINE and worth saying, because it looks like a race and
is not: while buddy's own hermes is still up, both it and this plugin append
timestamped files to one queue, and the single `.path` unit drains every file it
finds oldest-first. Producers only ever add; the drainer takes all of them.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

#: The snapshot the host timer writes (`buddy-diurnus.timer`, every 5 minutes, via
#: the diurnus app's own parser). Read-only by convention, not by mount, now that
#: this runs on the host: nothing in this package opens it for writing.
SNAPSHOT = Path(os.environ.get("DIURNUS_DIR", "/srv/data/buddy-diurnus")) / "journal.json"

#: Where a note is dropped for the host to write properly. Writable, and the
#: ONLY thing in this plugin that writes anywhere. Deliberately not the journal:
#: the app rejects a whole file over one bad line, so buddy never touches it.
QUEUE = Path(os.environ.get("DIURNUS_QUEUE", "/srv/data/buddy-diurnus-queue"))

#: Longest note buddy may queue. Long enough for a sentence somebody said out
#: loud, short enough that a misheard monologue does not land in a git commit.
NOTE_MAX_CHARS = int(os.environ.get("DIURNUS_NOTE_MAX", "280") or 280)


def _minutes(value: str | None, fallback: int) -> int:
    """A setting read at import must not be able to stop the plugin loading.

    Same guard as `agenda`'s, for the same reason: this module is imported while
    hermes wires up its plugins, so a typo in .env would take the whole agent
    down over a journal setting. Zero and negatives are rejected too — they
    would mark every snapshot stale on arrival.
    """
    try:
        minutes = int(str(value).strip())
    except (TypeError, ValueError):
        if value is not None:
            logging.getLogger(__name__).warning(
                "diurnus: DIURNUS_STALE_MINUTES=%r is not a number, using %d",
                value, fallback)
        return fallback
    if minutes <= 0:
        logging.getLogger(__name__).warning(
            "diurnus: DIURNUS_STALE_MINUTES=%d would make every snapshot stale, "
            "using %d", minutes, fallback)
        return fallback
    return minutes


STALE_AFTER_MINUTES = _minutes(os.environ.get("DIURNUS_STALE_MINUTES"), 30)

WEEKDAYS = ("poniedziałek", "wtorek", "środa", "czwartek",
            "piątek", "sobota", "niedziela")

MONTHS = ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
          "lipca", "sierpnia", "września", "października", "listopada",
          "grudnia")

#: What the model may write in `day`, and what it means. Note there is no
#: "jutro": the journal has no future days at all — they do not exist until the
#: app rolls over at midnight. A tool asked about tomorrow must say so.
RELATIVE_DAYS = {
    "dziś": 0, "dzisiaj": 0, "today": 0,
    "wczoraj": -1, "yesterday": -1,
}

#: The four xit markers, as words to read out. `[~]` is *failed*, not "ongoing"
#: — verified in the app's own `src/lib/xit/line.ts`, where the box table is
#: open/done/failed/note. Getting that backwards would have buddy congratulate
#: Paweł on things he gave up on.
MARKERS = {
    "open": "do zrobienia",
    "done": "zrobione",
    "failed": "nieudane",
    "note": "notatka",
}
