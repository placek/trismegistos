"""The handlers: the journal in Polish, and entries on their way into the backlog.

Four rules, three of them inherited from `agenda` and the old snapshot-reading version of this
plugin, because the failure modes have not changed, and one new.

**Pull before every action, including a read.** The journal is pushed from a phone; a checkout
that has not fetched since this morning answers Monday's question with Friday's list, in the
same confident voice. What is new is that the pull is visible: every payload carries `pull`,
so a key that stopped being reachable shows up in the answer rather than in a journald nobody
reads -- which is exactly how the deleted timer failed for weeks.

**A failed pull does not stop the answer.** A slightly old local state is a much better answer
than a refusal, and refusing is what this plugin did all month while its snapshot was frozen.

**Never raise.** Hermes calls these directly; an exception is a turn where the agent stands
there saying nothing.

**Writing goes in, reads come out, and the two do not share a guard.** A write still happens
when the pull failed -- the commit rebases cleanly afterwards -- because a note nobody can
leave is worse than a note that reaches the phone a few minutes late.
"""
from __future__ import annotations

import json
import unicodedata
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

from . import config, git, journal

#: `ł` is why this table exists: NFKD decomposes every other Polish diacritic into a base
#: letter plus a combining mark, but `ł` has no decomposition at all -- and `szkło` is in this
#: journal every week. Whisper also returns bare `smieci` about as often as `śmieci`.
_FOLD = str.maketrans({"ł": "l", "Ł": "L"})


def fold(text: str) -> str:
    """Lower-case and strip Polish diacritics, so `zakupy` finds `Zakupy`."""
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


_NO_REPO = (
    "Nie widzę dziennika — katalog {path} nie istnieje albo nie jest repozytorium. "
    "To jedyne miejsce, z którego czytam; bez niego nie powiem nic o zadaniach."
)
_NOT_XIT = (
    "Dziennik jest w innym formacie niż [x]it (ustawienie `format` w .diurnus.toml), "
    "a ja czytam tylko pliki .xit. Nie zgadnę, co jest w środku."
)
_NO_FUTURE = (
    "Dziennik nie ma przyszłych dni — nie wiem, co będzie jutro ani w żadnym późniejszym "
    "dniu. Plik dnia powstaje dopiero po północy, więc mogę powiedzieć tylko o dziś, o dniach "
    "minionych i o tym, co stoi w backlogu. Jeśli pytanie dotyczyło czegoś powtarzalnego, "
    "zajrzyj do diurnus_backlog: tam są terminy i reguły powtarzania."
)


def _ready() -> Optional[str]:
    """The payload explaining why nothing can be read, or None when the journal is there."""
    if not (config.REPO / ".git").exists():
        return _err(_NO_REPO.format(path=config.REPO))
    if not journal.is_xit():
        return _err(_NOT_XIT)
    return None


def _refresh() -> Dict[str, Any]:
    """Pull, and say what happened in one field every payload carries."""
    ok, reason = git.pull()
    return {"pull": "ok" if ok else f"nie wyszedł: {reason}"}


def _spoken(day: date) -> dict:
    return {
        "iso": day.isoformat(),
        "weekday": config.WEEKDAYS[day.weekday()],
        "date_spoken": f"{day.day} {config.MONTHS[day.month - 1]}",
    }


def _resolve_day(value: Optional[str], today: date) -> Tuple[Optional[date], Optional[str]]:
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
        return None, ("Nie rozumiem, o który dzień chodzi. Powiedz „dziś” albo „wczoraj”, "
                      "albo podaj datę w formacie RRRR-MM-DD.")
    if asked > today:
        return None, _NO_FUTURE
    return asked, None


def _payload(item: journal.Item) -> dict:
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
    out: Dict[str, int] = {}
    for item in items:
        word = config.MARKERS.get(item.marker, item.marker)
        out[word] = out.get(word, 0) + 1
    return out


# ── the tools ────────────────────────────────────────────────────────────────

def diurnus_today(args: dict, **_) -> str:
    problem = _ready()
    if problem:
        return problem
    pull = _refresh()

    newest = journal.today()
    if newest is None:
        return _err("W dzienniku nie ma ani jednego pliku dnia — nie wiem, który dzisiaj dzień.",
                    **pull)
    today = date.fromisoformat(newest)
    asked, bad = _resolve_day(args.get("day"), today)
    if bad:
        return _err(bad, **pull)

    items, trouble = journal.read_day(asked.isoformat())
    items = sorted(items, key=lambda i: (i.time or "99:99", i.spoken))
    payload = {
        **pull,
        "day": _spoken(asked),
        "today": newest,
        "count": len(items),
        "counts": _counts(items),
        "items": [_payload(i) for i in items],
    }
    if trouble:
        # Named rather than swallowed: a line this parser cannot read is a line the agent is
        # not reporting, and silently answering "nothing else today" would be a lie.
        payload["unread"] = trouble
    return _ok(payload)


