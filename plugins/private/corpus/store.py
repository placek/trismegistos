"""The corpus on disk, read and never written.

One record per session, at ``<root>/YYYY/MM/DD/HHMM.md``: a front matter block the pipeline
wrote (`scripts/corpus.py`) and the transcript under it. The identifier is the recording's
own start time -- ``20261218-1430`` -- which is what a journal item carries as
``src: corpus:<id>`` and the reason nothing here renames a file.

Two properties this module holds on purpose:

- **A path is derived from an identifier, never taken from one.** The identifier is matched
  against a strict pattern and the path is built out of its digits, so there is no input that
  can carry `..`, a slash or a symlink out of the root. The resolve-and-compare afterwards is
  the second lock on the same door.
- **No function here writes.** No open-for-writing, no rename, no unlink, nothing that shells
  out. The pipeline is the only writer, and that is a property of the code rather than a rule
  somebody follows.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

#: `20261218-1430`, and nothing else is an identifier.
ID = re.compile(r"^(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})$")

FENCE = "---"


def fold(text: str) -> str:
    """Lower-case and strip Polish diacritics, so `zabka` finds `Żabka` and `marek` finds
    `Marek`. The same folding the journal's categories use."""
    lowered = str(text or "").casefold()
    return "".join(c for c in unicodedata.normalize("NFKD", lowered)
                   if not unicodedata.combining(c))


@dataclass(frozen=True)
class Record:
    """One session's transcript, as the model is allowed to see it."""

    id: str
    path: Path
    head: Dict[str, str] = field(default_factory=dict)
    text: str = ""

    @property
    def summary(self) -> Dict[str, object]:
        """What a search answer carries about a record: enough to choose it, never its text."""
        return {
            "id": self.id,
            "title": self.head.get("title") or "",
            "source": self.head.get("source") or "",
            "started": self.head.get("started") or "",
            "seconds": float(self.head.get("seconds") or 0),
            "characters": len(self.text),
        }


def record_path(root: Path, record_id: str) -> Optional[Path]:
    """The file an identifier names, or None when that is not an identifier.

    Built from the digits, not from the string: no input reaches the filesystem as a path.
    """
    match = ID.match(str(record_id or "").strip())
    if not match:
        return None
    year, month, day, hour, minute = match.groups()
    path = (root / year / month / day / f"{hour}{minute}.md").resolve()
    try:
        path.relative_to(Path(root).resolve())
    except ValueError:
        return None
    return path


def path_id(path: Path) -> str:
    """The identifier of a record at *path*: its day and the time in its name."""
    return f"{path.parts[-4]}{path.parts[-3]}{path.parts[-2]}-{path.stem}"


def split(text: str) -> Tuple[Dict[str, str], str]:
    """A record into its front matter and its transcript.

    Deliberately not a YAML parse: the header is `key: value` lines plus one list the model
    has no business reading back (`files:`, which names the audio on the card). A record
    without a header is not an error -- it is a record whose text is all of it.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != FENCE:
        return {}, text.strip()
    end = next((i for i, line in enumerate(lines[1:], start=1) if line.strip() == FENCE), None)
    if end is None:
        return {}, text.strip()
    head: Dict[str, str] = {}
    for line in lines[1:end]:
        if line.startswith((" ", "\t")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        head[key.strip()] = value.strip().strip('"')
    return head, "\n".join(lines[end + 1:]).strip()


def read(path: Path) -> Optional[Record]:
    """One record, or None when it is not there or not readable."""
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    head, text = split(raw)
    return Record(id=path_id(path), path=path, head=head, text=text)


def records(root: Path) -> List[Path]:
    """Every record in the store, newest first. The path IS the order: a record is named for
    the time its recording started, so sorting the paths sorts the conversations."""
    try:
        if not Path(root).is_dir():
            return []
    except OSError:
        return []
    return sorted(Path(root).glob("[0-9][0-9][0-9][0-9]/[0-9][0-9]/[0-9][0-9]/*.md"),
                  reverse=True)


def find(root: Path, record_id: str) -> Optional[Record]:
    path = record_path(Path(root), record_id)
    if path is None or not path.is_file():
        return None
    return read(path)


def matching_lines(text: str, terms: List[str], *, limit: int, chars: int) -> List[str]:
    """The lines that carry a term, trimmed. Never the whole transcript: the answer is what
    the search found, and the record itself is one `corpus_show` away."""
    out: List[str] = []
    for line in text.splitlines():
        folded = fold(line)
        if any(term in folded for term in terms):
            trimmed = " ".join(line.split())
            out.append(trimmed[:chars] + ("…" if len(trimmed) > chars else ""))
        if len(out) >= limit:
            break
    return out


def search(root: Path, query: str, *, limit: int, matches: int,
           match_chars: int) -> List[Dict[str, object]]:
    """Records whose transcript or title carries every term of *query*, newest first.

    An empty query is not an error and not everything: it is the most recent *limit* records,
    which is what "co nagrałem dzisiaj" asks for.
    """
    terms = [fold(term) for term in str(query or "").split() if term.strip()]
    out: List[Dict[str, object]] = []
    for path in records(root):
        if len(out) >= limit:
            break
        record = read(path)
        if record is None:
            continue
        haystack = fold(f"{record.head.get('title', '')}\n{record.text}")
        if terms and not all(term in haystack for term in terms):
            continue
        hit = dict(record.summary)
        if terms:
            hit["matches"] = matching_lines(record.text, terms, limit=matches,
                                            chars=match_chars)
        out.append(hit)
    return out


def part_count(text: str, chars: int) -> int:
    return max(1, -(-len(text) // max(1, chars)))


def show(root: Path, record_id: str, *, part: int, chars: int) -> Dict[str, object]:
    """One record, one slice of it, and how many slices there are.

    An hour of speech does not fit in an answer worth reading, and a silent truncation would
    let a model summarise the first six thousand characters as if they were the conversation.
    """
    record = find(Path(root), record_id)
    if record is None:
        return {"error": f"nie ma takiego nagrania w korpusie: {record_id}"}
    total = part_count(record.text, chars)
    index = min(max(int(part or 1), 1), total)
    start = (index - 1) * chars
    return {
        **record.summary,
        "part": index,
        "parts": total,
        "text": record.text[start:start + chars],
    }
