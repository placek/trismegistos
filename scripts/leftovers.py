"""Things an older install left behind, and nothing removes on its own.

`make check` proves the stack that IS installed is wired correctly. It says nothing about a
second copy of it sitting beside the first, which is a different failure: a stale wrapper
points at an interpreter that no longer exists, an orphan unit fails every five minutes in
the journal, a duplicated menu entry launches nothing. None of that breaks a check, and all
of it is confusing at exactly the moment somebody is already confused.

Every class here was found by hand on this machine, not imagined:
  - `hermes`, `hermes-acp`, `hermes-agent` in ~/.local/bin, from Hermes self-installing
  - `hermes.desktop` and `com.nousresearch.hermes.desktop` beside this repo's menu entry
  - `trismegistos-effort-none.service` surviving an uninstall that listed units by hand
  - `faster-whisper-base` in the HF cache, from before the model was pinned to `small`
  - a gateway from a deleted install still holding state.db

Read-only and never exits non-zero: this is advice, not a gate. `make check` is the gate.
"""
from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
PREFIX = Path(os.environ.get("PREFIX", HOME / ".local/share/trismegistos"))
STATE = Path(os.environ.get("STATE", HOME / ".local/state/trismegistos"))
BIN = HOME / ".local/bin"
UNITS = HOME / ".config/systemd/user"
MENU = HOME / ".local/share/applications"

#: Wrappers this repo owns. Anything else matching the agent is somebody else's install.
OURS = {"trismegistos", "heavy", "mail", "calendar", "buddy"}
#: Wrappers Hermes writes for itself when it is installed outside this repo's control.
HERMES_SELF = ("hermes", "hermes-acp", "hermes-agent")

findings: list[str] = []


def note(what: str, why: str, fix: str) -> None:
    findings.append(f"  {what}\n      {why}\n      fix: {fix}")


def check_wrappers() -> None:
    # Only when the install is GONE. `make install` recreates these three -- measured: they
    # reappeared at the minute it ran -- so flagging them unconditionally reports the
    # install's own work as debris, which is worse than saying nothing.
    if not PREFIX.exists():
        for name in HERMES_SELF:
            path = BIN / name
            if path.exists():
                note(f"{path}", "a wrapper Hermes self-installed, left behind by an "
                     "uninstall", f"rm {path}")
    for path in sorted(BIN.glob("*")):
        if not path.is_file() or path.name in OURS or path.name in HERMES_SELF:
            continue
        try:
            head = path.read_text(errors="replace")[:400]
        except OSError:
            continue
        if "trismegistos" in head and str(PREFIX) in head and not PREFIX.exists():
            note(f"{path}", "points into an install that is gone", f"rm {path}")


def check_units() -> None:
    if not UNITS.is_dir():
        return
    for unit in sorted(UNITS.glob("*.service")) + sorted(UNITS.glob("*.timer")):
        text = unit.read_text(errors="replace")
        exec_line = next((l for l in text.splitlines() if l.startswith("ExecStart=")), "")
        # The EXECUTABLE only, never paths inside it. `ExecStart=/bin/sh -c 'cd /x && ...'`
        # is a shell one-liner whose arguments are the unit's business, not ours; reading
        # them reported `/buddy` and `/dev/null;` as missing files on the first run of this.
        raw = exec_line[len("ExecStart="):].strip()
        try:
            argv = shlex.split(raw, posix=True) if raw else []
        except ValueError:
            # A unit whose quoting shlex will not parse is still a unit; take the first
            # whitespace-separated word rather than losing every other unit to its oddity.
            argv = raw.split()
        exe = next((a for a in argv if not a.startswith("-")), "").strip('"\'')
        if exe.startswith("/bin/sh") or exe.startswith("/usr/bin/env") or not exe.startswith("/"):
            continue
        if not Path(exe).exists():
            note(f"{unit.name}", f"ExecStart runs {exe}, which does not exist",
                 f"systemctl --user disable --now {unit.stem}; rm {unit}")


def check_menu() -> None:
    # Same guard as the wrappers: `make install` writes com.nousresearch.hermes.desktop
    # itself -- measured, it reappeared at the minute install ran -- so it is only debris
    # once the install it launches is gone.
    if PREFIX.exists():
        return
    for name in ("hermes.desktop", "com.nousresearch.hermes.desktop"):
        path = MENU / name
        if path.exists():
            note(f"{path}", "a launcher for an install that is gone", f"rm {path}")


def check_model_cache() -> None:
    """Whisper models the stack no longer names. The HF cache is shared with other
    projects, so only the Systran whisper entries are ours to judge."""
    hub = HOME / ".cache/huggingface/hub"
    if not hub.is_dir():
        return
    try:
        import yaml
        wanted = yaml.safe_load((Path(__file__).resolve().parents[1] / "profile/config.yaml")
                                .read_text())["stt"]["local"]["model"]
    except Exception:                                           # noqa: BLE001
        return
    for path in sorted(hub.glob("models--Systran--faster-whisper-*")):
        if path.name.endswith(f"-{wanted}"):
            continue
        size = sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) // (1 << 20)
        note(f"{path.name} ({size} MB)",
             f"a whisper model nothing names; the profiles use `{wanted}`", f"rm -rf {path}")


def check_stray_gateway() -> None:
    """A gateway from a deleted install keeps holding state.db, and every new session then
    refuses to open on 'a retired WAL generation'."""
    try:
        out = subprocess.run(["pgrep", "-af", "hermes_cli.main"], capture_output=True,
                             text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return
    for line in out.splitlines():
        pid, _, args = line.partition(" ")
        if "gateway" not in args:
            continue
        exe = args.split()[0]
        if not Path(exe).exists():
            note(f"pid {pid}", "a gateway whose interpreter has been deleted; it still holds "
                 f"{STATE}/home/state.db", f"kill {pid}")


def main() -> int:
    for check in (check_wrappers, check_units, check_menu, check_model_cache,
                  check_stray_gateway):
        try:
            check()
        except Exception as exc:                                # noqa: BLE001
            print(f"  (could not run {check.__name__}: {type(exc).__name__}: {exc})")
    if not findings:
        print("  nothing left over")
    else:
        print(f"  {len(findings)} thing(s) an older install left behind:\n")
        print("\n\n".join(findings))
        print("\n  None of these break the stack. They confuse the next person to look.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
