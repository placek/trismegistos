"""Tool schemas — what the model is told it can do with the journal.

Three read, one write, and the write is narrow on purpose: a note, and nothing
else. No completing a task, no editing, no adding a task with a time. Paweł
asked for notes only, and a note is also the one item type that cannot collide
with anything — it has no time slot to take and no steps to get wrong.

So the write tool's description has to say what it *cannot* do, clearly enough
to beat the reflex. A small model holding one write tool and hearing "odhacz
GGAuto" will otherwise answer "odhaczyłem".

Two facts about this journal shape every description here:

- **There are no future days.** A day's file is created at the midnight
  rollover, so "jutro" has no file and cannot be answered. Recurring things are
  still answerable — their rule and next date sit in the backlog.
- **Many items have no title.** `[ ] -> 13:00 #sila` is the gym at one o'clock;
  the category is the only thing naming it. Every item therefore carries
  `spoken`, already resolved, and that is the field to read out.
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

_READ_ONLY = (
    " You can only read here and queue a note with diurnus_note. There is no "
    "tool that completes a task, changes one, or adds one. If somebody asks you "
    "to tick something off or to add a task, say plainly that you can only "
    "write a note — never say you have done it."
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
        + _READ_ONLY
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

FIND = {
    "name": "diurnus_find",
    "description": (
        "Find one named thing anywhere in the journal — today, the backlog, or "
        "a past day. Use it for „czy mam gdzieś X”, „kiedy robiłem X”, „co było "
        "z X”. Searches the title, the category and the description, so a word "
        "from any of them works. Polish diacritics and capitals are ignored: "
        "„smieci” and „śmieci” both match — pass what you heard rather than "
        "correcting it. Each hit says which `place` it came from. Returns "
        "found: false when there is nothing; say so rather than inventing it."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A word from the item, its category or its "
                               "description. Pass the words the person used.",
            },
            "limit": {"type": "integer", "description": "How many to return. Default 6."},
        },
        "required": ["query"],
    },
}

NOTE = {
    "name": "diurnus_note",
    "description": (
        "Write a note into today's journal. Use it when Paweł says to write "
        "something down, remember something, or make a note — „zapisz”, "
        "„zanotuj”, „zapamiętaj”.\n"
        "\n"
        "Two things to say correctly afterwards. The note is handed to the host "
        "to write, which takes a moment, so say „zapiszę” or „zapisuję” — never "
        "„zapisałem”, because at that instant you have not. And repeat the note "
        "back out loud: it was heard through a microphone and Paweł cannot see "
        "what you queued, so repeating it is his only chance to catch a "
        "mishearing before it reaches the journal.\n"
        "\n"
        "A note only. This cannot add a task, give anything a time, tick "
        "anything off, or change what is already written. Asked for any of "
        f"those, say so plainly. At most {config.NOTE_MAX_CHARS} characters — "
        "one sentence, not a monologue."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "text": {
                "type": "string",
                "description": "The note, as one short line, in the words Paweł "
                               "used. Do not add a date — the journal knows the day.",
            },
        },
        "required": ["text"],
    },
}

ALL = (TODAY, BACKLOG, FIND, NOTE)
