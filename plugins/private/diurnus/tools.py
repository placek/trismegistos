"""The handlers: the journal in Polish, and one note on its way out.

Three rules, two of them inherited from `agenda` because the failure modes are
the same, and one new.

**Check the snapshot's age before answering.** A stale journal is the silent
failure: buddy reads Friday's open tasks on Monday in the same confident voice.

**Never raise.** hermes calls these directly; an exception is a turn where the
robot stands there saying nothing.

**Writing does not depend on reading.** `diurnus_note` deliberately does *not*
check the snapshot. A dead export timer must not stop Paweł leaving a note —
the two paths share nothing but a directory, and the note is written by the
host from plain text, so it cannot care what the last snapshot said.
"""
from __future__ import annotations

import json
import unicodedata
from datetime import date, datetime, timedelta

from . import config, snapshot

#: How many matches `diurnus_find` reads out before it just gives a count.
DEFAULT_FIND_LIMIT = 6

#: `ł` is why this table exists: NFKD decomposes every other Polish diacritic
#: into a base letter plus a combining mark, but `ł` has no decomposition at
#: all — and `szkło` is in this journal every week. Whisper also returns bare
#: `smieci` about as often as `śmieci`.
_FOLD = str.maketrans({"ł": "l", "Ł": "L"})


def fold(text: str) -> str:
    """Lower-case and strip Polish diacritics, so `szklo` finds `szkło`."""
    stripped = "".join(
        ch for ch in unicodedata.normalize("NFKD", text.translate(_FOLD))
        if not unicodedata.combining(ch)
    )
    return stripped.casefold().strip()


def _ok(payload) -> str:
    return json.dumps(payload, ensure_ascii=False, default=str)


def _err(message: str, **extra) -> str:
    return json.dumps({"error": message, **extra}, ensure_ascii=False, default=str)


