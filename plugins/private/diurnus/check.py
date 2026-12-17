"""What the diurnus profile can actually see of the journal, and whether it can reach it.

Run by `make diurnus-check`, or directly:

    HERMES_HOME=… python -m diurnus.check

Three lines carry the whole diagnosis, and they are first on purpose: the checkout, whether a
pull works from THIS process, and whether the tree is clean. Everything below them would print
identically from a checkout that has not fetched since October — which is exactly how the
version this replaced failed, for weeks, while printing a perfectly plausible day.
"""
from __future__ import annotations

import json
import sys

from . import config, git, journal, tools


def main() -> int:
    print(f"repo      {config.REPO}")
    if not (config.REPO / ".git").exists():
        print("state     NOT USABLE")
        print(f"          {config.REPO} nie jest repozytorium git")
        return 1

    ok, reason = git.pull()
    print(f"pull      {'ok' if ok else 'NIE WYSZEDŁ — ' + reason}")
    print(f"head      {git.head() or '—'}")
    changed = git.dirty()
    print(f"dirty     {', '.join(changed) if changed else 'czysto'}")
    print(f"format    {'xit' if journal.is_xit() else 'INNY NIŻ XIT — ten plugin nie czyta'}")

    cats = journal.categories()
    print(f"kategorie {len(cats)}, w tym projekty: {', '.join(sorted(journal.projects())) or '—'}")

    today = json.loads(tools.diurnus_today({}))
    if "error" in today:
        print("state     NOT USABLE")
        print(f"          {today['error']}")
        return 1
    print(f"\n{today['day']['weekday']}, {today['day']['date_spoken']} — {today['counts']}")
    for item in today["items"]:
        when = item.get("time") or "     "
        steps = item.get("steps") or []
        left = f"  ({sum(1 for s in steps if not s['done'])}/{len(steps)} kroków)" if steps else ""
        print(f"  {when:>5}  {item['marker']:13s} {item['spoken']}{left}")
    for line in today.get("unread") or []:
        print(f"  nieczytelne: {line}")

    back = json.loads(tools.diurnus_backlog({"limit": 5}))
    print(f"\nbacklog — najbliższe {len(back['items'])} z {back['count']}")
    for item in back["items"]:
        print(f"  {item.get('due', '          '):10s}  {item['spoken']}"
              f"{'  ' + item['repeat'] if item.get('repeat') else ''}")
    for line in back.get("unread") or []:
        print(f"  nieczytelne: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