def diurnus_backlog(args: dict, **_) -> str:
    problem = _ready()
    if problem:
        return problem
    pull = _refresh()

    items, trouble = journal.read_backlog()
    if (cat := (args.get("category") or "").strip()):
        needle = fold(cat)
        items = [i for i in items
                 if needle in fold(i.cat or "") or needle in fold(i.cat_name or "")]
    # Dated first, soonest first; undated after, because "co mam w planach" wants the next
    # deadline before the someday pile.
    items = sorted(items, key=lambda i: (i.due is None, i.due or "", i.spoken))
    limit = _clamp(args.get("limit", 12), 1, 50, 12)
    payload = {
        **pull,
        "today": journal.today(),
        "count": len(items),
        "items": [_payload(i) for i in items[:limit]],
    }
    if trouble:
        payload["unread"] = trouble
    return _ok(payload)


def diurnus_note(args: dict, **_) -> str:
    """Add entries to the backlog: compose, append, commit, push.

    The order is deliberate. Composing first means a bad entry is refused before the file is
    touched; appending re-parses and rolls back before anything is committed; and committing
    before pushing means a push that fails leaves a recoverable state rather than an entry
    that exists only in a working tree, where it would block the next pull.
    """
    problem = _ready()
    if problem:
        return problem

    raw = args.get("items")
    if isinstance(raw, str):
        raw = [raw]
    items: List[str] = [str(i).strip() for i in (raw or []) if str(i).strip()]
    if not items:
        return _err("Nie mam czego zapisać — podaj listę zadań albo notatek.")
    if len(items) > config.NOTE_MAX_ITEMS:
        return _err(f"To {len(items)} pozycji, a zapiszę najwyżej {config.NOTE_MAX_ITEMS} "
                    "naraz. Podziel to na mniejsze wpisy.")
    kind = str(args.get("kind") or "task").strip().lower()
    tag = str(args.get("category") or "").strip() or None

    pull = _refresh()
    cats = journal.categories()
    if tag and tag not in cats:
        # Resolved by display name too, because the model hears "zakupy" and the journal's
        # table has both the tag and the name.
        needle = fold(tag)
        tag = next((t for t, name in cats.items()
                    if needle in (fold(t), fold(name))), None)
        if tag is None:
            return _err(f"Nie ma takiej kategorii w dzienniku: {args.get('category')!r}. "
                        "Zapiszę bez kategorii, jeśli o to chodziło.", **pull)

    try:
        lines = [journal.compose(text, kind=kind, tag=tag, cats=cats) for text in items]
        written = journal.append_to_backlog(lines, cats=cats)
    except journal.WriteRefused as exc:
        return _err(str(exc), **pull)

    head = items[0] if len(items) == 1 else f"{len(items)} pozycji"
    result = git.commit_push(f"backlog: {head}", [config.BACKLOG])
    return _ok({
        **pull,
        "written": written,
        "committed": result["committed"],
        "pushed": result["pushed"],
        "reason": result["reason"] or None,
        "spoken_confirmation": _confirmation(result),
    })


def _confirmation(result: Dict[str, object]) -> str:
    """What to say out loud about a write, which is not always "zapisane".

    Three outcomes and three different sentences, because the person acts differently on each:
    in the journal and on the phone, in the journal but not yet on the phone, or in a file that
    is not even committed -- which also means the next pull will refuse until somebody looks.
    """
    if result["pushed"]:
        return "Zapisane w dzienniku i wysłane — zobaczysz to też w telefonie."
    if result["committed"]:
        return ("Zapisane w dzienniku, ale nie udało się wysłać na serwer, więc w telefonie "
                "tego jeszcze nie ma.")
    return ("Dopisałem do pliku, ale nie udało się tego zacommitować — powiedz o tym Pawłowi, "
            "bo do czasu naprawy dziennik się nie zaktualizuje.")


HANDLERS = {
    "diurnus_today": diurnus_today,
    "diurnus_backlog": diurnus_backlog,
    "diurnus_note": diurnus_note,
}
