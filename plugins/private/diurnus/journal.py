"""The journal's own `[x]it` format, read and written here.

**This reverses a rule the plugin used to state, and the reversal is the point.** The old
`__init__.py` said: "Reading never parses [x]it here. A parser in this package would drift from
the app's at the first format change, and the journal's own design document forbids
hand-building these files." That was right, and it rested on something that no longer exists --
a host timer running the app's own parser into `journal.json`. The exporter was deleted
(`tools/buddy/` in the journal's repo keeps only `node_modules`), the snapshot froze two days
back, and the plugin spent a month answering "my data are stale" to every question. A parser
that might drift beats a snapshot that is certainly dead.

So the drift is managed rather than denied:

* **The app's file is authoritative.** This is a faithful subset of
  ``.diurnus-app/src/lib/xit/line.ts`` and ``files.ts`` -- the tail-peeling loop, the escapes,
  the four-space continuation, the group rules -- and where it is narrower, it is narrower by
  choice: no RRULE arithmetic (a recurring item's next date is already written on its line as
  ``-> <date>``), and no state machine (nothing here decides what may live in which file).
* **Reading is lenient, writing is strict.** A line this subset cannot read is skipped with a
  reason, because losing one line answers better than losing the journal. A write that would
  add a single parse error is rolled back, because the app rejects a whole file over one bad
  line and that same file feeds the calendar import.
* **Placement is advisory.** The app rewrites these files canonically on every save
  (``files.ts``: "Zapis jest kanoniczny"), grouping the backlog by project itself. So a new
  entry is appended to the head block with its category tag on it, and the app moves it into
  the right group the next time Paweł touches the journal. Writing the line correctly is what
  matters; writing it in the final place is not possible and not needed.
"""
from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from . import config, rrule

#: `[x]` done, `[~]` failed ("obsolete" in the xit spec), `[?]` note, `[@]` reads as open.
MARKER_BY_BOX = {" ": "open", "x": "done", "@": "open", "~": "failed", "?": "note"}
BOX_BY_MARKER = {"open": "[ ]", "done": "[x]", "failed": "[~]", "note": "[?]"}
#: Continuation of an item: exactly four spaces (``line.ts: INDENT``).
INDENT = "    "
#: The tags Diurnus peels off the end of a line as members rather than text.
MEMBER_NAMES = ("repeat", "id", "from")

HEAD = re.compile(r"^\[( |x|@|~|\?)\](?: (.*))?$")
STEP = re.compile(r"^\[( |x)\](?: (.*))?$")
# `\w` where the app writes `\p{L}0-9_`: Python's `re` has no `\p{L}`, and `\w` under str
# patterns is already Unicode-aware, so `szkło` and `śmieci` are tags here exactly as there.
TAG_WORD = re.compile(r"^#([\w-]+)(?:=(\"[^\"]*\"|'[^']*'|[\w-]*))?$")
DATE_ARG = re.compile(r"^\d{4}(?:[-/]|$)")
TAIL_DATE = re.compile(r"(^| )-> (\S+)$")
DATE_TIME = re.compile(r"^(\d{4})[-/](\d{2})[-/](\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?$")
ARROW_TAIL = re.compile(r"(^| )(\\*)-> (\S+)$")
LOOKS_LIKE_STEP = re.compile(r"^\\*\[[ x]\](?: |$)")
ONLY_SLASHES = re.compile(r"^\\*$")
DAY_FILE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.xit$")
#: An hour with no day. Refused by name, because "wrote it for today" is the one way a
#: term can be wrong without looking wrong.
HOUR_ONLY = re.compile(r"^\d{1,2}:\d{2}(:\d{2})?$")

PLACES = ("today", "backlog", "past")


@dataclass(frozen=True)
class Step:
    text: str
    done: bool


