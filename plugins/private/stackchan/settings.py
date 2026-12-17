"""Stack-chan settings: ``$HERMES_HOME/stackchan.yaml`` merged over the defaults below.

Outside Hermes' own config.yaml for the reason graft's, mail's and agenda's are: Hermes
migrates and validates that file, and this plugin should not depend on how it treats a key it
does not know.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict

from . import announcer, heard

DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    # Loopback, because the device does not dial this socket. buddy's bridge sits in front of
    # it and is the only client: the firmware's address is compiled in (config.h:14-15 -- no
    # NVS, no mDNS, so every change is a reflash), which is why the bridge keeps 8700 and the
    # turn queue lives there rather than here. Put `bind: 0.0.0.0` in stackchan.yaml to face
    # the LAN again.
    "bind": "127.0.0.1",
    # NOT 8700: the bridge owns that, and a platform reaching for it logged
    # "[Errno 98] Address already in use" on every reconnect backoff for days, silently --
    # the plugin loaded, the tools were all there, and nothing was listening.
    #
    # 8701 is the port buddy's containerised Hermes used to answer on, which the move frees
    # and which is the right one to inherit: this IS that brain's front door now. Not 8703 --
    # buddy's compose still declares a `local-llm` llama-server there behind a profile, and a
    # collision that only appears when somebody runs `make up-local-llm` is the worst kind.
    "port": 8701,
    # Shared secret in `X-Buddy-Token`. Empty disables the check, which is what buddy shipped;
    # on a LAN with an ESP32 that cannot do TLS it is a doorbell, not a lock.
    "token": "",
    # How many commands may wait for a device that has stopped polling. The oldest are dropped
    # first -- a robot coming back from an hour asleep wants the newest face, not the backlog.
    "queue_limit": 64,
    # Seconds the device may take to collect a finished reply before it is dropped. Past this
    # the answer is stale enough that speaking it would be confusing rather than late.
    "reply_ttl_s": 120,
    # How long a turn may hold the window before the next clip takes it over. This is a
    # wedge-breaker, not a deadline: nothing cancels the turn, and a turn that answers at 200 s
    # still answers. It exists because a turn ending without `send` or `send_voice` left the
    # window busy forever, and the robot deaf until the gateway restarted. 180 s matches the
    # request timeout buddy's bridge used for the same conversation.
    "turn_ttl_s": 180,
    # Longest clip the device may upload. 16 kHz mono 16-bit is 32 kB/s, so this is ~60s.
    "max_upload_bytes": 2_000_000,
    # The gate on an inbound clip: whether anything was actually said. The device records on
    # its own wake word, which fires on doors and coughs, and a turn on silence is a spoken
    # "nie słyszę" plus a line in the chat. Keys and reasoning live with the policy, in
    # heard.py.
    "gate": dict(heard.DEFAULTS),
    # `POST /announce`: when the stack may push a line at the speaker from outside a turn.
    # The keys and the reasoning behind each number live with the policy that reads them,
    # in announcer.py, so there is one place to change a limit and no copy to drift.
    "announce": dict(announcer.DEFAULTS),
}


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes"))).expanduser()


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in (over or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _safe_load(text: str) -> Any:
    try:
        from hermes_yaml import safe_load
    except ImportError:
        from yaml import safe_load
    return safe_load(text)


def load(path: Path | None = None) -> Dict[str, Any]:
    """Defaults, overridden by stackchan.yaml when it exists. Never raises on a missing file."""
    path = path or Path(os.environ.get("TRISMEGISTOS_STACKCHAN_CONFIG",
                                       str(hermes_home() / "stackchan.yaml")))
    if not path.is_file():
        return copy.deepcopy(DEFAULTS)
    with path.open(encoding="utf-8") as fh:
        data = _safe_load(fh.read()) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return _merge(DEFAULTS, data)
