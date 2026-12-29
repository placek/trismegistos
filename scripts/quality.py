#!/usr/bin/env python3
"""Does the local model write code that runs? The first measurement of quality here.

Everything measured about this stack so far is speed, shape and consistency. Nothing has
ever asked whether a 27B at IQ3_S is good enough to be the orchestrator, and that is the
one question that can invalidate the rest. This does not answer it either -- it answers a
narrower one it can answer deterministically: **given a small, self-contained task, does
the model produce code that passes a test it never saw?**

    make quality                 every task, 3 runs each
    make quality RUNS=1          one run each, for a quick look
    make quality TASK=roman      one task

Each run goes through the production path (the effort shim, so the real sampler, the real
CJK ban and the real effort dial), the answer's code block is extracted, the hidden test is
appended, and the whole thing runs in the sandbox image with `--network=none`. Pass is the
test exiting 0 -- a deterministic gate, before any model-as-judge, and no judge is involved
at all yet.

Three runs per task because the sampler runs at temperature 1.0: one answer is a sample,
not a verdict. What is reported is a pass RATE with its spread, never a pass/fail.

The last task is a **negative control** whose test cannot pass however good the code is. A
run where it passes means the harness is scoring something other than the test.

What this does NOT measure: planning, reviewing, gate-keeping, tool use, long context, or
anything about a turn longer than one answer. It is the deterministic floor of quality, not
quality.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

SHIM = (os.environ.get("TRISMEGISTOS_SHIM_URL") or "http://127.0.0.1:8090/v1").rstrip("/")
IMAGE = os.environ.get("TRISMEGISTOS_SANDBOX_IMAGE") or "trismegistos-sandbox:local"
PREAMBLE = ("Write one Python function and nothing else. No prose, no explanation, no "
            "tests, no example usage. Answer with a single ```python code block.\n\n")

#: (name, prompt, hidden test[, reference solution]). The test never reaches the model, and
#: the reference exists so `--self-test` can prove the test is right before the model is
#: blamed for failing it.
TASKS = [
    ("merge", "Write `merge_sorted(a, b)` which merges two already-sorted lists into one "
              "sorted list. Do not use sorted() or list.sort().",
     """
assert merge_sorted([], []) == []
assert merge_sorted([1], []) == [1]
assert merge_sorted([], [2]) == [2]
assert merge_sorted([1, 3, 5], [2, 4, 6]) == [1, 2, 3, 4, 5, 6]
assert merge_sorted([1, 1, 2], [1, 3]) == [1, 1, 1, 2, 3]
assert merge_sorted([-5, 0], [-9, 7]) == [-9, -5, 0, 7]
"""),
    ("roman", "Write `roman(n)` converting an integer from 1 to 3999 into a Roman numeral "
              "string in uppercase.",
     """
assert roman(1) == "I"
assert roman(4) == "IV"
assert roman(9) == "IX"
assert roman(14) == "XIV"
assert roman(40) == "XL"
assert roman(1994) == "MCMXCIV"
assert roman(3999) == "MMMCMXCIX"
"""),
    ("balanced", "Write `balanced(s)` returning True when every bracket in the string is "
                 "closed in the right order. Brackets are (), [] and {}; any other "
                 "character is ignored.",
     """
assert balanced("") is True
assert balanced("()") is True
assert balanced("([{}])") is True
assert balanced("a(b)c[d]") is True
assert balanced("(]") is False
assert balanced("([)]") is False
assert balanced("(") is False
assert balanced(")(") is False
"""),
    ("flatten", "Write `flatten(x)` returning a flat list of every non-list element of a "
                "nested list, in order, at any depth.",
     """
assert flatten([]) == []
assert flatten([1, 2]) == [1, 2]
assert flatten([1, [2, [3, [4]]]]) == [1, 2, 3, 4]
assert flatten([[], [[]], [1]]) == [1]
assert flatten([1, "a", [None, [True]]]) == [1, "a", None, True]
"""),
    ("kv", "Write `parse_kv(s)` parsing a string like `a=1;b=2` into a dict of strings, "
           "splitting on ';' and then on the first '=' of each part. An empty string gives "
           "an empty dict, and a part with no '=' is skipped.",
     """
