"""trismegistos announce: the three things worth saying out loud, and nothing else.

The robot on the desk answers questions. This plugin is the other direction -- the stack
telling the person something without being asked -- and the whole design question was which
somethings. Four, each with a different mechanism because each has a different thing that
knows the fact:

* **long work finished** (`work.py`) -- only the agent knows it is done, so it is a tool; only
  the harness can tell whether it was long, so the tool is refused below a measured floor.
* **a decision waiting** (`decisions.py`) -- Hermes already fires a hook at every point it
  blocks on a person, so nothing is asked of the model at all. Held twenty seconds and
  cancelled if answered, because a prompt you were already looking at is not news.
* **a Claude Code hand-off that stopped** (`runs.py`) -- nothing fires, ever: `claude_task`
  detaches and the outcome waits for `claude_status`. So this one is a watcher over the run
  records, in the gateway, which is the only process still alive when a run ends.
* **an answer to something the robot asked** (`cards.py`) -- the fourth, and the one that made
  a stricter isolation affordable. `buddy` has no mail, calendar or journal tools any more; it
  asks by card, and a card is answered minutes later in a session with no speaker attached. The
  watcher reads the finished card and says the worker's own summary out loud.

All four go out through one socket (`client.py`, `POST /announce` on the `buddy` platform) and
every refusal to actually speak -- cooldown, duplicate, a turn in flight -- is decided on the
robot's side, in `plugins/private/stackchan/announcer.py`. That split is the point: this plugin
knows what happened, that one knows whether the room can take a sentence right now.

Nothing here can break a turn. Every hook is an observer that swallows its own exceptions, the
tool answers rather than raises, and a robot that is unplugged is an ordinary answer from the
client rather than an error anybody upstream sees.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def register(ctx) -> None:
    from . import cards, client, decisions, runs, settings, work

    cfg = settings.load()
    if not cfg.get("enabled", True):
        logger.info("announce: switched off in announce.yaml; nothing registered")
        return

    speak = client.speaker(cfg)
    # The tool goes up whatever happens: it is the only one of the four the user can see in a
    # tool list, and a session that has it is a session that can say it finished.
    work.register(ctx, cfg, speak)
    decisions.register(ctx, cfg, speak)
    # Both return None outside the gateway: see `runs.is_gateway_process`.
    runs.register(ctx, cfg, speak)
    cards.register(ctx, cfg, speak)
