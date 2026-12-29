#!/usr/bin/env python3
"""What a turn's prompt costs, in this model's own tokens, broken into its parts.

Decoding is measured here (`effort/bench.py`) and the path around the model is gated
(`make check`), and neither says anything about the prompt every turn pays before either
of them starts. This asks the router to render the real thing and count it:

    make prompt-cost                 every declared surface of the default profile
    make prompt-cost SURFACE=cli     one of them, with the per-tool table

Two endpoints of the pinned llama.cpp do the work, so the numbers are the model's own
tokenizer and the model's own chat template rather than an estimate: `/apply-template`
renders messages plus tool schemas exactly as a request would, and `/tokenize` counts the
result. Every component is measured by **subtraction against the same baseline** -- render
with it and without it, one variable at a time -- because the template is free to lay a
part out differently depending on what else is there.

What this does NOT measure: the rest of Hermes' system prompt (its own instructions, the
memory block, the session preamble). Building that needs a live agent; what is here is the
part this repo decides -- its tools, its skills, its SOUL.

**Known disagreement, 2026-12-29.** This probe and `scripts/check.py`'s resolve different
tool sets in the same environment: on `cli` this one sees 45 requested / 38 in the
definitions where check sees 46 / 42, the four missing including `web_search` and
`web_extract`. Sourcing the profile's `.env` (which the make target now does) did not close
it and the cause is not yet found, so **treat the token figure as a lower bound** and take
check's count as the authoritative one until this is resolved.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.environ.get("TRISMEGISTOS_PRESET") or "orchestrator"
ROUTER = (os.environ.get("LLAMA_URL") or "http://127.0.0.1:8088").rstrip("/")
BASELINE = [{"role": "user", "content": "hi"}]

# Hermes' own resolution, in its venv: which toolsets a surface gets, and the real tool
# definitions those expand to -- the JSON a request would carry, not a re-reading of a key.
_PROBE = """
import json, sys
from hermes_cli.config import load_config
from hermes_cli.plugins import discover_plugins
from tools.toolsets import _get_platform_tools
from tools.schemas import get_tool_definitions
discover_plugins(force=True)
config = load_config() or {}
disabled = ((config.get("agent") or {}).get("disabled_toolsets")) or None
surfaces = sorted({"cli", "local"} | set((config.get("platform_toolsets") or {})))
out = {}
for surface in surfaces:
    enabled = sorted(_get_platform_tools(config, surface, include_default_mcp_servers=True))
    defs = get_tool_definitions(enabled, disabled, quiet_mode=True) or []
    out[surface] = {"toolsets": enabled, "defs": defs}
json.dump(out, sys.stdout)
"""


def _post(path: str, body: dict) -> dict:
    req = urllib.request.Request(f"{ROUTER}{path}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def tokens(messages: list, tools: list | None = None) -> int:
    """Render with the model's chat template, then count with its tokenizer."""
    body = {"model": MODEL, "messages": messages}
    if tools:
        body["tools"] = tools
    prompt = _post("/apply-template", body)["prompt"]
    return len(_post("/tokenize", {"model": MODEL, "content": prompt})["tokens"])


def session(python: str) -> dict:
    """The probe inherits this process's environment, keys included.

    That matters more than it looks: a tool's availability can depend on a credential, so a
    probe without the profile's .env drops web_search and web_extract from the definitions
    and under-reports the prompt. `make prompt-cost` sources it; a hand-run of this script
    should too.
    """
    env = dict(os.environ)
    env.setdefault("HERMES_HOME", str(Path.home() / ".hermes"))
    proc = subprocess.run([python, "-c", _PROBE], capture_output=True, text=True,
                          timeout=300, env=env)
    if proc.returncode != 0:
        sys.exit(f"the session probe failed:\n{proc.stderr[-800:]}")
    return json.loads(proc.stdout)


def skill_index() -> str:
    """What the agent is given about its skills: one name and description per skill."""
    import yaml
    lines = []
    for path in sorted(ROOT.joinpath("skills").glob("*/SKILL.md")):
        front = yaml.safe_load(path.read_text().split("---")[1]) or {}
        lines.append(f"- {front.get('name', path.parent.name)}: {front.get('description', '')}")
    return "\n".join(lines)


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--python", default=sys.executable, help="the Hermes venv's python")
    ap.add_argument("--surface", default=os.environ.get("SURFACE") or "",
                    help="one surface, with its per-tool table")
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args(argv)

    base = tokens(BASELINE)
    soul = ROOT / "profile" / "SOUL.md"
    parts = {
        "skill index": tokens([{"role": "system", "content": skill_index()}] + BASELINE) - base,
        "SOUL.md": (tokens([{"role": "system", "content": soul.read_text()}] + BASELINE) - base
                    if soul.exists() else 0),
    }
    surfaces = session(args.python)
    report = {"model": MODEL, "baseline_tokens": base, "parts": parts, "surfaces": {}}

    print(f"  baseline (one 'hi', no tools, no system): {base} tokens")
    for name, cost in parts.items():
        print(f"  {name:<28} {cost:>7} tokens")
    print()
    for surface, resolved in surfaces.items():
        if args.surface and surface != args.surface:
            continue
        defs = resolved["defs"]
        total = tokens(BASELINE, defs) - base if defs else 0
        report["surfaces"][surface] = {"tools": len(defs), "schema_tokens": total,
                                       "toolsets": resolved["toolsets"]}
        share = ""
        whole = total + sum(parts.values()) + base
        if whole:
            share = f"  ({100 * total / whole:.0f}% of what this repo puts in front of a turn)"
        print(f"  {surface:<10} {len(defs):>3} tools  {total:>7} tokens of schema{share}")
        if args.surface:
            per = []
            for one in defs:
                cost = tokens(BASELINE, [one]) - base
                per.append((cost, (one.get("function") or {}).get("name") or "?"))
            report["surfaces"][surface]["per_tool"] = [{"tool": n, "tokens": c} for c, n in per]
            print()
            for cost, tool in sorted(per, reverse=True):
                print(f"    {cost:>5}  {tool}")
    if args.report:
        args.report.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(f"\n  report: {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