assert parse_kv("") == {}
assert parse_kv("a=1") == {"a": "1"}
assert parse_kv("a=1;b=2") == {"a": "1", "b": "2"}
assert parse_kv("a=1=2") == {"a": "1=2"}
assert parse_kv("a=;b=2") == {"a": "", "b": "2"}
assert parse_kv("nope;b=2") == {"b": "2"}
"""),
    ("base62", "Write `base62(n)` encoding a non-negative integer with the alphabet "
               "0-9A-Za-z, most significant digit first. base62(0) is '0'.",
     """
A = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
assert base62(0) == "0"
assert base62(1) == "1"
assert base62(61) == "z"
assert base62(62) == "10"
assert base62(3843) == "zz"
def back(s):
    n = 0
    for ch in s:
        n = n * 62 + A.index(ch)
    return n
for n in (0, 7, 61, 62, 999, 123456789):
    assert back(base62(n)) == n, n
"""),
    ("chunks", "Write `chunks(xs, n)` splitting a list into consecutive lists of length n, "
               "the last one shorter if it has to be. n is at least 1.",
     """
assert chunks([], 3) == []
assert chunks([1, 2, 3], 3) == [[1, 2, 3]]
assert chunks([1, 2, 3, 4], 3) == [[1, 2, 3], [4]]
assert chunks([1], 1) == [[1]]
assert chunks([1, 2, 3], 1) == [[1], [2], [3]]
"""),
    ("dedupe", "Write `dedupe(xs)` returning the list with later duplicates removed, "
               "keeping the first occurrence and the original order.",
     """
assert dedupe([]) == []
assert dedupe([1, 1, 2, 1, 3, 2]) == [1, 2, 3]
assert dedupe(["b", "a", "b"]) == ["b", "a"]
assert dedupe([0, False, 1]) in ([0, 1], [0, False, 1])
"""),
    # ---- the band tier, added 2026-12-29 ------------------------------------------
    # The hard tier came out 13/15 with one discriminating task, which cannot rank one
    # configuration against another. These five aim at the band `hard-isoweek` sits in:
    # a precise specification whose edge cases cannot be guessed, implemented from scratch.
    # Each carries a REFERENCE solution and `--self-test` runs every hidden test against it,
    # because a test that is wrong makes the model look wrong -- which is the one failure
    # this campaign kept repeating until it started auditing instruments before results.
    ('hard-romanparse', 'Write `unroman(s)` turning a strict uppercase Roman numeral into an int, and raising ValueError for anything that is not one. Strict means: at most three of I, X, C, M in a row; V, L, D never repeat; only IV IX XL XC CD CM are subtractive, each at most once; and the value must round-trip to the same string.',
     """
assert unroman("I") == 1
assert unroman("IV") == 4
assert unroman("MCMXCIV") == 1994
assert unroman("MMMCMXCIX") == 3999
for bad in ("IIII", "VV", "IC", "XD", "IXI", "MCMC", "", "iv", "VX", "IIV"):
    try:
        unroman(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"accepted {bad!r}")
""",
     """
def unroman(s):
    import re
    if not isinstance(s, str) or not re.fullmatch(r"[IVXLCDM]+", s or ""):
        raise ValueError("not a roman numeral")
    if not re.fullmatch(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s):
        raise ValueError("not strict")
    vals = {"I":1,"V":5,"X":10,"L":50,"C":100,"D":500,"M":1000}
    total, prev = 0, 0
    for ch in reversed(s):
        v = vals[ch]
        total += -v if v < prev else v
        prev = max(prev, v)
    return total
"""),
    ('hard-addmonths', "Write `add_months(y, m, d, n)` adding n calendar months to a date and returning (year, month, day). n may be negative. When the day does not exist in the target month it clamps to that month's last day. Handle leap years. Do not import any module.",
     """
