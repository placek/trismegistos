"""Where the journal is, and the Polish this plugin speaks.

One path, and it is a git checkout rather than an export: `/srv/data/projects/placek/diurnus-data`,
the repository the diurnus app syncs with. The snapshot this plugin used to read
(`/srv/data/buddy-diurnus/journal.json`, written every five minutes by a host timer that ran the
app's own parser) is gone, and so is the note queue beside it -- see `__init__.py` for why that
design was right until the thing producing it was deleted.

Nothing here reaches the network at import time and nothing holds a credential. The pull and the
push use the ssh key in Paweł's gpg-agent, reached through the gateway unit's `SSH_AUTH_SOCK`;
`git.py` owns that and says what it costs.
"""
from __future__ import annotations

import os
from pathlib import Path

#: The journal's own checkout. Everything this plugin reads and writes is inside it.
REPO = Path(os.environ.get("DIURNUS_REPO",
                           "/srv/data/projects/placek/diurnus-data")).expanduser()

#: The backlog, which is the only file this plugin writes. One name, from the app's own
#: `files.ts: BACKLOG`; a day file is `<YYYY-MM-DD>.xit` beside it.
BACKLOG = "BACKLOG.xit"

#: The app's settings: the category table (which `#tag` is a category rather than text) and
#: `format`, which must say `xit` for anything here to be reading the right files at all.
SETTINGS = ".diurnus.toml"

#: Longest single entry this plugin will write. Long enough for a task somebody dictated,
#: short enough that a misheard monologue does not land in a git commit.
NOTE_MAX_CHARS = int(os.environ.get("DIURNUS_NOTE_MAX", "280") or 280)

#: How many entries one `diurnus_note` call may add. A list of errands is the normal case; a
#: hundred of them is a model that misread a transcript as a backlog.
NOTE_MAX_ITEMS = int(os.environ.get("DIURNUS_NOTE_MAX_ITEMS", "12") or 12)

WEEKDAYS = ("poniedziałek", "wtorek", "środa", "czwartek",
            "piątek", "sobota", "niedziela")

MONTHS = ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
          "lipca", "sierpnia", "września", "października", "listopada",
          "grudnia")

#: What the model may write in `day`, and what it means. Note there is no "jutro": the journal
#: has no future days at all -- a day's file appears at the app's midnight rollover.
RELATIVE_DAYS = {
    "dziś": 0, "dzisiaj": 0, "today": 0,
    "wczoraj": -1, "yesterday": -1,
}

#: The four xit markers, as words to read out. `[~]` is *failed*, not "ongoing" -- verified in
#: the app's `src/lib/xit/line.ts`, where the box table is open/done/failed/note. Getting that
#: backwards would have the agent congratulate Paweł on things he gave up on.
MARKERS = {
    "open": "do zrobienia",
    "done": "zrobione",
    "failed": "nieudane",
    "note": "notatka",
}
