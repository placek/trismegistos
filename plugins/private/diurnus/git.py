"""The journal is a git repository, and this is the only place that knows it.

Three facts shape everything here.

**The key is Paweł's and lives in his gpg-agent** (`enable-ssh-support`), not in a file this
process could read. A `--user` systemd unit inherits no agent socket, so the gateway's drop-in
carries `SSH_AUTH_SOCK=%t/gnupg/S.gpg-agent.ssh` -- the same line the deleted
`buddy-diurnus.service` carried, for the same reason, after it spent weeks failing silently
without it. That socket is why this plugin can pull at all, and it is also the honest cost of
the design: while it is set, the gateway process can reach every repository that key can.

**A pull that fails is not an error, it is a fact to report.** The journal is a checkout on
this host; a slightly old local state answers far better than a refusal, which is what the
agent used to say all day. Every function here returns a reason instead of raising, and the
tools put that reason in their payload where a person can see it -- the failure mode this
replaces was a timer logging "pull nie wyszedł" to the journald nobody reads.

**Nothing is autostashed.** `git pull --rebase` refuses on a dirty tree, and that refusal is
information: this plugin's own writes commit immediately, so an uncommitted change is somebody
else's work in progress. Stashing it would hide a half-finished edit from the person making it.
"""
from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import config

logger = logging.getLogger(__name__)

#: Long enough for a fetch over a slow link, short enough that a tool call does not hit
#: Hermes' own 420 s deadline with a hung network. A pull of this repository is a few KiB.
TIMEOUT_S = 30.0


def _run(args: Sequence[str], repo: Optional[Path] = None,
         timeout: float = TIMEOUT_S) -> Tuple[int, str]:
    """`git -C <repo> …`, with the output folded into one string. Never raises."""
    env = dict(os.environ)
    # No interactive prompt, ever. Without this a missing key turns a tool call into a
    # process waiting for a passphrase nobody will type, and the turn dies on a timeout
    # instead of saying "the key is not reachable".
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new")
    try:
        done = subprocess.run(["git", "-C", str(repo or config.REPO), *args],
                              capture_output=True, text=True, timeout=timeout, env=env)
    except FileNotFoundError:
        return 127, "nie ma polecenia git"
    except subprocess.TimeoutExpired:
        return 124, f"git {args[0]} nie odpowiedział w {timeout:.0f} s"
    except OSError as exc:
        return 1, str(exc)
    return done.returncode, (done.stdout + done.stderr).strip()


def head(repo: Optional[Path] = None) -> str:
    code, out = _run(["log", "-1", "--format=%h %ad %s", "--date=short"], repo)
    return out if code == 0 else ""


def dirty(repo: Optional[Path] = None) -> List[str]:
    """Paths with uncommitted changes, as `git status --porcelain` names them."""
    code, out = _run(["status", "--porcelain"], repo)
    return [line[3:] for line in out.splitlines() if line.strip()] if code == 0 else []


def pull(repo: Optional[Path] = None) -> Tuple[bool, str]:
    """Bring the checkout up to date. ``(True, "")`` or ``(False, reason)``.

    `--rebase` because the app pushes from a phone and this host appends locally; a merge
    commit per note would make the history unreadable within a week. A rebase that conflicts
    is NOT resolved here -- it is aborted and reported, because a half-rebased working tree is
    a state no tool should hand to the next call. Paweł resolves it; we restore and say so.
    """
    if dirty(repo):
        return False, ("w repozytorium są niezacommitowane zmiany, więc pull przez rebase by "
                       "odmówił — zostawiam je w spokoju")
    code, out = _run(["pull", "--rebase", "--quiet"], repo)
    if code == 0:
        return True, ""
    _run(["rebase", "--abort"], repo)
    reason = _reason(out)
    logger.warning("diurnus: pull nie wyszedł: %s", reason)
    return False, reason


def commit_push(message: str, paths: Sequence[str],
                repo: Optional[Path] = None) -> Dict[str, object]:
    """Commit the named paths and push. Reports each half separately.

    Both halves matter to the caller and they fail for different reasons: a commit that did
    not happen means the entry is only in the working tree (and will block the next pull), a
    push that did not happen means the entry exists here and the phone cannot see it yet.
    """
    code, out = _run(["add", "--", *paths], repo)
    if code != 0:
        return {"committed": False, "pushed": False, "reason": _reason(out)}
    code, out = _run(["commit", "-m", message, "--", *paths], repo)
    if code != 0:
        return {"committed": False, "pushed": False, "reason": _reason(out)}
    code, out = _run(["push", "--quiet"], repo, timeout=TIMEOUT_S * 2)
    if code != 0:
        return {"committed": True, "pushed": False, "reason": _reason(out)}
    return {"committed": True, "pushed": True, "reason": ""}


def _reason(output: str) -> str:
    """The one line of git's complaint worth repeating.

    Git says the useful thing last and the useless thing first ("hint: …", "error: could not
    …"), and the whole of it in a tool payload is six lines of noise around one fact.
    """
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    for line in lines:
        if "Permission denied" in line or "Could not read from remote" in line:
            return ("zdalne repozytorium odmówiło — klucz SSH nie jest osiągalny z tego "
                    "procesu (SSH_AUTH_SOCK w unicie gatewaya)")
        if "Could not resolve host" in line or "Network is unreachable" in line:
            return "nie ma połączenia z siecią"
        if "CONFLICT" in line or "conflict" in line:
            return "rebase trafił na konflikt — przerwałem go i zostawiłem stan sprzed pulla"
    return lines[-1] if lines else "git nic nie powiedział"
