"""One decode per reasoning effort level, same prompt, against llama.cpp directly.

The shim is not in the path: this measures the model, not the proxy. Wall-clock is
reported beside the server's own figure because they answer different questions --
the server times its decode loop, the wall includes the prefill and the request.

    python effort/bench.py medium xhigh
    LLAMA=http://127.0.0.1:8088 MAX_TOKENS=512 python effort/bench.py low medium xhigh
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

LLAMA = os.environ.get("LLAMA", "http://127.0.0.1:8088").rstrip("/")
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "512"))
# One prompt for every level, so the level is the only thing that changes. Short
# enough that prefill is noise and long enough to need some reasoning.
PROMPT = ("Write a Python function that merges two sorted lists, "
          "then explain why it is O(n+m).")


def run(level: str) -> None:
    body = {
        "model": "orchestrator",
        "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": PROMPT}],
        "chat_template_kwargs": {"reasoning_effort": level},
    }
    req = urllib.request.Request(LLAMA + "/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"},
                                 method="POST")
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            payload = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        # A level the template rejects lands here: 500 with the Jinja raise_exception.
        detail = exc.read().decode()[:120].replace("\n", " ")
        print(f"  {level:8} HTTP {exc.code}  {detail}")
        return
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"  {level:8} unreachable: {exc}")
        return
    wall = time.monotonic() - started

    timings = payload.get("timings") or {}
    usage = payload.get("usage") or {}
    done = (payload.get("choices") or [{}])[0].get("finish_reason", "?")
    tokens = usage.get("completion_tokens")
    server = timings.get("predicted_per_second")
    parts = [f"  {level:8}"]
    parts.append(f"{tokens if tokens is not None else '?':>4} tok")
    if server:
        parts.append(f"{server:6.2f} tok/s decode")
    if tokens:
        parts.append(f"{tokens / wall:6.2f} tok/s wall")
    parts.append(f"{wall:6.1f} s total")
    # The path around the model: wall minus what the server says it spent on this request.
    # It is flat at ~0.05 s against llama.cpp and it is where a bad logit_bias shape hid
    # 4.5 s a turn for two days (docs/log/2026-12-25-the-shape-of-a-ban.md), so it is
    # printed on every line rather than reconstructed after the next surprise.
    spent = timings.get("prompt_ms")
    if spent is not None and timings.get("predicted_ms") is not None:
        outside = wall - (timings["prompt_ms"] + timings["predicted_ms"]) / 1000
        parts.append(f"{outside:5.2f} s outside")
    # "length" means max_tokens cut it off, so the levels are not comparable on
    # quality -- only the one that stopped on its own finished its reasoning.
    parts.append(f"finish={done}")
    print("  ".join(parts))


def main(argv: list[str]) -> int:
    levels = argv or ["medium", "xhigh"]
    print(f"  {LLAMA}, max_tokens={MAX_TOKENS}, one prompt, {len(levels)} levels")
    for level in levels:
        run(level)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
