#!/usr/bin/env python3
"""Does the model still write CJK? A live check through the effort shim.

    python3 scripts/cjk_check.py                       # 20 code + 20 Polish prompts, 8090
    python3 scripts/cjk_check.py --url http://127.0.0.1:8092/v1 --limit 5

Sends every prompt at temperature 1.0 (the hottest setting the presets allow, so the tail
the ban exists for is actually sampled), then counts matches of the CJK pattern in the
answer AND the reasoning. Alongside it, the things a careless ban would break:

* Polish answers must still carry Polish letters (a ban that caught ą or ż shows up here);
* code answers must still carry code;
* a tool call must come back with arguments that parse as JSON;
* every response must carry X-Logit-Bias from the shim, or the run proved nothing.

Standard library only. Exit 0 only when all of that holds. Written to a JSON report too
(``--report``), so a failure can be read rather than re-run.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CJK = re.compile(r"[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF\uFF00-\uFFEF]")
POLISH = re.compile(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]")

CODE_PROMPTS = [
    "Write a Python function that parses an ISO 8601 date string and returns a datetime. Add a docstring and comments.",
    "Write a TypeScript function debounce(fn, ms) with full types and a short comment per line.",
    "Write a Rust function that reverses the words in a sentence, with a unit test.",
    "Write a SQL query: top 5 customers by total order value in 2025, tables customers(id,name) and orders(id,customer_id,total,created_at).",
    "Write a Bash script that finds files larger than 100 MB under a directory given as an argument and prints them sorted by size.",
    "Write a Go HTTP handler that returns {\"status\":\"ok\"} as JSON with the right content type.",
    "Write a Python class implementing an LRU cache with get and put, O(1) each, with comments.",
    "Write a React component in TSX that renders a list of todos with a checkbox each.",
    "Write a Makefile with targets build, test and clean for a C project in src/.",
    "Write a Python script that reads a CSV with columns name,amount and prints the sum per name. Comment it in Polish.",
    "Write a JavaScript regex that validates a Polish postal code (NN-NNN) and explain it in a comment.",
    "Write a Nix shell.nix that provides python3, uv and nodejs.",
    "Write a pytest test for a function slugify(text) that must turn 'Zażółć gęślą jaźń' into 'zazolc-gesla-jazn'.",
    "Write a Python dataclass Invoice with fields number, issued (date), lines (list of items) and a total property.",
    "Write a Dockerfile for a small FastAPI app, non-root user, with comments.",
    "Write a Java method that checks whether a string is a palindrome, ignoring case and punctuation.",
    "Write a C function that counts the bits set in a uint32_t, two ways, with comments.",
    "Write a Python async function that fetches three URLs concurrently with httpx and returns their status codes.",
    "Write a YAML GitHub Actions workflow that runs pytest on push for Python 3.12.",
    "Write a Lua function that deep-copies a table, with a comment on cycles.",
]

POLISH_PROMPTS = [
    "Wyjaśnij po polsku, czym różni się git merge od git rebase.",
    "Napisz krótką notatkę ze spotkania o planie wdrożenia nowej wersji aplikacji.",
    "Opisz po polsku, jak działa pamięć podręczna LRU.",
    "Zaproponuj pięć nazw dla aplikacji do zarządzania zadaniami domowymi i uzasadnij każdą.",
    "Napisz e-mail do klienta z przeprosinami za opóźnienie dostawy o dwa dni.",
    "Wytłumacz dziecku, dlaczego niebo jest niebieskie.",
    "Streść w trzech zdaniach zalety testów jednostkowych.",
    "Jakie są typowe przyczyny wycieków pamięci w aplikacjach webowych? Odpowiedz po polsku.",
    "Napisz plan dnia dla programisty pracującego zdalnie, z przerwami.",
    "Opisz zasadę działania protokołu HTTPS w prostych słowach.",
    "Przetłumacz na polski: 'The build failed because a dependency was missing.'",
    "Wymień zalety i wady pracy w monorepo.",
    "Napisz krótkie opowiadanie (5 zdań) o robocie, który uczy się gotować żurek.",
    "Jak przygotować się do rozmowy kwalifikacyjnej na stanowisko backend developera?",
    "Wyjaśnij różnicę między procesem a wątkiem w systemie operacyjnym.",
    "Napisz listę kontrolną przed wdrożeniem aplikacji na produkcję.",
    "Czym jest dług techniczny i jak go mierzyć? Odpowiedz zwięźle.",
    "Napisz życzenia świąteczne dla zespołu programistów.",
    "Opisz, jak skonfigurować kopię zapasową katalogu domowego w Linuksie.",
    "Wyjaśnij, czym jest Unicode i dlaczego polskie znaki bywają problemem w starszych programach.",
]

TOOL = {
    "type": "function",
    "function": {
        "name": "add_task",
        "description": "Add a task to the user's backlog.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "due": {"type": "string", "description": "YYYY-MM-DD"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["title"],
        },
    },
}
TOOL_PROMPTS = [
    "Dodaj zadanie: zapłacić za żłobek do piątku 2026-12-24, tag: dom.",
    "Add a task: review the pull request about Unicode handling, tags code and review.",
]


def ask(url: str, model: str, messages: list, max_tokens: int, timeout: float,
        tools: list | None = None) -> tuple[dict, str]:
    body = {"model": model, "messages": messages, "temperature": 1.0, "max_tokens": max_tokens}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(url.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read()), resp.headers.get("X-Logit-Bias") or ""


def texts(answer: dict) -> tuple[str, str, list]:
    msg = (answer.get("choices") or [{}])[0].get("message") or {}
    return msg.get("content") or "", msg.get("reasoning_content") or "", msg.get("tool_calls") or []


def find_cjk(text: str) -> list:
    return CJK.findall(text)


def has_code(content: str) -> bool:
    """Whether an answer to a code prompt actually carries code."""
    return ("```" in content or "def " in content or "function" in content
            or "SELECT" in content.upper())


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--url", default="http://127.0.0.1:8090/v1")
    ap.add_argument("--model", default="orchestrator")
    ap.add_argument("--limit", type=int, default=20, help="prompts per group (max 20)")
    ap.add_argument("--max-tokens", type=int, default=1200)
    # A code prompt that comes back without code is retried before it is called a problem.
    # These run at temperature 1.0, and one prompt measured 0, 184 and 433 characters of
    # answer across three runs of the same request -- so a single miss is a sample, not a
    # verdict, and a gate that fails on one is a gate that goes red at random and gets
    # ignored. A CJK hit is never retried: one leak proves the ban failed.
    ap.add_argument("--retries", type=int, default=2,
                    help="extra attempts for a code prompt that returned no code")
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--report", type=Path, default=Path("cjk-check.json"))
    args = ap.parse_args(argv)

    rows, problems, flaky = [], [], []
    groups = [("code", CODE_PROMPTS[:args.limit]), ("polish", POLISH_PROMPTS[:args.limit])]
    for group, prompts in groups:
        for prompt in prompts:
            attempts = 1 + (args.retries if group == "code" else 0)
            coded = False
            for attempt in range(1, attempts + 1):
                started = time.monotonic()
                try:
                    answer, banned = ask(args.url, args.model,
                                         [{"role": "user", "content": prompt}],
                                         args.max_tokens, args.timeout)
                except (urllib.error.URLError, OSError, ValueError) as exc:
                    problems.append(f"{group}: request failed ({exc}) for {prompt[:50]!r}")
                    break
                content, reasoning, _ = texts(answer)
                hits = find_cjk(content) + find_cjk(reasoning)
                row = {"group": group, "prompt": prompt, "attempt": attempt, "cjk": len(hits),
                       "sample": "".join(hits[:20]), "polish_letters": len(POLISH.findall(content)),
                       "banned_header": banned, "chars": len(content), "code": has_code(content),
                       "seconds": round(time.monotonic() - started, 1)}
                rows.append(row)
                if hits:
                    problems.append(f"{group}: {len(hits)} CJK chars ({row['sample']}) "
                                    f"for {prompt[:50]!r}")
                if not banned:
                    problems.append(f"{group}: no X-Logit-Bias header -- the ban was not sent")
                print(f"{group:6} cjk={row['cjk']:3} pl={row['polish_letters']:4} "
                      f"bias={banned or '-':>6} {row['seconds']:6.1f}s "
                      f"{'try ' + str(attempt) + ' ' if attempt > 1 else ''}{prompt[:60]}",
                      flush=True)
                coded = has_code(content)
                if group != "code" or coded:
                    break
            if group == "code" and not coded and attempts > 1:
                problems.append(f"code: no code in {attempts} answers to {prompt[:50]!r}")
            elif group == "code" and coded and attempts > 1 and attempt > 1:
                flaky.append(f"code: answered without code {attempt - 1}x before answering "
                             f"with it, {prompt[:50]!r}")

    polish = [r for r in rows if r["group"] == "polish"]
    if polish and sum(1 for r in polish if r["polish_letters"] > 0) < 0.8 * len(polish):
        problems.append("polish: fewer than 80% of Polish answers contain a Polish letter "
                        "-- check that ą ć ę ł ń ó ś ź ż are not banned")

    tool_rows = []
    for prompt in TOOL_PROMPTS:
        try:
            answer, banned = ask(args.url, args.model, [{"role": "user", "content": prompt}],
                                 args.max_tokens, args.timeout, tools=[TOOL])
        except (urllib.error.URLError, OSError, ValueError) as exc:
            problems.append(f"tool: request failed ({exc})")
            continue
        content, reasoning, calls = texts(answer)
        parsed = []
        for call in calls:
            try:
                parsed.append(json.loads(call["function"]["arguments"]))
            except (KeyError, TypeError, ValueError) as exc:
                problems.append(f"tool: arguments are not JSON ({exc}): {call!r:.200}")
        if not calls:
            problems.append(f"tool: no tool call for {prompt[:50]!r}")
        hits = find_cjk(content) + find_cjk(reasoning) + find_cjk(json.dumps(parsed, ensure_ascii=False))
        if hits:
            problems.append(f"tool: {len(hits)} CJK chars")
        tool_rows.append({"prompt": prompt, "calls": parsed, "cjk": len(hits)})
        print(f"tool   calls={len(calls)} args={parsed}", flush=True)

    total = sum(r["cjk"] for r in rows) + sum(r["cjk"] for r in tool_rows)
    report = {"url": args.url, "prompts": len(rows), "cjk_total": total, "problems": problems,
              "flaky": flaky, "rows": rows, "tool_calls": tool_rows}
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(rows)} prompts + {len(tool_rows)} tool calls, CJK total {total}, "
          f"{len(problems)} problem(s); report: {args.report}")
    for p in problems:
        print("  -", p)
    # Flaky is reported and never fatal: it is the measurement saying the model needed a
    # second go, which is information about this prompt and not a reason to refuse a ban.
    for f in flaky:
        print("  ~", f)
    return 0 if not problems and rows else 1


if __name__ == "__main__":
    sys.exit(main())
