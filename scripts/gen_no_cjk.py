#!/usr/bin/env python3
"""Ban CJK tokens: a logit_bias table per model, for the effort shim to send.

The Qwen models served here drift into Chinese mid-answer -- a comment, a string, a
variable name -- and the generated project is broken by it. A system-prompt line asks them
not to; this makes it impossible by sampling. For every token in the model's vocabulary
the decoded text is tested against the CJK ranges below, and a hit is written as
``{"<id>": -100}`` to ``biases/<model>.json``. ``effort/server.py`` adds that table to
every chat completion it forwards, so there is one place it is applied, not one per client.

    uv run --no-project --with gguf scripts/gen_no_cjk.py            # every model in presets.ini
    uv run --no-project --with gguf scripts/gen_no_cjk.py --gguf X.gguf
    python3 scripts/gen_no_cjk.py --tokenizer-json tokenizer.json --name <stem>

The vocabulary comes from the GGUF itself (``tokenizer.ggml.tokens``, read through the
header only, no weights loaded) or from a Hugging Face ``tokenizer.json``. Both store a
byte-level BPE token as GPT-2's printable stand-ins for bytes, so decoding a token is
mapping those back to bytes and reading them as UTF-8 -- what ``decode([id])`` does.

What is never banned: a token carrying a Polish letter (even beside a CJK one), control
and special tokens, and anything outside the CJK ranges -- which already leaves ASCII and
typographic punctuation (U+2000-U+206F) alone.

``--byte-fragments`` also bans tokens that are an incomplete UTF-8 sequence starting with a
lead byte 0xE3-0xE9 (the three-byte forms of U+3000-U+9FFF), for when whole-character bans
are not enough and the model spells a character out of byte tokens. It never touches 0xC4,
0xC5 (Polish) or 0xE2 (typographic punctuation). Off by default: use it only if the
regression check still finds CJK.
"""
from __future__ import annotations

import argparse
import configparser
import json
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
BIAS = -100
#: The ranges the operator asked to ban: CJK radicals to unified ideographs (with kana,
#: Hangul jamo and CJK punctuation inside), Hangul syllables, compatibility ideographs,
#: half- and full-width forms.
CJK = re.compile(r"[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF\uFF00-\uFFEF]")
POLISH = re.compile(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]")
#: Lead bytes of the three-byte UTF-8 forms of U+3000..U+9FFF.
FRAGMENT_LEADS = range(0xE3, 0xEA)

# GGUF token types (llama.cpp's llama_token_type): only normal tokens are text the model
# writes; control, user-defined and unused ones are markup or padding.
NORMAL, BYTE = 1, 6


def _bytes_to_unicode() -> Dict[int, str]:
    """GPT-2's map from each byte to a printable character, as byte-level BPE stores it."""
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) \
        + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, map(chr, cs)))


BYTE_DECODER = {c: b for b, c in _bytes_to_unicode().items()}
_BYTE_TOKEN = re.compile(r"^<0x([0-9A-Fa-f]{2})>$")


def token_bytes(text: str, byte_level: bool) -> Optional[bytes]:
    """The raw bytes a vocabulary entry stands for, or None when it is not plain text."""
    m = _BYTE_TOKEN.match(text)
    if m:                                    # SentencePiece-style byte fallback token
        return bytes([int(m.group(1), 16)])
    if not byte_level:
        return text.replace("\u2581", " ").encode("utf-8")
    try:
        return bytes(BYTE_DECODER[ch] for ch in text)
    except KeyError:
        return None                          # not a byte-level token: special or added


def classify(raw: bytes, fragments: bool) -> str:
    """``ban``, ``keep-polish`` or ``keep`` for one token's bytes."""
    try:
        text = raw.decode("utf-8")
        complete = True
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
        complete = False
    if POLISH.search(text):
        return "keep-polish" if CJK.search(text) else "keep"
    if CJK.search(text):
        return "ban"
    if fragments and not complete and raw and raw[0] in FRAGMENT_LEADS:
        return "ban"
    return "keep"


def bans(vocab: Iterable[Tuple[int, str, bool]], byte_level: bool,
         fragments: bool) -> Tuple[List[int], Dict[str, int]]:
    """Token ids to ban, and counts of what was decided. *vocab* yields
    ``(id, text, is_normal_text)``."""
    banned: List[int] = []
    stats = {"tokens": 0, "banned": 0, "kept_polish_mixed": 0, "skipped_special": 0}
    for tid, text, normal in vocab:
        stats["tokens"] += 1
        raw = token_bytes(text, byte_level) if normal else None
        if raw is None:
            stats["skipped_special"] += 1
            continue
        verdict = classify(raw, fragments)
        if verdict == "ban":
            banned.append(tid)
        elif verdict == "keep-polish":
            stats["kept_polish_mixed"] += 1
    stats["banned"] = len(banned)
    return sorted(banned), stats


