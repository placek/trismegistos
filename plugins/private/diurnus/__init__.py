"""Plugin `diurnus` — the journal Paweł actually keeps, read off a snapshot.

- `config.py`   — where the snapshot and the note queue are, and the Polish,
- `snapshot.py` — reading it, and refusing a stale one,
- `schemas.py`  — what the model is told it can look up and write,
- `tools.py`    — the handlers: three read, one write,
- `check.py`    — what buddy can actually see, run by `make diurnus-check`.

**This replaced the `agenda` plugin, which replaced `ical`, which replaced
`gcal`.** Four sources for the same question in two months, and the reason this
one is different is worth stating: the previous three all answered "what is on
the calendar", and the question Paweł actually asks is "what do I have to do".

`diurnus-data` is a journal in [x]it — one file per day, plus a backlog. Its own
workflow already imports the Google calendar into it, with `#from=` provenance,
so this source is a superset of what `agenda` could see: the same hours and bin
collections, *plus* GGAuto, Duda Cars and the tyres for the MG, which no
calendar ever knew about.

What it gives up is the future. The journal has today, the past and the backlog;
a day's file does not exist until the app rolls over at midnight. So "co mam
jutro?" is now answered with an explanation rather than a list — accepted
knowingly, and the backlog still knows when the next recurring thing falls.

**Reading never parses [x]it here.** A parser in this package would drift from
the app's at the first format change, and the journal's own design document
forbids hand-building these files. The host runs the app's own parser and leaves
JSON; this package reads JSON.

**Writing is the first thing buddy can change outside this house** — and it is
still not this package doing it. `diurnus_note` drops plain text into a queue
directory; a unit on the host turns it into a `[?]` note using the app's state
machine, checks the result, commits and pushes. The app rejects a whole file
over one bad line, and that same file feeds the calendar import, so a note
composed in here could have blocked both. Composed by the app, it cannot.

The package is `diurnus` and not `journal` or `xit` — nothing in the standard
library is called that, which is the trap `agenda` was named around after a
package called `calendar` once shadowed `calendar.timegm` and broke
`email.utils`. The *tools* are `diurnus_*` because that is the word Paweł uses
for this journal.
"""
from __future__ import annotations

import logging

from . import config, schemas, snapshot, tools

logger = logging.getLogger(__name__)

__version__ = "1.0.0"

# `coding`, not a `diurnus` toolset of its own. Under this repo's profiles the session's
# toolsets come from `platform_toolsets`, and a tool registered to a name nobody lists is a
# tool nobody can call -- the same trap that left the mail profile with no mail tools.
TOOLSET = "coding"


def register(ctx) -> None:
    """Called once at startup: bind the tools."""
    for schema in schemas.ALL:
        handler = tools.HANDLERS.get(schema["name"])
        if handler is None:  # pragma: no cover - guards a typo in the tables
            logger.warning("diurnus: no handler for %s", schema["name"])
            continue
        ctx.register_tool(
            name=schema["name"], toolset=TOOLSET, schema=schema, handler=handler
        )

    # Say what is readable now. "4 tools registered" looks identical whether the
    # export timer has ever run or not, and the first symptom of it never having
    # run is buddy claiming not to know what day it is.
    snap = snapshot.load()
    if snap.problem is not None:
        logger.warning("diurnus: %d tools registered, but no usable snapshot at %s",
                       len(schemas.ALL), config.SNAPSHOT)
        return
    logger.info(
        "diurnus: %d tools registered; today = %s, %d dziś / %d backlog / %d minione, %.0f min old",
        len(schemas.ALL), snap.today, len(snap.place("today")),
        len(snap.place("backlog")), len(snap.place("past")), snap.age_minutes or 0)
