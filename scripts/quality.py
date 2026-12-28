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

#: (name, prompt, hidden test). The test never reaches the model.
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
    # The negative control: correct code cannot pass this. If it ever reports a pass, the
    # harness is not running the test it thinks it is.
    ("control-must-fail", "Write `two()` returning the integer 2.",
     """
assert two() == 3, "the negative control passed, which means this harness is not scoring the test"
"""),
]

CODE = re.compile(r"```(?:python)?\s*\n(.*?)```", re.S)


def ask(prompt: str, timeout: float) -> tuple[str, float]:
    body = {"model": "orchestrator", "max_tokens": 1600, "temperature": 1.0,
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
    ap.add_argument("--task", default=os.environ.get("TASK") or "")
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args(argv)

    tasks = [t for t in TASKS if not args.task or t[0] == args.task]
    rows, problems = [], []
    print(f"  {SHIM}, {len(tasks)} task(s) x {args.runs} run(s), scored in {IMAGE}\n")
    for name, prompt, test in tasks:
        passes = 0
        for run in range(1, args.runs + 1):
            try:
                answer, seconds = ask(prompt, args.timeout)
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