@dataclass(frozen=True)
class Item:
    """One journal entry. Same shape the snapshot used to hand over, so everything downstream
    of this module -- the payloads, the schemas, the Polish -- is unchanged."""

    id: str
    text: str
    place: str
    marker: str
    day: Optional[str] = None
    time: Optional[str] = None
    cat: Optional[str] = None
    cat_name: Optional[str] = None
    desc: Optional[str] = None
    steps: Tuple[Step, ...] = ()
    frm: Optional[str] = None
    due: Optional[str] = None
    repeat: Optional[str] = None
    #: Where the item sits in its file: the head line (1-based) and how many lines it spans,
    #: continuation included. The edit path splices by these, because the backlog groups by
    #: POSITION -- an item inside a project group carries no tag of its own, so a changed item
    #: has to go back exactly where it was.
    line: int = 0
    lines: int = 1

    @property
    def spoken(self) -> str:
        """What to call this out loud.

        Many items have no text at all: `[ ] -> 13:00 #sila` is the gym at one, and the
        category is the only thing naming it. Falling back to the category's display name is
        the difference between "Siła o trzynastej" and reading out a bare time.
        """
        return self.text.strip() or (self.cat_name or self.cat or "bez tytułu")


# ── settings: which `#tag` is a category ────────────────────────────────────────

def categories(repo: Optional[Path] = None) -> Dict[str, str]:
    """``tag -> display name`` from the app's own settings file.

    Needed for reading, not for decoration: whether a trailing ``#coś`` is a category or part
    of the text is decided by this table (``line.ts: isMember``). An unreadable settings file
    means every trailing tag reads as text -- wrong, but wrong in the direction that invents
    nothing, so it is returned empty rather than raised.
    """
    path = (repo or config.REPO) / config.SETTINGS
    try:
        import tomllib
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, ValueError, ImportError):
        return {}
    out: Dict[str, str] = {}
    for row in data.get("categories") or []:
        if isinstance(row, dict) and row.get("tag"):
            out[str(row["tag"])] = str(row.get("name") or row["tag"])
    return out


def projects(repo: Optional[Path] = None, cats: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """``display name -> tag`` for the categories the backlog groups by.

    The backlog's groups are titled with a project's NAME and their items carry no tag of
    their own (``files.ts: lineOf``, `inProject`), so reading a group's items back into
    categories needs the name resolved the other way round.
    """
    path = (repo or config.REPO) / config.SETTINGS
    try:
        import tomllib
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, ValueError, ImportError):
        return {}
    out: Dict[str, str] = {}
    for row in data.get("categories") or []:
        if isinstance(row, dict) and row.get("project") and row.get("tag"):
            out[str(row.get("name") or row["tag"]).strip()] = str(row["tag"])
    return out


def is_xit(repo: Optional[Path] = None) -> bool:
    """Whether the journal is in the format this module reads. `format = "md"` means the same
    journal in a different notation, and reading `.xit` files that are not there would report
    an empty day rather than a misconfiguration."""
    path = (repo or config.REPO) / config.SETTINGS
    try:
        import tomllib
        with path.open("rb") as handle:
            return str(tomllib.load(handle).get("format") or "xit").lower() == "xit"
    except (OSError, ValueError, ImportError):
        return True


# ── reading one line ────────────────────────────────────────────────────────────

def _unquote(value: Optional[str]) -> str:
    if value is None:
        return ""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _is_member(word: str, is_cat: Callable[[str], bool]) -> bool:
    """Whether a word at the end of a line would read as a member rather than as text."""
    match = TAG_WORD.match(word.lstrip("\\"))
    if not match:
        return False
    name = match.group(1).lower()
    return name in MEMBER_NAMES if match.group(2) is not None else is_cat(name)


def _unescape_text(text: str, is_cat: Callable[[str], bool]) -> str:
    """Undo `escape_text` on what is left after the members have been peeled off."""
    cut = text.rfind(" ")
    last = text[cut + 1:]
    if last.startswith("\\") and _is_member(last, is_cat):
        text = text[:cut + 1] + last[1:]
    arrow = ARROW_TAIL.search(text)
    if arrow and arrow.group(2) and DATE_ARG.match(arrow.group(3)):
        text = (text[:arrow.start()] + arrow.group(1) + arrow.group(2)[1:]
                + "-> " + arrow.group(3))
    return text


