"""What the robot says. Polish, one sentence, no slots left empty.

Templates rather than a model, for two of the three triggers, because there is no model
running when they fire: a hook that fires while a prompt is being drawn cannot call an LLM to
word itself, and a watcher thread waking at twenty-second intervals must not spend a turn of
inference on a sentence. The third trigger (`announce_done`) carries the agent's own words,
which is the whole reason it is a tool.

Every line here obeys the same three rules the platform hint gives the model, because the
speaker is the same speaker: Polish, one or two sentences, nothing a speaker cannot pronounce.
Specifically no identifiers -- a run id read out loud is twelve letters of noise, and the
person asked to go and look will look at the screen anyway.
"""
from __future__ import annotations

import re
from typing import Optional

#: Said when a prompt has been waiting long enough to be worth interrupting for. One per kind
#: the human-input hooks fire, and each says what KIND of answer is wanted, because that is
#: what decides whether the person has to stop what they are doing.
DECISIONS = {
    "approval": "Czekam na twoją zgodę.",
    "clarify": "Mam pytanie i czekam na odpowiedź.",
    "sudo": "Potrzebuję hasła, żeby iść dalej.",
    "elicitation": "Czekam na twoją decyzję.",
}
#: A kind the hooks grew after this was written. Still said, because a prompt nobody is told
#: about is the failure this trigger exists to prevent.
DECISION_FALLBACK = "Czekam na twoją decyzję."


def decision(kind: str) -> str:
    return DECISIONS.get(str(kind or "").strip().lower(), DECISION_FALLBACK)


def one_sentence(text: str) -> str:
    """The agent's own line, cut to one sentence a speaker can say.

    The robot's side strips markdown and caps the length too, and this is not that check
    repeated: it is the cut that decides WHERE a long answer ends. Truncating at the far end
    stops mid-word; keeping the first sentence ends where the model meant to.
    """
    first = re.split(r"(?<=[.!?])\s", str(text or "").strip(), maxsplit=1)[0]
    return re.sub(r"\s+", " ", first).strip()


def run_finished(brief: str = "", ticket: Optional[str] = None, *, ok: bool = True) -> str:
    """A Claude Code hand-off has stopped working.

    Says whether it ended well, because that decides what the person does next -- read the
    diff, or read the failure. It does NOT say what was produced: the outcome is collected by
    `claude_status`, which is where a verdict belongs, and a robot summarising a run it has
    not read would be the stack's one unverified claim.
    """
    what = _subject(brief, ticket)
    if ok:
        return f"Claude skończył pracę nad {what}." if what else "Claude skończył pracę."
    return f"Claude przerwał pracę nad {what}." if what else "Claude przerwał pracę."


def _subject(brief: str, ticket: Optional[str]) -> str:
    """What the hand-off was about, in a few words a speaker can say.

    The ticket's name first and the brief second: a ticket is already short and already names
    the work, while the brief is the user's own paragraph. Both are trimmed, because the robot
    reads whatever it is handed out loud and a brief can be eight thousand characters.
    """
    if ticket:
        name = re.sub(r"\.md$", "", str(ticket).strip().rsplit("/", 1)[-1])
        name = name.replace("-", " ").replace("_", " ").strip()
        if name:
            return _words(name, 6)
    return _words(str(brief or ""), 8)


def _words(text: str, limit: int) -> str:
    """The first *limit* words of the first sentence, with nothing a speaker trips over.

    No ellipsis on the cut: "…" is read as a pause by piper and as three dots by nothing at
    all, and a trailing fragment already sounds like a fragment.
    """
    first = re.split(r"(?<=[.!?])\s", str(text or "").strip(), maxsplit=1)[0]
    plain = re.sub(r"[`*_#>\[\]()]+", " ", first)
    plain = re.sub(r"\s+", " ", plain).strip(" .,:;-")
    words = plain.split(" ")
    return " ".join(words[:limit]) if words != [""] else ""
