"""What may reach the speaker.

Ported from placek/buddy's `bridge/app.py:320-444`, where it was arrived at against a real
robot rather than reasoned out. It moves here because it is not TTS logic: Hermes synthesises
the audio, but nothing in Hermes knows that this particular listener hears asterisks as
nothing and a leading dash as the word "myślnik".
"""
from __future__ import annotations

import re

#: The six faces the firmware knows. A tag here is the model writing a stage direction it has
#: no tool for; `split_expression` honours it and `_BODY_TAG` stops the rest reaching the mouth.
EMOTIONS = ("neutral", "happy", "sleepy", "doubt", "sad", "angry")
_EMOTION_TAG = re.compile(rf"^\s*[\[(]\s*({'|'.join(EMOTIONS)})\s*[\])]\s*", re.IGNORECASE)

#: Note the absence of `-`: Polish is full of hyphenated words (biało-czerwony) and stripping
#: them slurs the vowels together. Bullets are handled line-wise below, where a LEADING dash
#: is unambiguous.
_MARKDOWN = re.compile(r"[*_`#>|~]+")
_BULLET = re.compile(r"^\s*(?:[-–—•*]|\d+[.)])\s+")

#: Everything the body can be told to do, spelled the way the firmware spells it. A model that
#: writes `[nod]` instead of calling a tool must not have it read out.
_BODY_WORDS = (
    f"{'|'.join(EMOTIONS)}"
    "|nod|shake|tilt|look_around|sigh|perk|bow|double_take|wobble"
    "|center|left|right|up|down|away"
    "|kute|sona|weka|seme|wawa|nasa|jaki|olin|pona|ike"
)
_BODY_TAG = re.compile(rf"[\[(]\s*(?:{_BODY_WORDS})\s*[\])]", re.IGNORECASE)
_TOOL_MENTION = re.compile(r"\b(?:stackchan|diurnus|mail|calendar)_[a-z_]+\b", re.IGNORECASE)

_EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF←-⇿⬀-⯿]")
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([.,!?;:…])")
_STRANDED_CLAUSE = re.compile(r"\s+[,;:]\s*$")

#: The silence contract with SOUL.md: the single word means "say nothing". Checked against the
#: whole reply, never a substring -- "cisza nocna zapadła" is a sentence, not an instruction.
_SILENCE = "cisza"


def split_expression(reply: str) -> tuple[str, str | None]:
    """Peel a leading `[happy]` off the reply, if the model wrote one.

    A tag it went to the trouble of writing is better evidence of intent than anything else on
    offer, and honouring it costs one regex. What it must not do is reach the speaker.
    """
    match = _EMOTION_TAG.match(reply or "")
    if not match:
        return (reply or "").strip(), None
    return reply[match.end():].strip(), match.group(1).lower()


def for_speech(text: str) -> str:
    """Strip what a speaker cannot pronounce.

    Line by line, because the interesting cases are structural: a bullet read aloud is a word,
    and a line ending in ':' followed by a list becomes ':.' if you merely swap newlines for
    full stops.
    """
    lines: list[str] = []
    for raw in (text or "").splitlines():
        # Body commands first, while `look_around` still has the underscore that keeps it from
        # being a word. A space, not nothing, so "Tak[nod]dalej" does not fuse into one word.
        line = _TOOL_MENTION.sub(" ", _BODY_TAG.sub(" ", raw))
        line = _EMOJI.sub("", _BULLET.sub("", _MARKDOWN.sub("", line))).strip()
        if not line:
            continue
        if line[-1] in ",;:":
            line = line[:-1] + "."
        elif line[-1] not in ".!?…":
            line += "."
        lines.append(line)
    spoken = re.sub(r"\s{2,}", " ", " ".join(lines))
    spoken = _STRANDED_CLAUSE.sub("", _SPACE_BEFORE_PUNCT.sub(r"\1", spoken))
    return re.sub(r"\.{2,}", ".", spoken).strip()


def is_silence(reply: str) -> bool:
    """True when the agent asked to say nothing at all."""
    return (reply or "").strip().strip(".!?… ").casefold() == _SILENCE