def escape_text(text: str, is_cat: Callable[[str], bool]) -> str:
    """A text whose end would read as a member gets a `\\` in front of it.

    Without this, a task literally called "zadzwonić do #rodzina" would come back as a task
    called "zadzwonić do" in the family category, and the difference would only show up when
    somebody read it.
    """
    arrow = ARROW_TAIL.search(text)
    if arrow and DATE_ARG.match(arrow.group(3)):
        text = (text[:arrow.start()] + arrow.group(1) + "\\" + arrow.group(2)
                + "-> " + arrow.group(3))
    cut = text.rfind(" ")
    if _is_member(text[cut + 1:], is_cat):
        text = text[:cut + 1] + "\\" + text[cut + 1:]
    return text


def unescape_desc(line: str) -> str:
    return line[1:] if line.startswith("\\") and _needs_desc_escape(line) else line


def escape_desc(line: str) -> str:
    """A description line the reader would take for something else gets one backslash.

    Two cases, both the app's (`escapeDesc`): a line that reads as a step, and a line that is
    nothing but backslashes -- including the empty line, which xit cannot hold inside an item
    at all because an empty line ends the group.
    """
    return f"\\{line}" if _needs_desc_escape(line) else line


def _needs_desc_escape(line: str) -> bool:
    return bool(LOOKS_LIKE_STEP.match(line) or ONLY_SLASHES.match(line))


