"""Plugin `diurnus` — the journal Paweł actually keeps, read out of its own repository.

- `config.py`  — where the checkout is, and the Polish,
- `settings.py`— `diurnus.yaml`, per profile, carrying `read_only`,
- `journal.py` — the `[x]it` format: reading it, and composing a line that will parse,
- `git.py`     — pull, commit, push, and the ssh key this host reaches them with,
- `schemas.py` — what the model is told it can look up and write,
- `tools.py`   — the handlers: two read, three write (note, edit, drop),
- `check.py`   — what the profile can actually see, run by `make diurnus-check`.

**This replaced the `agenda` plugin, which replaced `ical`, which replaced `gcal`** — and it
has now replaced its own first version. The first three all answered "what is on the
calendar", and the question Paweł actually asks is "what do I have to do"; `diurnus-data` is a
journal in [x]it, one file per day plus a backlog, whose own workflow imports the Google
calendar into it with `#from=` provenance. So this source is a superset of what `agenda` could
see.

What changed in this version is only where the bytes come from, and the reason is worth
keeping. The first version read a JSON snapshot that a host timer produced every five minutes
with the app's own parser, and it was right to: a parser here can drift from the app's, while
one run by the app cannot. Then the exporter was deleted -- `tools/buddy/` in the journal's
repo kept only `node_modules`, the unit exited 254 every five minutes, and the snapshot froze
two days back saying `today: 2026-12-15`. For a month the tools answered "my data are stale"
in a confident voice. **A parser that might drift beats a snapshot that is certainly dead**, so
reading moved into `journal.py`, which says in its own docstring how the drift is managed.

Writing moved with it, and gained the thing it never had: entries go to the **backlog**, as
tasks or notes, composed here, appended, re-parsed, committed and pushed. The old design
dropped plain text into a queue for the host to turn into a note, because "the app rejects a
whole file over one bad line, and that same file feeds the calendar import". That hazard is
real and did not go away -- it is answered by `append_to_backlog`, which rolls the file back if
the write would add a single parse error, rather than by a queue whose drainer no longer exists.

**Two profiles, and the difference between them is the writer.** The orchestrator carries the
full set; the robot at the desk carries only the readers, because `read_only: true` in its own
`diurnus.yaml` stops `diurnus_note` from ever being registered there. That switch exists for
one reason: buddy answers out loud in two seconds, which it can only do with
`enable_thinking: false`, and a model that does not think has no business committing to a git
repository. The robot can say what is on today; it cannot write into the day.

The journal's own checkout is mounted into no container at all. This package runs host-side in
the gateway, so `terminal()` and `read_file` cannot reach the files from any profile, and every
other container has an empty directory mounted over the path. Asking for the journal means
calling one of these tools -- which is the only shape in which "the tools are the access" is a
fact rather than a promise.

The package is `diurnus` and not `journal` or `xit` — nothing in the standard library is called
that, which is the trap `agenda` was named around after a package called `calendar` once
shadowed `calendar.timegm` and broke `email.utils`. The *tools* are `diurnus_*` because that is
the word Paweł uses for this journal.
"""
from __future__ import annotations

import logging

from . import config, journal, schemas, settings, tools

logger = logging.getLogger(__name__)

__version__ = "2.0.0"

# `coding`, not a `diurnus` toolset of its own. Under this repo's profiles the session's
# toolsets come from `platform_toolsets`, and a tool registered to a name nobody lists is a
# tool nobody can call -- the same trap that left the mail profile with no mail tools.
TOOLSET = "coding"


#: The tools a read-only profile gets. Named rather than derived from "everything that does
#: not write", because the question a reader of this file asks is "what does the robot have",
#: and a negative definition answers it only after reading three more files.
READERS = ("diurnus_today", "diurnus_backlog")


def register(ctx) -> None:
    """Called once at startup: bind the tools.

    Under `read_only` the writer is not registered at all -- not disabled, not guarded inside
    the handler. A tool that is absent cannot be called by a model that misread its own
    instructions, which is the difference between a switch and a request.
    """
    cfg = settings.load()
    allowed = READERS if settings.read_only(cfg) else tuple(s["name"] for s in schemas.ALL)
    for schema in schemas.ALL:
        if schema["name"] not in allowed:
            continue
        handler = tools.HANDLERS.get(schema["name"])
        if handler is None:  # pragma: no cover - guards a typo in the tables
            logger.warning("diurnus: no handler for %s", schema["name"])
            continue
        ctx.register_tool(
            name=schema["name"], toolset=TOOLSET, schema=schema, handler=handler
        )

    # Say what is readable now, and do NOT pull to find out: this runs while Hermes wires up
    # its plugins, and a network round trip there would delay every session start for a fact
    # the first tool call establishes anyway. "3 tools registered" looks identical whether the
    # checkout is there or not, and the first symptom of it not being there is the agent
    # claiming not to know what day it is.
    if not (config.REPO / ".git").exists():
        logger.warning("diurnus: %d tools registered, but %s is not a git checkout",
                       len(schemas.ALL), config.REPO)
        return
    if settings.read_only(cfg):
        logger.info("diurnus: read-only in %s -- %s registered, diurnus_note withheld",
                    settings.hermes_home(), list(READERS))
    today = journal.today()
    if today is None:
        logger.warning("diurnus: %d tools registered; %s has no day files",
                       len(schemas.ALL), config.REPO)
        return
    day, _ = journal.read_day(today)
    backlog, _ = journal.read_backlog()
    logger.info("diurnus: %d tools registered; today = %s, %d dziś / %d backlog",
                len(allowed), today, len(day), len(backlog))
