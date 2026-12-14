"""What buddy can actually see of the journal, and how fresh it is.

Run by `make diurnus-check`. The age line is the point: everything below it
would print identically from a snapshot three days old.

    docker compose exec -e PYTHONPATH=/etc/buddy/plugins hermes python -m diurnus.check
"""
from __future__ import annotations

import json
import sys

from . import config, snapshot, tools


def main() -> int:
    print(f"snapshot  {config.SNAPSHOT}")
    print(f"queue     {config.QUEUE} ({'zapisywalna' if _writable() else 'NIEZAPISYWALNA'})")
    snap = snapshot.load()

    if snap.problem is not None:
        print("state     NOT USABLE")
        print(f"          {snap.problem}")
        return 1

    print(f"age       {snap.age_minutes:.1f} min (stale after {config.STALE_AFTER_MINUTES})")
    print(f"today     {snap.today} — {len(snap.place('today'))} pozycji, "
          f"backlog {len(snap.place('backlog'))}, minione {len(snap.place('past'))}")

    today = json.loads(tools.diurnus_today({}))
    print(f"\n{today['day']['weekday']}, {today['day']['date_spoken']} — {today['counts']}")
    for item in today["items"]:
        when = item.get("time") or "     "
        steps = item.get("steps") or []
        left = f"  ({sum(1 for s in steps if not s['done'])}/{len(steps)} kroków)" if steps else ""
        print(f"  {when:>5}  {item['marker']:13s} {item['spoken']}{left}")

    back = json.loads(tools.diurnus_backlog({"limit": 5}))
    print(f"\nbacklog — najbliższe {len(back['items'])} z {back['count']}")
    for item in back["items"]:
        print(f"  {item.get('due', '          '):10s}  {item['spoken']}"
              f"{'  ' + item['repeat'] if item.get('repeat') else ''}")
    return 0


def _writable() -> bool:
    try:
        config.QUEUE.mkdir(parents=True, exist_ok=True)
        probe = config.QUEUE / ".check"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


if __name__ == "__main__":
    sys.exit(main())
