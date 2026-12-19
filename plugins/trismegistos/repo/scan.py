"""Finding repositories under the roots, and matching a typed query against them."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, NamedTuple, Optional


class Repo(NamedTuple):
    org: str
    name: str
    path: str

    @property
    def label(self) -> str:
        return f"{self.org}/{self.name}"


def _dirs(parent: str) -> List[str]:
    try:
        return sorted(e.name for e in os.scandir(parent)
                      if e.is_dir(follow_symlinks=False) and not e.name.startswith("."))
    except OSError:
        return []


def scan(roots: Iterable[str]) -> List[Repo]:
    """Every ``<root>/<org>/<repo>`` holding a ``.git`` (a directory, or a file for a worktree).

    Two levels, exactly: a repository nested deeper belongs to the one above it, and dot
    folders (``.scratch``, ``.git``) are never an organisation or a repo.
    """
    found: List[Repo] = []
    for root in roots:
        root = os.path.realpath(os.path.expanduser(str(root)))
        for org in _dirs(root):
            for name in _dirs(os.path.join(root, org)):
                path = os.path.join(root, org, name)
                if os.path.exists(os.path.join(path, ".git")):
                    found.append(Repo(org, name, path))
    return found


def match(repos: List[Repo], query: str) -> List[Repo]:
    """Repos whose ``org/name`` contains every word of *query* (case-blind, ``/`` splits too).

    An exact ``org/name``, or failing that an exact repo name, wins outright, so
    ``api`` finds ``acme/api`` even when ``acme/api-gateway`` also contains it.
    """
    words = [w for w in query.lower().replace("/", " ").split() if w]
    if not words:
        return list(repos)
    exact = query.strip().strip("/").lower()
    for pick in (lambda r: r.label.lower() == exact, lambda r: r.name.lower() == exact):
        hit = [r for r in repos if pick(r)]
        if len(hit) == 1:
            return hit
    return [r for r in repos if all(w in r.label.lower() for w in words)]


def inside(path: str, roots: Iterable[str]) -> bool:
    real = os.path.realpath(path)
    for root in roots:
        root = os.path.realpath(os.path.expanduser(str(root)))
        if real == root or real.startswith(root.rstrip(os.sep) + os.sep):
            return True
    return False