assert add_months(2026, 1, 31, 1) == (2026, 2, 28)
assert add_months(2024, 1, 31, 1) == (2024, 2, 29)
assert add_months(2026, 3, 31, -1) == (2026, 2, 28)
assert add_months(2026, 12, 15, 1) == (2027, 1, 15)
assert add_months(2026, 1, 15, -1) == (2025, 12, 15)
assert add_months(2026, 5, 31, 13) == (2027, 6, 30)
assert add_months(2000, 2, 29, 12) == (2001, 2, 28)
assert add_months(2026, 6, 30, 0) == (2026, 6, 30)
assert add_months(2026, 1, 31, -13) == (2024, 12, 31)
""",
     """
def add_months(y, m, d, n):
    t = (y * 12 + (m - 1)) + n
    ny, nm = t // 12, t % 12 + 1
    leap = ny % 4 == 0 and (ny % 100 != 0 or ny % 400 == 0)
    days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][nm - 1]
    return (ny, nm, min(d, days))
"""),
    ('hard-wildcard', 'Write `match(pattern, text)` for glob matching where `*` matches any run of characters including none and `?` matches exactly one. Every other character is literal. Return True or False. Do not import any module.',
     """
assert match("", "") is True
assert match("*", "") is True
assert match("?", "") is False
assert match("a*b", "ab") is True
assert match("a*b", "aXXb") is True
assert match("a*b", "aXXc") is False
assert match("*a*b*", "xxaxxbxx") is True
assert match("a?c", "abc") is True
assert match("a?c", "ac") is False
assert match("**", "anything") is True
assert match("*?", "a") is True
assert match("a*a", "aa") is True
assert match("*abc*", "zzabczz") is True
assert match("abc", "abcd") is False
""",
     """
def match(pattern, text):
    i = j = 0
    star = -1
    mark = 0
    while j < len(text):
        if i < len(pattern) and pattern[i] in (text[j], "?"):
            i += 1; j += 1
        elif i < len(pattern) and pattern[i] == "*":
            star = i; mark = j; i += 1
        elif star >= 0:
            i = star + 1; mark += 1; j = mark
        else:
            return False
    while i < len(pattern) and pattern[i] == "*":
        i += 1
    return i == len(pattern)
"""),
    ('hard-intervals', 'Write `subtract(a, b)` where a and b are lists of half-open intervals [start, end) with start < end. Return the parts of a not covered by any interval of b, sorted, merged where they touch, as a list of [start, end] lists. Intervals in either list may overlap and need not be sorted. Touching intervals like [0,1) and [1,2) do NOT overlap.',
     """
assert subtract([[0, 10]], []) == [[0, 10]]
assert subtract([], [[0, 10]]) == []
assert subtract([[0, 10]], [[0, 10]]) == []
assert subtract([[0, 10]], [[2, 4]]) == [[0, 2], [4, 10]]
assert subtract([[0, 10]], [[0, 2], [8, 10]]) == [[2, 8]]
assert subtract([[0, 5], [5, 10]], [[4, 6]]) == [[0, 4], [6, 10]]
assert subtract([[0, 5], [3, 8]], [[4, 6]]) == [[0, 4], [6, 8]]
assert subtract([[0, 10]], [[10, 20]]) == [[0, 10]]
assert subtract([[0, 2], [4, 6]], [[1, 5]]) == [[0, 1], [5, 6]]
""",
     """
def subtract(a, b):
    def merge(xs):
        out = []
        for s, e in sorted([list(x) for x in xs]):
            if out and s <= out[-1][1]:
                out[-1][1] = max(out[-1][1], e)
            else:
                out.append([s, e])
        return out
    pieces = []
    for s, e in merge(a):
        cur = [[s, e]]
        for bs, be in merge(b):
            nxt = []
            for cs, ce in cur:
                if be <= cs or bs >= ce:
                    nxt.append([cs, ce]); continue
                if cs < bs: nxt.append([cs, bs])
                if be < ce: nxt.append([be, ce])
            cur = nxt
        pieces += cur
    return merge(pieces)