def _clamp(value, low: int, high: int, default: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def _guard():
    """The snapshot, or the payload that explains why there isn't one."""
    snap = snapshot.load()
    if snap.problem is not None:
        extra = {}
        if snap.age_minutes is not None:
            extra["stale_minutes"] = round(snap.age_minutes)
        return None, _err(snap.problem, **extra)
    return snap, None


_NO_FUTURE = (
    "Dziennik nie ma przyszłych dni — nie wiem, co będzie jutro ani w żadnym "
    "późniejszym dniu. Plik dnia powstaje dopiero po północy, więc mogę "
    "powiedzieć tylko o dziś, o dniach minionych i o tym, co stoi w backlogu. "
    "Jeśli pytanie dotyczyło czegoś powtarzalnego, zajrzyj do diurnus_backlog: "
    "tam są terminy i reguły powtarzania."
)


def _spoken(day: date) -> dict:
    return {
        "iso": day.isoformat(),
        "weekday": config.WEEKDAYS[day.weekday()],
        "date_spoken": f"{day.day} {config.MONTHS[day.month - 1]}",
    }


def _resolve_day(value: str | None, today: date) -> tuple[date | None, str | None]:
    """A word or a date into a day, refusing the future the journal lacks."""
    text = (value or "").strip().lower()
    if not text:
        return today, None
    if text in config.RELATIVE_DAYS:
        return today + timedelta(days=config.RELATIVE_DAYS[text]), None
    if text in ("jutro", "tomorrow", "pojutrze"):
        return None, _NO_FUTURE
    try:
        asked = date.fromisoformat(text)
    except ValueError:
        return None, (
            "Nie rozumiem, o który dzień chodzi. Powiedz „dziś” albo „wczoraj”, "
            "albo podaj datę w formacie RRRR-MM-DD."
        )
    if asked > today:
        return None, _NO_FUTURE
    return asked, None


def _payload(item: snapshot.Item) -> dict:
    out = {
        "text": item.text,
        "spoken": item.spoken,
        "marker": config.MARKERS.get(item.marker, item.marker),
    }
    for key, value in (
        ("time", item.time), ("cat_name", item.cat_name), ("desc", item.desc),
        ("due", item.due), ("repeat", item.repeat), ("day", item.day),
    ):
        if value:
            out[key] = value
    if item.steps:
        out["steps"] = [{"text": s.text, "done": s.done} for s in item.steps]
    return out


def _counts(items) -> dict:
    out: dict[str, int] = {}
    for item in items:
        word = config.MARKERS.get(item.marker, item.marker)
        out[word] = out.get(word, 0) + 1
    return out


# ── the tools ────────────────────────────────────────────────────────────────

def diurnus_today(args: dict, **_) -> str:
    snap, problem = _guard()
    if problem:
        return problem
    today = date.fromisoformat(snap.today)
    asked, bad = _resolve_day(args.get("day"), today)
    if bad:
        return _err(bad)

    if asked == today:
        items = snap.place("today")
    else:
        # A past day lives in the `past` items, each tagged with its own day.
        items = [i for i in snap.place("past") if i.day == asked.isoformat()]

    items = sorted(items, key=lambda i: (i.time or "99:99", i.spoken))
    return _ok({
        "day": _spoken(asked),
        "today": snap.today,
        "count": len(items),
        "counts": _counts(items),
        "items": [_payload(i) for i in items],
    })


def diurnus_backlog(args: dict, **_) -> str:
    snap, problem = _guard()
    if problem:
        return problem
    items = snap.place("backlog")
    if (cat := (args.get("category") or "").strip()):
        needle = fold(cat)
        items = [i for i in items
                 if needle in fold(i.cat or "") or needle in fold(i.cat_name or "")]
    # Dated first, soonest first; undated after, because "co mam w planach"
    # wants the next deadline before the someday pile.
    items = sorted(items, key=lambda i: (i.due is None, i.due or "", i.spoken))
    limit = _clamp(args.get("limit", 12), 1, 50, 12)
    return _ok({
        "today": snap.today,
        "count": len(items),
        "items": [_payload(i) for i in items[:limit]],
    })


def diurnus_find(args: dict, **_) -> str:
    snap, problem = _guard()
    if problem:
        return problem
    query = (args.get("query") or "").strip()
    if not query:
        return _err("Nie wiem, czego mam szukać — podaj słowo z zadania, "
                    "notatki albo nazwę kategorii.")
    needle = fold(query)
    hits = [
        i for i in snap.items
        if needle in fold(i.text) or needle in fold(i.cat or "")
        or needle in fold(i.cat_name or "") or needle in fold(i.desc or "")
    ]
    # Today first, then the backlog, then the past — nearest in attention
    # rather than nearest in time.
    order = {"today": 0, "backlog": 1, "past": 2}
    hits.sort(key=lambda i: (order.get(i.place, 9), i.due or i.day or "", i.spoken))
    limit = _clamp(args.get("limit", DEFAULT_FIND_LIMIT), 1, 50, DEFAULT_FIND_LIMIT)
    if not hits:
        return _ok({"query": query, "found": False, "count": 0, "items": []})
    return _ok({
        "query": query,
        "found": True,
        "count": len(hits),
        "items": [dict(_payload(i), place=i.place) for i in hits[:limit]],
    })


def diurnus_note(args: dict, **_) -> str:
    """Queue a note. Deliberately does not read the snapshot — see the module docstring."""
    text = (args.get("text") or "").strip()
    if not text:
        return _err("Nie mam czego zapisać — powiedz, co ma być w notatce.")
    if len(text) > config.NOTE_MAX_CHARS:
        return _err(
            f"Ta notatka ma {len(text)} znaków, a zapiszę najwyżej "
            f"{config.NOTE_MAX_CHARS}. Powiedz ją krócej."
        )

    # One file per note, microseconds in the name: two notes in the same second
    # must not land on the same path, and the host drains oldest-first by name.
    stamp = datetime.now().astimezone().strftime("%Y-%m-%dT%H-%M-%S-%f")
    try:
        config.QUEUE.mkdir(parents=True, exist_ok=True)
        (config.QUEUE / f"{stamp}.txt").write_text(text, encoding="utf-8")
    except OSError as exc:
        return _err(
            "Nie udało mi się odłożyć notatki do zapisania — katalog kolejki "
            f"jest niedostępny ({exc.strerror}). Na hoście zapisuje ją timer "
            "buddy-diurnus-note."
        )

    return _ok({
        "queued": True,
        "text": text,
        "spoken_confirmation": (
            "Notatkę zapisuję — powtórz ją na głos, żeby Paweł usłyszał, co "
            "trafiło do dziennika. Zapis robi host, więc powiedz „zapiszę”, "
            "nie „zapisałem”."
        ),
    })


HANDLERS = {
    "diurnus_today": diurnus_today,
    "diurnus_backlog": diurnus_backlog,
    "diurnus_find": diurnus_find,
    "diurnus_note": diurnus_note,
}