def vocab_from_gguf(path: Path) -> Tuple[List[Tuple[int, str, bool]], bool]:
    from gguf import GGUFReader              # only this path needs the package

    reader = GGUFReader(str(path), "r")

    def field(name):
        f = reader.fields.get(name)
        if f is None:
            return None
        return [f.parts[i] for i in f.data]

    tokens = [bytes(p).decode("utf-8", errors="replace") for p in field("tokenizer.ggml.tokens")]
    types = field("tokenizer.ggml.token_type")
    types = [int(t[0]) for t in types] if types else [NORMAL] * len(tokens)
    model = bytes(field("tokenizer.ggml.model")[0]).decode()
    byte_level = model == "gpt2"
    return [(i, t, ty in (NORMAL, BYTE)) for i, (t, ty) in enumerate(zip(tokens, types))], byte_level


def vocab_from_tokenizer_json(path: Path) -> Tuple[List[Tuple[int, str, bool]], bool]:
    data = json.loads(path.read_text(encoding="utf-8"))
    model = data.get("model") or {}
    vocab = dict(model.get("vocab") or {})
    if isinstance(model.get("vocab"), list):         # Unigram: [[piece, score], ...]
        vocab = {piece: i for i, (piece, _score) in enumerate(model["vocab"])}
    special = {t["content"]: t["id"] for t in data.get("added_tokens") or []}
    decoder = json.dumps(data.get("decoder") or {}) + json.dumps(data.get("pre_tokenizer") or {})
    byte_level = "ByteLevel" in decoder
    entries = [(i, t, True) for t, i in vocab.items() if t not in special]
    entries += [(i, t, False) for t, i in special.items()]
    return sorted(entries), byte_level


def models_in_presets(presets: Path, models_dir: Path) -> List[Path]:
    """Every GGUF a preset section loads, mapped from the container's /models to the host."""
    cfg = configparser.ConfigParser(interpolation=None, comment_prefixes=(";", "#"),
                                    inline_comment_prefixes=(";",), strict=False)
    cfg.read(presets, encoding="utf-8")
    out = []
    for section in cfg.sections():
        model = cfg[section].get("model")
        if model:
            out.append(models_dir / Path(model).name)
    return out


def write(name: str, banned: List[int], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.json"
    path.write_text(json.dumps({str(i): BIAS for i in banned}, separators=(",", ":")) + "\n",
                    encoding="utf-8")
    return path


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--gguf", type=Path, action="append", help="a GGUF file (repeatable)")
    src.add_argument("--tokenizer-json", type=Path, help="a Hugging Face tokenizer.json")
    ap.add_argument("--name", help="output name for --tokenizer-json (the GGUF's stem)")
    ap.add_argument("--presets", type=Path, default=ROOT / "llama" / "presets.ini")
    ap.add_argument("--models-dir", type=Path, default=Path("/srv/data/models"),
                    help="host directory mounted at /models in the router")
    ap.add_argument("--out", type=Path, default=ROOT / "biases")
    ap.add_argument("--byte-fragments", action="store_true",
                    help="also ban incomplete UTF-8 tokens led by 0xE3-0xE9")
    args = ap.parse_args(argv)

    jobs: List[Tuple[str, Path, str]] = []
    if args.tokenizer_json:
        if not args.name:
            ap.error("--tokenizer-json needs --name (the GGUF's file stem)")
        jobs.append((args.name, args.tokenizer_json, "json"))
    else:
        for path in args.gguf or models_in_presets(args.presets, args.models_dir):
            jobs.append((path.stem, path, "gguf"))
    if not jobs:
        print(f"no model in {args.presets}", file=sys.stderr)
        return 2

    for name, path, kind in jobs:
        if not path.is_file():
            print(f"{name}: {path} does not exist", file=sys.stderr)
            return 2
        vocab, byte_level = (vocab_from_gguf if kind == "gguf" else vocab_from_tokenizer_json)(path)
        banned, stats = bans(vocab, byte_level, args.byte_fragments)
        out = write(name, banned, args.out)
        print(f"{name}: {stats['banned']} of {stats['tokens']} tokens banned "
              f"({stats['skipped_special']} special skipped, {stats['kept_polish_mixed']} "
              f"kept for a Polish letter; byte-fragments {'on' if args.byte_fragments else 'off'}) "
              f"-> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
