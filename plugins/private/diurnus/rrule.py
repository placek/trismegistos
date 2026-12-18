"""The repeat rule, checked exactly as the app checks it.

`journal.parse_head` keeps `#repeat="…"` as the string the file carries -- pinning a rule to
its next occurrence is the app's arithmetic. That is fine for reading and dangerous for
writing: a rule this stack invents and the app cannot parse would survive the writer's own
roll-back (it parses here) and then void the WHOLE file for the app, which is also what feeds
the calendar import. So the writer checks the rule against the same grammar the app accepts.

Mirrors `src/lib/rrule.ts` in the diurnus app (`parseRRule` and `check`) and carries its
messages, in Polish, because they are what the operator will hear. What is NOT mirrored here
is the arithmetic: no occurrence is computed, no rule is canonicalised. This module answers
one question -- would the app accept this rule -- and the writer stores the rule as given.
"""
from __future__ import annotations

import re
from datetime import date
from typing import List, Optional, Tuple

FREQS = ("DAILY", "WEEKLY", "MONTHLY", "YEARLY")
WEEKDAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")

_INT = re.compile(r"^[+-]?\d+$")
_UNTIL = re.compile(r"^(\d{4})(\d{2})(\d{2})(T\d{6}Z?)?$")
_BYDAY = re.compile(r"^([+-]?\d{1,2})?(MO|TU|WE|TH|FR|SA|SU)$")


def _ints(value: str, low: int, high: int) -> Optional[List[int]]:
    """The app's `ints()`: a comma list of integers whose ABSOLUTE value is in range, zero
    refused -- `-5` is "the fifth from the end" and is deliberately allowed."""
    out: List[int] = []
    for part in value.split(","):
        if not _INT.match(part):
            return None
        number = int(part)
        if number == 0 or not low <= abs(number) <= high:
            return None
        out.append(number)
    return out


def check(value: str) -> Tuple[Optional[str], Optional[str]]:
    """``(rule, None)`` when the app would accept it, ``(None, reason)`` when it would not.

    The returned rule is the body without an `RRULE:` prefix and upper-cased, which is how
    the app's own reader normalises it and how the journal's existing lines are written.
    """
    body = re.sub(r"^RRULE:", "", str(value or "").strip(), flags=re.IGNORECASE)
    if not body:
        return None, "pusta reguła"

    parts: dict = {}
    for pair in body.split(";"):
        eq = pair.find("=")
        if eq <= 0:
            return None, f"„{pair}” nie jest parą KLUCZ=wartość"
        key, raw = pair[:eq].upper(), pair[eq + 1:].upper()
        if key in parts:
            return None, f"{key} powtórzone"
        if not raw:
            return None, f"{key} bez wartości"
        parts[key] = raw

    freq = parts.get("FREQ")
    if not freq:
        return None, "brak FREQ"
    if freq not in FREQS:
        return None, (f"FREQ={freq} nie jest obsługiwane — tylko DAILY, WEEKLY, MONTHLY, "
                      "YEARLY")

    rule: dict = {"freq": freq}
    for key, raw in parts.items():
        if key == "FREQ":
            continue
        if key == "INTERVAL":
            numbers = _ints(raw, 1, 999)
            if not numbers or len(numbers) != 1 or numbers[0] < 1:
                return None, "INTERVAL musi być liczbą 1–999"
        elif key == "COUNT":
            numbers = _ints(raw, 1, 9999)
            if not numbers or len(numbers) != 1 or numbers[0] < 1:
                return None, "COUNT musi być liczbą 1–9999"
            rule["count"] = numbers[0]
        elif key == "UNTIL":
            stamp = _UNTIL.match(raw)
            if not stamp:
                return None, "UNTIL musi być datą RRRRMMDD"
            try:
                date(int(stamp.group(1)), int(stamp.group(2)), int(stamp.group(3)))
            except ValueError:
                return None, "UNTIL musi być datą RRRRMMDD"
            rule["until"] = raw
        elif key == "BYMONTH":
            if not _ints(raw, 1, 12):
                return None, "BYMONTH to miesiące 1–12"
            rule["by_month"] = True
        elif key == "BYMONTHDAY":
            if not _ints(raw, 1, 31):
                return None, "BYMONTHDAY to dni 1–31 albo -31…-1"
            rule["by_month_day"] = True
        elif key == "BYSETPOS":
            if not _ints(raw, 1, 366):
                return None, "BYSETPOS to pozycje 1–366 albo -366…-1"
            rule["by_set_pos"] = True
        elif key == "BYDAY":
            numbered: List[int] = []
            for part in raw.split(","):
                day = _BYDAY.match(part)
                if not day:
                    return None, f"„{part}” nie jest dniem BYDAY"
                if day.group(1) is not None:
                    number = int(day.group(1))
                    if number == 0 or abs(number) > 53:
                        return None, f"numer dnia „{part}” poza zakresem"
                    numbered.append(number)
            rule["by_day"] = True
            rule["numbered"] = numbered
        elif key == "WKST":
            if raw not in WEEKDAYS:
                return None, "WKST to dzień MO…SU"
        else:
            return None, f"{key} nie jest obsługiwane"

    reason = _sense(rule)
    return (None, reason) if reason else (body.upper(), None)


def _sense(rule: dict) -> Optional[str]:
    """The app's `check()`: the rules that are about the rule as a whole."""
    if "count" in rule and "until" in rule:
        return "COUNT i UNTIL naraz — wybierz jedno"
    numbered = rule.get("numbered") or []
    if numbered:
        if rule["freq"] not in ("MONTHLY", "YEARLY"):
            return "numer przy dniu (np. 2TU) tylko przy MONTHLY i YEARLY"
        if rule["freq"] == "MONTHLY" and any(abs(n) > 5 for n in numbered):
            return "w miesiącu jest najwyżej 5 takich dni"
    if rule.get("by_month_day") and rule["freq"] == "WEEKLY":
        return "BYMONTHDAY nie łączy się z WEEKLY"
    if rule.get("by_set_pos") and not (rule.get("by_day") or rule.get("by_month_day")
                                      or rule.get("by_month")):
        return "BYSETPOS wymaga BYDAY, BYMONTHDAY albo BYMONTH"
    return None