def parse_head(src: str, is_cat: Callable[[str], bool]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """One marker line into its parts, or ``(None, reason)``.

    Members stand at the end and are read from the end, one word at a time, until something
    that is not a member -- the rest is text. The order matters and is the app's: a tag with a
    value is a member only for `repeat`/`id`/`from`, a bare tag only when it is a category, and
    `-> …` only when what follows starts with a year.
    """
    match = HEAD.match(src)
    if not match:
        return None, "pozycja musi zaczynać się od znacznika [ ], [x], [@], [~] albo [?]"
    line: Dict[str, Any] = {"marker": MARKER_BY_BOX[match.group(1)], "text": ""}
    rest = match.group(2) or ""

    while True:
        cut = rest.rfind(" ")
        tag = TAG_WORD.match(rest[cut + 1:])
        if tag:
            name, raw = tag.group(1).lower(), tag.group(2)
            value = _unquote(raw)
            if raw is not None:
                if name == "repeat" and "repeat" not in line:
                    # Kept as the string the file carries. Pinning a rule to its next
                    # occurrence is the app's arithmetic, and the line already says the date.
                    line["repeat"] = value
                elif name == "id" and "id" not in line and value:
                    line["id"] = value
                elif name == "from" and "from" not in line and value:
                    line["from"] = value
                else:
                    break
            elif "tag" not in line and is_cat(name):
                line["tag"] = name
            else:
                break
            rest = rest[:max(cut, 0)]
            continue

        arrow = TAIL_DATE.search(rest)
        if arrow and "date" not in line and DATE_ARG.match(arrow.group(2)):
            stamp = DATE_TIME.match(arrow.group(2))
            if not stamp:
                return None, (f"„-> {arrow.group(2)}” — Diurnus potrzebuje dnia "
                              "(RRRR-MM-DD), nie okresu")
            year, month, day = stamp.group(1), stamp.group(2), stamp.group(3)
            try:
                date(int(year), int(month), int(day))
            except ValueError:
                return None, f"nieprawidłowa data „{arrow.group(2)}”"
            line["date"] = f"{year}-{month}-{day}"
            if stamp.group(4) is not None:
                hour, minute = int(stamp.group(4)), int(stamp.group(5))
                if hour > 23 or minute % 15 or minute > 45 or (
                        stamp.group(6) is not None and stamp.group(6) != "00"):
                    return None, f"godzina „{arrow.group(2)}” musi być pełnym kwadransem"
                line["time"] = f"{hour:02d}:{minute:02d}"
            rest = rest[:arrow.start()]
            continue
        break

    if "id" in line and "from" in line:
        return None, "#id i #from naraz"
    line["text"] = _unescape_text(rest, is_cat)
    return line, None


# ── reading a file ──────────────────────────────────────────────────────────────

def parse_items(text: str, *, place: str, source: str, day: Optional[str] = None,
                cats: Optional[Dict[str, str]] = None,
                group_tags: Optional[Dict[str, str]] = None) -> Tuple[List[Item], List[str]]:
    """Every item in one file, plus a reason per line that could not be read.

    Groups are the backlog's: a blank line ends one, and a group's first line may be a title
    naming a project, whose items then carry no tag of their own.
    """
    cats = cats or {}
    group_tags = group_tags or {}
    def is_cat(slug: str) -> bool:
        return slug in cats

    items: List[Item] = []
    errors: List[str] = []
    pending: Optional[Dict[str, Any]] = None
    desc: List[str] = []
    steps: List[Step] = []
    section: Optional[str] = None            # the group's project tag, when it has a title
    in_group = False
    broken = False

    head_at = 0        # the pending item's own line
    last_at = 0        # the last line that belonged to it

    def close() -> None:
        nonlocal pending, desc, steps, head_at, last_at
        if pending is not None:
            items.append(_item(pending, place=place, source=source, day=day, cats=cats,
                               section=section, desc=desc, steps=steps, index=len(items) + 1,
                               at=head_at, span=last_at - head_at + 1))
        pending, desc, steps = None, [], []

    for number, raw in enumerate(text.split("\n"), start=1):
        src = raw.rstrip("\r")
        if not src.strip():
            close()
            section, in_group, broken = None, False, False
            continue
        if src.startswith(INDENT):
            if broken:
                continue
            if pending is not None:
                last_at = number
            if pending is None:
                errors.append(f"{source}:{number}: wcięta linia bez pozycji nad nią")
                continue
            body = src[len(INDENT):].rstrip()
            step = STEP.match(body) if pending["marker"] != "note" else None
            if step:
                steps.append(Step(step.group(2) or "", step.group(1) == "x"))
            else:
                desc.append(unescape_desc(body))
            continue

        close()
        broken = True
        if src[:1] in (" ", "\t"):
            errors.append(f"{source}:{number}: ciąg dalszy pozycji wcina się czterema spacjami")
            continue
        if not src.startswith("[") and not in_group:
            # A group title, which is only ever the first line of a group.
            section = group_tags.get(src.lstrip("\\").strip())
            in_group, broken = True, False
            continue
        line, problem = parse_head(src, is_cat)
        if line is None:
            errors.append(f"{source}:{number}: {problem}")
            continue
        pending, broken, in_group = line, False, True
        head_at = last_at = number

    close()
    return items, errors


def _item(line: Dict[str, Any], *, place: str, source: str, day: Optional[str],
          cats: Dict[str, str], section: Optional[str], desc: List[str],
          steps: List[Step], index: int, at: int = 0, span: int = 1) -> Item:
    tag = line.get("tag") or section
    when = line.get("date")
    return Item(
        id=str(line.get("id") or f"{source}:{index}"),
        text=str(line.get("text") or ""),
        place=place,
        marker=str(line["marker"]),
        # A day file's items belong to the day in its NAME; the date on the line is the same
        # day and carries only the hour (`stateOf` refuses any other).
        day=day if place != "backlog" else None,
        time=line.get("time"),
        cat=tag,
        cat_name=cats.get(tag) if tag else None,
        desc="\n".join(desc) or None,
        steps=tuple(steps),
        frm=line.get("from"),
        # In the backlog the date IS the next occurrence: the app writes `date: w.next` for a
        # recurring item, so no rule has to be evaluated here to answer "when is the next one".
        due=when if place == "backlog" else None,
        repeat=line.get("repeat"),
        line=at,
        lines=span,
    )


# ── reading the journal ─────────────────────────────────────────────────────────

def day_files(repo: Optional[Path] = None) -> Dict[str, Path]:
    repo = repo or config.REPO
    out: Dict[str, Path] = {}
    try:
        for entry in repo.iterdir():
            match = DAY_FILE.match(entry.name)
            if match and entry.is_file():
                out[match.group(1)] = entry
    except OSError:
        return {}
    return out


def today(repo: Optional[Path] = None, *, now: Optional[date] = None) -> Optional[str]:
    """The journal's today: the newest day file that is not in the future.

    Not ``date.today()``. The app's today is the newest day file, created at its own midnight
    rollover -- so if no device has opened the journal yet, yesterday's file is still today and
    still holds the open tasks. Asking the clock would ask for a file that is not there and
    report an empty day.
    """
    horizon = (now or date.today()).isoformat()
    days = sorted(d for d in day_files(repo) if d <= horizon)
    return days[-1] if days else None


def read_day(day: str, repo: Optional[Path] = None,
             cats: Optional[Dict[str, str]] = None) -> Tuple[List[Item], List[str]]:
    repo = repo or config.REPO
    cats = categories(repo) if cats is None else cats
    path = repo / f"{day}.xit"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return [], [f"{path.name}: nie ma takiego pliku dnia"]
    place = "today" if day == today(repo) else "past"
    return parse_items(text, place=place, source=path.name, day=day, cats=cats)


def read_backlog(repo: Optional[Path] = None,
                 cats: Optional[Dict[str, str]] = None) -> Tuple[List[Item], List[str]]:
    repo = repo or config.REPO
    cats = categories(repo) if cats is None else cats
    path = repo / config.BACKLOG
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return [], [f"{config.BACKLOG}: nie ma pliku backlogu"]
    return parse_items(text, place="backlog", source=path.name, cats=cats,
                       group_tags=projects(repo))


# ── writing ─────────────────────────────────────────────────────────────────────

class WriteRefused(Exception):
    """A write that would leave the file unreadable, refused before it was committed."""


def term(due: str) -> str:
    """`-> data[Tgodzina]` from a due string, or the reason it is not one.

    The reader's own rules (`parse_head`, and `line.ts` before it): a day as YYYY-MM-DD, an
    optional hour that must be a full quarter, local wall time and no zone. An hour alone is
    refused rather than attached to today -- `renderItem` says "Godzina wymaga daty", and
    guessing the day is how an item lands in the wrong week.
    """
    wanted = due.strip()
    if HOUR_ONLY.match(wanted):
        raise WriteRefused(f"godzina wymaga daty: „{wanted}” nie mówi, którego dnia")
    stamp = DATE_TIME.match(wanted)
    if not stamp:
        raise WriteRefused(f"nie umiem odczytać terminu „{due}” — potrzebuję dnia "
                           "(RRRR-MM-DD), z godziną albo bez (RRRR-MM-DDTGG:MM)")
    year, month, day = stamp.group(1), stamp.group(2), stamp.group(3)
    try:
        date(int(year), int(month), int(day))
    except ValueError:
        raise WriteRefused(f"nieprawidłowa data „{due}”") from None
    rendered = f"{year}-{month}-{day}"
    if stamp.group(4) is not None:
        hour, minute = int(stamp.group(4)), int(stamp.group(5))
        if hour > 23 or minute % 15 or minute > 45 or (
                stamp.group(6) is not None and stamp.group(6) != "00"):
            raise WriteRefused(f"godzina „{due}” musi być pełnym kwadransem "
                               "(:00, :15, :30, :45)")
        rendered = f"{rendered}T{hour:02d}:{minute:02d}"
    return rendered


def compose(text: str, *, kind: str = "task", tag: Optional[str] = None,
            due: Optional[str] = None, repeat: Optional[str] = None,
            desc: Optional[Iterable[str]] = None,
            steps: Optional[Iterable[Any]] = None,
            ident: Optional[str] = None, frm: Optional[str] = None,
            cats: Optional[Dict[str, str]] = None) -> str:
    """One backlog line, in the app's notation.

    Open task or note, and nothing else: `[x]` and `[~]` are refused by the app in the backlog
    ("wykonane nie mieszka w backlogu").

    A date is written here, and that reverses what this docstring used to say. The sentence
    was "anything with a time belongs in the app where the grid can refuse a collision", and
    the refusal it appealed to happens on the DAY'S GRID, which no backlog line touches: a
    dated item waits here and arrives at dawn, a day later when its hour is taken. What the
    app refuses, it still refuses. See decision 0007.
    """
    cats = cats or {}
    marker = {"task": "open", "note": "note"}.get(kind)
    if marker is None:
        raise WriteRefused(f"nieznany rodzaj wpisu: {kind!r} (umiem „task” i „note”)")
    body = " ".join(str(text or "").split())
    if not body:
        raise WriteRefused("pusty wpis")
    if len(body) > config.NOTE_MAX_CHARS:
        raise WriteRefused(f"wpis ma {len(body)} znaków, a zapiszę najwyżej "
                           f"{config.NOTE_MAX_CHARS}")
    if tag and tag not in cats:
        raise WriteRefused(f"nie ma kategorii „{tag}” w {config.SETTINGS}")
    if marker == "note" and steps:
        raise WriteRefused("notatka nie ma kroków — zapisz to jako zadanie")
    if marker == "note" and (due or repeat):
        # `backlog-note` in the app's state machine carries neither a date nor a pattern
        # (xit/files.ts), so a dated note is not refused -- it is silently read as undated,
        # which is worse.
        raise WriteRefused("notatka w backlogu nie ma terminu ani powtarzania — "
                           "zapisz to jako zadanie albo bez terminu")
    parts = [BOX_BY_MARKER[marker], escape_text(body, lambda slug: slug in cats)]
    if due:
        parts += ["->", term(due)]
    if repeat:
        rule, why = rrule.check(repeat)
        if why:
            raise WriteRefused(f"reguła „{repeat}”: {why}")
        parts.append(f'#repeat="{rule}"')
    if tag:
        parts.append(f"#{tag}")
    # `#id=` is the repeat pattern's own identifier and `#from=` names the pattern a copy came
    # from (`line.ts`). Neither is ever invented here -- they are carried through an edit,
    # because losing an id orphans every copy the app has already made from it.
    if ident:
        parts.append(f"#id={ident}")
    if frm:
        parts.append(f"#from={frm}")

    lines = [" ".join(parts)]
    for line in desc or []:
        body_line = str(line).replace("\r", "")
        if not body_line.strip():
            raise WriteRefused("pusta linia opisu — w pozycji xit nie ma pustych linii, "
                               "bo pusta linia kończy grupę")
        lines += [INDENT + escape_desc(part) for part in body_line.split("\n")]
    for step in steps or []:
        text_part, done = (step, False) if isinstance(step, str) else (
            step.get("text", ""), bool(step.get("done")))
        step_body = " ".join(str(text_part or "").split())
        if not step_body:
            raise WriteRefused("pusty krok")
        lines.append(f"{INDENT}{'[x]' if done else '[ ]'} {step_body}")
    return "\n".join(lines)


def append_to_backlog(lines: Iterable[str], repo: Optional[Path] = None,
                      cats: Optional[Dict[str, str]] = None) -> List[str]:
    """Add lines to the head of the backlog, or leave the file exactly as it was.

    They go at the end of the FIRST group -- the one with no title, which is where the app
    itself keeps everything that is not in a project. Appending at the end of the file would
    drop them inside whichever project group happens to be last, where a tag of their own
    reads against the group's.

    The file is re-read after the write and restored if that added a single parse error. The
    app refuses a whole file over one bad line, and that same file feeds the calendar import,
    so the cost of being wrong here is the journal AND the calendar, not one entry.
    """
    repo = repo or config.REPO
    cats = categories(repo) if cats is None else cats
    path = repo / config.BACKLOG
    new = [str(line) for line in lines if str(line).strip()]
    if not new:
        return []

    try:
        before = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        before = ""
    except OSError as exc:
        raise WriteRefused(f"nie mogę przeczytać {config.BACKLOG}: {exc.strerror}") from exc

    _, errors_before = parse_items(before, place="backlog", source=config.BACKLOG, cats=cats,
                                   group_tags=projects(repo))
    body = before.split("\n")
    if body and body[-1] == "":
        body.pop()
    # The head group ends at the first blank line; with no blank line the whole file is it.
    end = next((i for i, line in enumerate(body) if not line.strip()), len(body))
    after = "\n".join(body[:end] + new + body[end:]) + "\n"

    _, errors_after = parse_items(after, place="backlog", source=config.BACKLOG, cats=cats,
                                  group_tags=projects(repo))
    if len(errors_after) > len(errors_before):
        fresh = [e for e in errors_after if e not in errors_before]
        raise WriteRefused("ten wpis zepsułby plik backlogu: "
                           + "; ".join(fresh[:3]))

    _write(path, after)
    return new


def _group_tags(repo: Path) -> Dict[str, str]:
    return projects(repo)


def _read_backlog_text(repo: Path) -> str:
    path = repo / config.BACKLOG
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
    except OSError as exc:
        raise WriteRefused(f"nie mogę przeczytać {config.BACKLOG}: {exc.strerror}") from exc


def _locate(text: str, ident: str, expect: str,
            cats: Dict[str, str], groups: Dict[str, str]) -> Item:
    """The one item an identifier names, with the text it was read as verified.

    Both halves are the guard. The identifier is the app's `#id=` for a recurring item and
    `BACKLOG.xit:<n>` for everything else -- an ordinal among items, which moves the moment
    anything above it is added or removed. So the caller also states the text it expects, and
    a mismatch means the list moved under it: that is a refusal, not a write one line off.
    """
    wanted = str(ident or "").strip()
    if not wanted:
        raise WriteRefused("nie podano, którą pozycję zmienić")
    items, _ = parse_items(text, place="backlog", source=config.BACKLOG, cats=cats,
                           group_tags=groups)
    found = next((i for i in items if i.id == wanted), None)
    if found is None:
        raise WriteRefused(f"nie ma w backlogu pozycji o identyfikatorze „{wanted}” — "
                           "przeczytaj backlog jeszcze raz")
    said = " ".join(str(expect or "").split())
    if said and said != " ".join(found.text.split()):
        raise WriteRefused(f"pozycja „{wanted}” to teraz „{found.text}”, a nie „{said}” — "
                           "treść się nie zgadza, więc nic nie zmieniam; przeczytaj backlog "
                           "jeszcze raz")
    return found


def _splice(text: str, item: Item, replacement: List[str]) -> str:
    """The file with *item*'s own lines swapped for *replacement* (empty removes it)."""
    body = text.split("\n")
    trailing = body and body[-1] == ""
    if trailing:
        body.pop()
    start = item.line - 1
    body[start:start + item.lines] = replacement
    return "\n".join(body) + ("\n" if body else "")


def _commit_or_refuse(repo: Path, text: str, before: str, cats: Dict[str, str],
                      groups: Dict[str, str]) -> None:
    """Write *text*, or refuse when it would add a parse error the file did not have.

    The same rule the appending path follows, for the same reason: the app rejects a whole
    file over one bad line, and that file feeds the calendar import.
    """
    _, errors_before = parse_items(before, place="backlog", source=config.BACKLOG, cats=cats,
                                   group_tags=groups)
    _, errors_after = parse_items(text, place="backlog", source=config.BACKLOG, cats=cats,
                                  group_tags=groups)
    if len(errors_after) > len(errors_before):
        fresh = [e for e in errors_after if e not in errors_before]
        raise WriteRefused("ta zmiana zepsułaby plik backlogu: " + "; ".join(fresh[:3]))
    _write(repo / config.BACKLOG, text)


def edit_in_backlog(ident: str, expect: str, changes: Dict[str, Any],
                    repo: Optional[Path] = None,
                    cats: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Change one item that is already in the backlog, in place.

    *changes* carries only what moves: a key left out stays as it was, and a key set to an
    empty value is CLEARED -- that is the only way to take a term or a rule off an item.
    The item goes back on its own lines, because the backlog groups by position: an item
    inside a project group carries no tag, and appending it elsewhere would quietly move it
    out of its project.
    """
    repo = repo or config.REPO
    cats = categories(repo) if cats is None else cats
    groups = _group_tags(repo)
    if not changes:
        raise WriteRefused("nie podano, co zmienić — nic nie zapisuję")

    before = _read_backlog_text(repo)
    item = _locate(before, ident, expect, cats, groups)

    def pick(key: str, current):
        if key not in changes:
            return current
        value = changes[key]
        return value if value not in ("", None, [], ()) else None

    marker = {"open": "task", "note": "note", "failed": "task", "done": "task"}.get(
        item.marker, "task")
    # An item inside a project group carries no tag of its own -- the group's title is the
    # category (`files.ts: inProject`). `item.cat` cannot tell the two apart, so ask the line
    # itself: a tag goes back on only if it was there, or if this change puts it there.
    head_line = before.split("\n")[item.line - 1]
    parsed, _ = parse_head(head_line, lambda slug: slug in cats)
    on_the_line = (parsed or {}).get("tag")
    tag = pick("category", on_the_line) if "category" in changes else on_the_line
    head = compose(
        str(pick("text", item.text) or ""),
        kind=marker,
        tag=tag,
        due=pick("due", f"{item.due}T{item.time}" if item.due and item.time else item.due),
        repeat=pick("repeat", item.repeat),
        desc=pick("desc", item.desc.split("\n") if item.desc else None),
        steps=pick("steps", [{"text": s.text, "done": s.done} for s in item.steps] or None),
        # A synthesized identifier (`BACKLOG.xit:3`) is this stack's own handle on an item the
        # app has never touched; it is not a member and must not be written into the file.
        ident=None if item.id.startswith(f"{config.BACKLOG}:") else item.id,
        frm=item.frm,
        cats=cats,
    )
    after = _splice(before, item, head.split("\n"))
    _commit_or_refuse(repo, after, before, cats, groups)
    return {"id": item.id, "before": item.text, "lines": head.split("\n")}


def drop_from_backlog(ident: str, expect: str, repo: Optional[Path] = None,
                      cats: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Remove one item and its continuation from the backlog.

    The only destructive path in this plugin. It takes the same identifier-plus-text guard as
    an edit, and the commit it leaves is the undo: nothing here is recoverable any other way.
    """
    repo = repo or config.REPO
    cats = categories(repo) if cats is None else cats
    groups = _group_tags(repo)
    before = _read_backlog_text(repo)
    item = _locate(before, ident, expect, cats, groups)
    after = _splice(before, item, [])
    _commit_or_refuse(repo, after, before, cats, groups)
    return {"id": item.id, "removed": item.text}


def _write(path: Path, text: str) -> None:
    """Atomically, because the app may be reading this file from a sync at any moment."""
    handle, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".diurnus-", suffix=".xit")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(text)
        os.replace(tmp, path)
    except OSError as exc:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise WriteRefused(f"nie udało się zapisać {path.name}: {exc.strerror}") from exc
