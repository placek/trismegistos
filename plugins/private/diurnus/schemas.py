"""Tool schemas — what the model is told it can do with the journal.

Two read, three write (`diurnus_note` appends; `diurnus_edit` and `diurnus_drop` act on an
entry already there), and the write is wider than it used to be: entries now go into the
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
    " You can read here, add entries to the BACKLOG with diurnus_note, and change or remove "
    "one that is already there with diurnus_edit / diurnus_drop. A backlog entry may carry a "
    "date, a quarter-hour, a repeat rule, a description and steps. There is still no tool "
    "that completes a task or puts anything into TODAY. "
    "A dated entry waits in the backlog and the app brings it to the day itself. If somebody "
    "asks you to tick something off or to put something into today, say plainly that you "
    "cannot — never say you have done it."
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
        "What it does, exactly: appends one entry per item to the backlog, commits it and "
        "pushes it to the journal's repository, so it appears in the app on the phone. An "
        "entry may carry a date and an hour, a repeat rule, a description and steps — but "
        "it goes into the BACKLOG, never into today: the app is what brings a dated entry to "
        "the day, and only the app can refuse a collision in the day's grid.\n"
        "\n"
        "A DATE GOES IN ONLY WHEN IT WAS SAID. „W czwartek”, „do piątego”, „co miesiąc” are "
        "dates and belong in the entry. Nothing was said about a date means the entry has "
        "none — do not propose one, do not round one to today or tomorrow, and do not read "
        "„pilne” as a deadline. An invented date is a wrong answer that looks like a helpful "
        "one, and it will arrive on the operator's phone as if he had set it.\n"
        "\n"
        "Say what the answer says. The payload carries `spoken_confirmation` — use it. "
        "A write can land in the journal and not reach the phone, or not be committed at all, "
        "and those are three different things to tell somebody. And repeat the entries back "
        "out loud: they were heard through a microphone, and that is Paweł's only chance to "
        "catch a mishearing before it is in the repository.\n"
        "\n"
        "It cannot tick anything off, change or delete an existing entry, or add anything to "
        f"today. A note carries no date and no repeat rule, and no steps. At most "
        f"{config.NOTE_MAX_ITEMS} entries per call and {config.NOTE_MAX_CHARS} characters "
        "each — a task, not a monologue."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "oneOf": [
                        {"type": "string"},
                        {
                            "type": "object",
                            "properties": {
                                "text": {
                                    "type": "string",
                                    "description": "The entry itself, in the words Paweł "
                                                   "used.",
                                },
                                "due": {
                                    "type": "string",
                                    "description": (
                                        "The date that was SAID, as YYYY-MM-DD, or with an "
                                        "hour as YYYY-MM-DDTHH:MM. The hour must be a full "
                                        "quarter (:00, :15, :30, :45) — the app's grid knows "
                                        "no others. Leave it out when no date was said."
                                    ),
                                },
                                "repeat": {
                                    "type": "string",
                                    "description": (
                                        "An iCal RRULE for something that was said to recur: "
                                        "„co miesiąc piątego” is "
                                        "FREQ=MONTHLY;BYMONTHDAY=5. FREQ is required and may "
                                        "be DAILY, WEEKLY, MONTHLY or YEARLY. A rule the app "
                                        "cannot read is refused with the reason."
                                    ),
                                },
                                "desc": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "Detail lines under the entry — what was "
                                                   "said about it, not your summary of it.",
                                },
                                "steps": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                    "description": "The checklist inside the entry, when the "
                                                   "material actually listed steps.",
                                },
                                "kind": {
                                    "type": "string",
                                    "enum": ["task", "note"],
                                    "description": "This entry's kind, overriding the "
                                                   "call's.",
                                },
                                "category": {
                                    "type": "string",
                                    "description": "This entry's category, overriding the "
                                                   "call's.",
                                },
                            },
                            "required": ["text"],
                        },
                    ]
                },
                "description": ("The entries, in the words Paweł used. A plain string is an "
                                "entry with nothing but its text; an object carries what was "
                                "actually said about it — a date, a repeat rule, detail "
                                "lines, steps."),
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

_WHICH = {
    "id": {
        "type": "string",
        "description": (
            "The item's identifier, exactly as diurnus_today or diurnus_backlog returned it. "
            "For a recurring item that is the app's own `#id=`; for everything else it is "
            "`BACKLOG.xit:<n>`, which is a POSITION and moves when anything above it is added "
            "or removed — which is why `expect` is required."
        ),
    },
    "expect": {
        "type": "string",
        "description": (
            "The item's text as you last read it. If it no longer matches, the list moved "
            "under you and nothing is changed: read the backlog again rather than guessing."
        ),
    },
}

EDIT = {
    "name": "diurnus_edit",
    "description": (
        "Change one entry that is already in the BACKLOG: its text, category, date, repeat "
        "rule, description or steps. Use it when Paweł says to move something, rename it, "
        "give it a date or take one off — „przenieś”, „zmień”, „popraw”, „na kiedy”.\n"
        "\n"
        "Only what you pass changes; a field you leave out stays as it was. An EMPTY value "
        "clears a field, which is the only way to take a term or a rule off an item.\n"
        "\n"
        "The entry goes back on its own lines, so an item inside a project group stays in "
        "that group. The change is committed and pushed as its own commit, which is also the "
        "only way back: there is no undo here other than git. Say what the answer says, not "
        "what you intended."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            **_WHICH,
            "text": {"type": "string", "description": "The entry's new wording."},
            "category": {"type": "string",
                         "description": "A category by tag or name; empty clears it."},
            "due": {"type": "string",
                    "description": ("A date as YYYY-MM-DD, or with a full quarter-hour as "
                                    "YYYY-MM-DDTHH:MM. Empty takes the date off.")},
            "repeat": {"type": "string",
                       "description": "An iCal RRULE; empty takes the rule off."},
            "desc": {"type": "array", "items": {"type": "string"},
                     "description": "Detail lines, replacing the ones there now."},
            "steps": {"type": "array", "items": {"type": "string"},
                      "description": "The checklist, replacing the one there now."},
        },
        "required": ["id", "expect"],
    },
}

DROP = {
    "name": "diurnus_drop",
    "description": (
        "Remove one entry from the BACKLOG — „skasuj”, „usuń to”, „wyrzuć ze skrzynki”. It "
        "takes the entry and everything indented under it.\n"
        "\n"
        "This is the one tool here that destroys something Paweł wrote. It is committed and "
        "pushed with the removed text in the message, and that commit is the only undo. Ask "
        "before using it on anything you were not explicitly told to remove, and never use it "
        "to „tidy up” on your own initiative."
    ),
    "parameters": {"type": "object", "properties": dict(_WHICH), "required": ["id", "expect"]},
}

ALL = (TODAY, BACKLOG, NOTE, EDIT, DROP)