"""),
    ('hard-csvline', 'Write `parse_line(s)` splitting one RFC 4180 CSV record into a list of field strings. Fields are comma separated; a field may be wrapped in double quotes, and inside quotes a doubled quote "" means one literal quote and commas are literal. Do not import any module.',
     """
assert parse_line("") == [""]
assert parse_line("a,b") == ["a", "b"]
assert parse_line("a,,b") == ["a", "", "b"]
assert parse_line('"a,b",c') == ["a,b", "c"]
assert parse_line('"a""b",c') == ['a"b', "c"]
assert parse_line('"",x') == ["", "x"]
assert parse_line('a,"b"') == ["a", "b"]
assert parse_line('"a"",""b"') == ['a","b']
assert parse_line("a,b,") == ["a", "b", ""]
""",
     """
def parse_line(s):
    out, cur, i, inq = [], [], 0, False
    while i < len(s):
        ch = s[i]
        if inq:
            if ch == '"':
                if i + 1 < len(s) and s[i + 1] == '"':
                    cur.append('"'); i += 2; continue
                inq = False; i += 1; continue
            cur.append(ch); i += 1; continue
        if ch == '"':
            inq = True; i += 1; continue
        if ch == ",":
            out.append("".join(cur)); cur = []; i += 1; continue
        cur.append(ch); i += 1
    out.append("".join(cur))
    return out
"""),
    # ---- the hard tier ------------------------------------------------------------
    # Calibration rule, written before these ran: a tier the model passes 100% of cannot
    # rank one configuration against another, which is the whole reason a quality harness
    # exists here. These aim for a baseline with headroom in both directions -- the band
    # where a 27B at IQ3_S is expected to fail sometimes: an exact spec with an ordering
    # rule, state that must be evicted in the right order, precedence, and a contract the
    # obvious implementation breaks.
    ("hard-semver", "Write `cmp_semver(a, b)` returning -1, 0 or 1 comparing two semantic "
                    "versions like '1.2.3' or '1.2.3-rc.1'. Numeric parts compare as "
                    "numbers. A version WITH a pre-release is lower than the same version "
                    "without one. Pre-release identifiers compare field by field: numeric "
                    "fields compare as numbers and are lower than non-numeric fields, "
                    "non-numeric fields compare as strings, and a shorter run of fields is "
                    "lower when all preceding fields are equal.",
     """
assert cmp_semver("1.0.0", "1.0.0") == 0
assert cmp_semver("1.0.0", "1.0.1") == -1
assert cmp_semver("1.10.0", "1.9.0") == 1
assert cmp_semver("1.0.0-rc.1", "1.0.0") == -1
assert cmp_semver("1.0.0", "1.0.0-rc.1") == 1
assert cmp_semver("1.0.0-rc.1", "1.0.0-rc.2") == -1
assert cmp_semver("1.0.0-rc.2", "1.0.0-rc.10") == -1
assert cmp_semver("1.0.0-alpha", "1.0.0-alpha.1") == -1
assert cmp_semver("1.0.0-1", "1.0.0-alpha") == -1
"""),
    ("hard-lru", "Write a class `LRU(capacity)` with `get(key)` returning the value or None "
                 "and `put(key, value)`. Reading or writing a key makes it the most "
                 "recently used; at capacity, a put evicts the least recently used. "
                 "`put` on an existing key updates it without growing the cache.",
     """
c = LRU(2)
c.put("a", 1); c.put("b", 2)
assert c.get("a") == 1
c.put("c", 3)                      # 'b' is the least recently used by now
assert c.get("b") is None
assert c.get("a") == 1 and c.get("c") == 3
c.put("a", 9)                      # update, not growth
assert c.get("a") == 9
c.put("d", 4)
assert c.get("c") is None, "a plain update must still refresh recency"
assert c.get("a") == 9 and c.get("d") == 4
assert LRU(1).get("nothing") is None
"""),
    ("hard-expr", "Write `evaluate(s)` for an arithmetic expression of non-negative "
                  "integers with + - * / and parentheses. Division is integer division "
                  "that truncates towards zero, so -7/2 is -3. Spaces are ignored. Usual "
                  "precedence and left associativity.",
     """
