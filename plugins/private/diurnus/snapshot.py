"""Read the journal snapshot, and be honest about how old it is.

`load` never raises and never returns items it does not stand behind — the same
contract `agenda` had, because the failure mode is the same and it is the silent
kind. A journal from Friday read on Monday sounds exactly like a correct answer.

One thing is specific to this source. **`today` comes from the snapshot, never
from the clock.** The diurnus app's "today" is the newest day file, and if no
device has opened the app yet then yesterday's file is still today and still
holds the open tasks. A plugin that trusted `date.today()` would ask for a day
the journal does not have and report an empty one.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime

from . import config

PLACES = ("today", "backlog", "past")
MARKERS = ("open", "done", "failed", "note")


@dataclass(frozen=True)
class Step:
    text: str
    done: bool


@dataclass(frozen=True)
class Item:
    id: str
    text: str
    place: str
    marker: str
    day: str | None = None
    time: str | None = None
    cat: str | None = None
    cat_name: str | None = None
    desc: str | None = None
    steps: tuple[Step, ...] = ()
    frm: str | None = None
    due: str | None = None
    repeat: str | None = None

    @property
    def spoken(self) -> str:
        """What to call this out loud.

        111 of 309 real items have no text: `[ ] -> 13:00 #sila` means the gym
        at one, and the category is the only thing naming it. Falling back to
        the category's display name is the difference between "Siła o
        trzynastej" and reading out a bare time.
        """
        return self.text.strip() or (self.cat_name or self.cat or "bez tytułu")

    @classmethod
    def from_row(cls, row: dict) -> "Item":
        marker = row["marker"]
        place = row["place"]
        if marker not in MARKERS or place not in PLACES:
            raise ValueError(f"nieznany marker/place: {marker!r}/{place!r}")
        return cls(
            id=str(row["id"]),
            text=str(row.get("text") or ""),
            place=place,
            marker=marker,
            day=row.get("day"),
            time=row.get("time"),
            cat=row.get("cat"),
            cat_name=row.get("cat_name"),
            desc=row.get("desc"),
            steps=tuple(Step(str(s.get("text") or ""), bool(s.get("done")))
                        for s in (row.get("steps") or [])),
            frm=row.get("from"),
            due=row.get("due"),
            repeat=row.get("repeat"),
        )


@dataclass(frozen=True)
class Snapshot:
    items: list[Item]
    today: str | None
    generated_at: datetime | None
    age_minutes: float | None
    missing: bool
    stale: bool
    problem: str | None

    def place(self, name: str) -> list[Item]:
        return [i for i in self.items if i.place == name]


_NO_FILE = (
    "Nie mam jeszcze żadnych danych z dziennika — plik ze zrzutem nie istnieje. "
    "Na hoście powinien go zapisywać timer buddy-diurnus; sprawdź "
    "`systemctl --user status buddy-diurnus.timer`."
)
_UNREADABLE = (
    "Plik ze zrzutem dziennika jest uszkodzony i nie da się go odczytać. "
    "Na hoście zapisuje go timer buddy-diurnus."
)


def _stale(age: float) -> str:
    return (
        f"Moje dane z dziennika są nieaktualne — mają {age:.0f} minut, a powinny "
        f"mieć najwyżej {config.STALE_AFTER_MINUTES}. Nie powiem, co jest "
        f"w dzienniku, dopóki się nie odświeżą. Na hoście odpowiada za to timer "
        f"buddy-diurnus."
    )


def _empty(problem: str, *, missing: bool = False, stale: bool = False,
           today: str | None = None, generated_at: datetime | None = None,
           age: float | None = None) -> Snapshot:
    return Snapshot([], today, generated_at, age, missing, stale, problem)


def load(path=None) -> Snapshot:
    """The journal, or a Snapshot that explains why there isn't one."""
    target = config.SNAPSHOT if path is None else path
    try:
        with open(target, encoding="utf-8") as handle:
            raw = json.loads(handle.read())
    except FileNotFoundError:
        return _empty(_NO_FILE, missing=True)
    except (OSError, ValueError, UnicodeDecodeError):
        return _empty(_UNREADABLE)

    try:
        generated_at = datetime.fromisoformat(raw["generated_at"])
        today = str(raw["today"])
        rows = raw["items"]
        if not isinstance(rows, list):
            raise TypeError("items nie jest listą")
    except (KeyError, TypeError, ValueError):
        return _empty(_UNREADABLE)

    now = datetime.now().astimezone()
    if generated_at.tzinfo is None:
        generated_at = generated_at.replace(tzinfo=now.tzinfo)
    age = (now - generated_at).total_seconds() / 60.0

    if age > config.STALE_AFTER_MINUTES:
        return _empty(_stale(age), stale=True, today=today,
                      generated_at=generated_at, age=age)

    # A half-written item is dropped rather than fatal. The snapshot is written
    # by a machine, so a bad row means a bug upstream — but losing one line is
    # a better answer than losing the whole journal over it.
    items: list[Item] = []
    for row in rows:
        try:
            items.append(Item.from_row(row))
        except (KeyError, TypeError, ValueError):
            continue

    return Snapshot(items, today, generated_at, age, False, False, None)
