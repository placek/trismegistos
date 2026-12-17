"""Tool schemas — what the model is told it can do with the journal.

Two read, one write, and the write is wider than it used to be: entries now go into the
BACKLOG, as tasks or notes, because that is what Paweł asked for. Everything it still cannot
do has to be said out loud in the description, clearly enough to beat the reflex -- a small
model holding one write tool and hearing "odhacz Cardio" will otherwise answer "odhaczyłem".

Three facts about this journal shape every description here:

- **There are no future days.** A day's file is created at the app's midnight rollover, so
  "jutro" has no file and cannot be answered. Recurring things are still answerable: their
  rule and next date sit in the backlog.
- **Many items have no title.** `[ ] -> 13:00 #sila` is the gym at one o'clock; the category
  is the only thing naming it. Every item therefore carries `spoken`, already resolved, and
  that is the field to read out.
- **Every answer carries `pull`.** The journal is fetched before each call; when that fails
  the data are the last local state, and the model is told to say so rather than present them
  as current.
"""
from __future__ import annotations

from . import config

_DAY = {
    "type": "string",
    "description": (
        "Which day: „dziś” (leave it out), „wczoraj”, or an exact past date as "
        "YYYY-MM-DD. There are no future days in this journal — asking for "
        "tomorrow returns an explanation, not an empty day."
    ),
}

_STALE = (
    " Every answer carries `pull`: when it is not „ok” the journal could not be fetched and "
    "what you are reading is the last local state — say that plainly before the list, in one "
    "short clause, and never present it as certain."
)

_WRITE_LIMITS = (
    " You can read here and add entries to the BACKLOG with diurnus_note. There is no tool "
    "that completes a task, changes one, deletes one, or puts anything in today with an hour. "
    "If somebody asks you to tick something off or to plan something for a particular time, "
    "say plainly that you can only add it to the backlog — never say you have done it."
)

TODAY = {
    "name": "diurnus_today",
    "description": (
        "What is in the journal for today — tasks, the day's calendar entries "
        "and notes together, because in this journal they are the same list. "
        "Use it for „co mam dziś”, „co jeszcze zostało”, „co dziś zrobiłem”. "
        "Read the `spoken` field of each item, not `text`: many items have no "
        "title and are named only by their category. `marker` is already a "
        "Polish word — zrobione, do zrobienia, nieudane, notatka — so say it "
        "rather than inventing one, and note that nieudane means abandoned, not "
        "finished. `counts` has the tally if you are asked how much is left. "
        "Some items carry `steps`: the checklist inside a task."
        + _WRITE_LIMITS + _STALE
    ),
    "parameters": {"type": "object", "properties": {"day": _DAY}},
}

BACKLOG = {
    "name": "diurnus_backlog",
    "description": (
        "What is waiting, beyond today: the backlog, soonest deadline first, "
        "then the undated pile. Use it for „co mam w planach”, „co mnie czeka”, "
        "and — importantly — for anything recurring, because this is the only "
        "place that knows when the next one falls: each item may carry `due` "
        "(the next date) and `repeat` (the rule). „Kiedy następny wywóz "
        "śmieci” is answered from here, not from today."
        + _STALE
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": "Narrow to one category by name, e.g. „rodzina”. "
                               "Leave it out for everything.",
            },
            "limit": {
                "type": "integer",
                "description": "How many to return. Default 12; `count` always "
                               "reports the real total.",
            },
        },
    },
}

NOTE = {
    "name": "diurnus_note",
    "description": (
        "Add entries to the journal's BACKLOG — usually a short list of tasks. Use it when "
        "Paweł says to write something down, to add something to do, or to remember "
        "something: „zapisz”, „zanotuj”, „dopisz”, „dodaj do zadań”.\n"
        "\n"
        "What it does, exactly: appends one line per entry to the backlog, commits it and "
        "pushes it to the journal's repository, so it appears in the app on the phone. "
        "Nothing is scheduled: an entry has no date and no hour. The app is where a time is "
        "chosen, because only it can refuse a collision in the day's grid.\n"
        "\n"
        "Say what the answer says. The payload carries `spoken_confirmation` — use it. "
        "A write can land in the journal and not reach the phone, or not be committed at all, "
        "and those are three different things to tell somebody. And repeat the entries back "
        "out loud: they were heard through a microphone, and that is Paweł's only chance to "
        "catch a mishearing before it is in the repository.\n"
        "\n"
        "It cannot tick anything off, change or delete an existing entry, or add anything to "
        f"today. At most {config.NOTE_MAX_ITEMS} entries per call and "
        f"{config.NOTE_MAX_CHARS} characters each — a task, not a monologue."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {"type": "string"},
                "description": ("The entries, one per line, in the words Paweł used. Do not "
                                "add dates — the backlog is the undated list."),
            },
            "kind": {
                "type": "string",
                "enum": ["task", "note"],
                "description": ("`task` (default) is something to do; `note` is something to "
                                "remember that is not a task. If in doubt, task."),
            },
            "category": {
                "type": "string",
                "description": ("Optional category, by tag or by name as the journal spells "
                                "it (`zakupy`, „Zakupy”). Leave it out when unsure — a wrong "
                                "category is worse than none."),
            },
        },
        "required": ["items"],
    },
}

ALL = (TODAY, BACKLOG, NOTE)