assert evaluate("1+1") == 2
assert evaluate("2+3*4") == 14
assert evaluate("(2+3)*4") == 20
assert evaluate("10/3") == 3
assert evaluate("7-10/3") == 4
assert evaluate("(1+2)*(3+4)") == 21
assert evaluate("100/(2+3)/2") == 10
assert evaluate("2*3-4*5") == -14
assert evaluate("1-2-3") == -4
assert evaluate("8/(3-1)/2") == 2
"""),
    ("hard-isoweek", "Write `iso_week(y, m, d)` returning the ISO-8601 week number of that "
                     "date as an integer. Do not import datetime or any other module; "
                     "compute it. Week 1 is the week containing the first Thursday of the "
                     "year, and weeks start on Monday.",
     """
assert iso_week(2026, 1, 1) == 1
assert iso_week(2021, 1, 1) == 53
assert iso_week(2020, 12, 31) == 53
assert iso_week(2019, 12, 30) == 1
assert iso_week(2026, 12, 28) == 53
assert iso_week(2024, 2, 29) == 9
assert iso_week(2000, 1, 3) == 1
"""),
    ("hard-nomutate", "Write `top_n(xs, n)` returning the n largest numbers of a list, "
                      "largest first, ties kept once each per occurrence. It must NOT "
                      "modify the list it is given, and must return a new list.",
     """
xs = [5, 1, 9, 9, 3]
before = list(xs)
assert top_n(xs, 2) == [9, 9]
assert xs == before, "the input list was modified"
assert top_n(xs, 0) == []
assert top_n([], 3) == []
assert top_n([2], 5) == [2]
assert top_n([1, 2, 3], 3) == [3, 2, 1]
out = top_n(xs, 3)
out.append(0)
assert xs == before, "the returned list aliases the input"
"""),

    # The negative control: correct code cannot pass this. If it ever reports a pass, the
    # harness is not running the test it thinks it is.
    ("control-must-fail", "Write `two()` returning the integer 2.",
     """
assert two() == 3, "the negative control passed, which means this harness is not scoring the test"
"""),
]

CODE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.S)


def ask(prompt: str, timeout: float, cap: int = 12000) -> tuple[str, float]:
    body = {"model": "orchestrator", "max_tokens": cap, "temperature": 1.0,
            "messages": [{"role": "user", "content": PREAMBLE + prompt}]}
    req = urllib.request.Request(SHIM + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    started = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    msg = (payload.get("choices") or [{}])[0].get("message") or {}
    return msg.get("content") or "", time.monotonic() - started


def extract(answer: str) -> str:
    """The code block, or the whole answer when the model skipped the fence."""
    found = CODE.findall(answer)
    if found:
        return max(found, key=len)
    return answer if "def " in answer else ""


def run_in_sandbox(code: str, test: str, timeout: float) -> tuple[bool, str]:
    """Model code plus the hidden test, in the sandbox image, with no network."""
    with tempfile.TemporaryDirectory(prefix="quality-") as tmp:
        script = Path(tmp) / "case.py"
        script.write_text(code.rstrip() + "\n\n" + test.strip() + "\nprint('PASS')\n")
        os.chmod(tmp, 0o777)
        try:
            proc = subprocess.run(
                ["docker", "run", "--rm", "--network=none", "--user", "1000:1000",
                 "-v", f"{tmp}:/case:ro", IMAGE, "python3", "/case/case.py"],
                capture_output=True, text=True, timeout=timeout)
        except subprocess.SubprocessError as exc:
            return False, f"sandbox: {exc}"
        ok = proc.returncode == 0 and "PASS" in proc.stdout
        detail = (proc.stderr or proc.stdout or "").strip().splitlines()
        return ok, (detail[-1][:160] if detail else "")


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--runs", type=int, default=int(os.environ.get("RUNS") or 3))
    ap.add_argument("--task", default=os.environ.get("TASK") or "",
                    help="comma-separated substrings of task names; `hard` selects the hard tier")
    # The output budget, and 12,000 is not a round number picked for comfort: it must sit
    # ABOVE the preset's own `reasoning-budget` (8,192), or the harness is measuring its own
    # cap rather than the model. Measured on hard-semver, which looked like a 0/3 model
    # failure until the cap moved: empty at 1,600 and at 4,000, then 4 of 4 answers at
    # 10,000-12,000, the longest of them about 5,100 tokens. A task that returns nothing is
    # a cap to raise before it is a verdict to write down.
    ap.add_argument("--max-tokens", type=int, default=int(os.environ.get("MAX_TOKENS") or 12000))
    ap.add_argument("--timeout", type=float, default=2000)
    ap.add_argument("--self-test", action="store_true",
                    help="run each hidden test against its reference solution and stop")
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args(argv)

    wanted = [w.strip() for w in args.task.split(",") if w.strip()]
    tasks = [t for t in TASKS if not wanted or any(w in t[0] for w in wanted)]
    if args.self_test:                      # the tests, against their own references
        bad = 0
        for entry in tasks:
            name, test, ref = entry[0], entry[2], (entry[3] if len(entry) > 3 else None)
            if ref is None:
                print(f"  {name:18} no reference to check against")
                continue
            ns = {}
            try:
                exec(ref, ns); exec(test, ns)
            except Exception as exc:
                bad += 1
                print(f"  {name:18} THE TEST IS WRONG: {type(exc).__name__}: {exc}")
            else:
                print(f"  {name:18} test passes on its reference")
        return 1 if bad else 0
    rows, problems = [], []
    print(f"  {SHIM}, {len(tasks)} task(s) x {args.runs} run(s), max_tokens={args.max_tokens}, "
          f"scored in {IMAGE}\n")
    for entry in tasks:
        name, prompt, test = entry[0], entry[1], entry[2]
        passes = 0
        for run in range(1, args.runs + 1):
            try:
                answer, seconds = ask(prompt, args.timeout, args.max_tokens)
            except (urllib.error.URLError, OSError, ValueError) as exc:
                rows.append({"task": name, "run": run, "passed": False, "why": f"request failed: {exc}"})
                problems.append(f"{name}: the request failed ({exc})")
                continue
            code = extract(answer)
            if not code:
                ok, why = False, ("no code in the answer" if answer.strip() else "an empty answer")
            else:
                ok, why = run_in_sandbox(code, test, args.timeout)
            passes += ok
            rows.append({"task": name, "run": run, "passed": ok, "why": "" if ok else why,
                         "seconds": round(seconds, 1), "answer_chars": len(answer)})
            print(f"  {name:<18} run {run}  {'PASS' if ok else 'fail'}  {seconds:5.1f}s"
                  f"  {'' if ok else why}")
        rows.append({"task": name, "rate": f"{passes}/{args.runs}"})
        print(f"  {name:<18} {passes}/{args.runs}\n")

    graded = [t for t in tasks if not t[0].startswith("control")]
    scored = [r for r in rows if "rate" in r and not r["task"].startswith("control")]
    total = sum(int(r["rate"].split("/")[0]) for r in scored)
    attempts = sum(int(r["rate"].split("/")[1]) for r in scored)
    control = next((r for r in rows if "rate" in r and r["task"].startswith("control")), None)
    if control and int(control["rate"].split("/")[0]):
        problems.append("the negative control PASSED: this harness is not scoring the test")
    print(f"  {len(graded)} graded tasks: {total}/{attempts} runs passed "
          f"({100 * total / attempts if attempts else 0:.0f}%)")
    if control:
        print(f"  negative control: {control['rate']} passes (must be 0)")
    for p in problems:
        print("  -", p)
    if args.report:
        args.report.write_text(json.dumps({"shim": SHIM, "runs": args.runs, "rows": rows,
                                           "problems": problems}, indent=1), encoding="utf-8")
        print(f"  report: {args.report}")
    return 1 if problems else 0


if __name__ == "__main__":
    import urllib.error
    sys.exit(main())
