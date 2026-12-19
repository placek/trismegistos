---
title: The terminal runs on the host
type: decision
status: superseded
superseded_by: 0005-the-sandbox-with-named-exceptions.md
updated: 2026-12-14
tags: [sandbox, terminal, skills]
---

# 0004 The terminal runs on the host

> **Superseded by [0005](0005-the-sandbox-with-named-exceptions.md).** The three problems
> below are real and were measured; the conclusion drawn from them was not. Each one was a
> missing mount, not a reason to drop the boundary: keys the container could not reach,
> a home it could not read, a service it could not call. 0005 names seven exceptions,
> refuses the eighth (`docker.sock`), and the sandbox came back usable. Read this file for
> what was wrong with the narrow mount list -- not for the verdict.

`terminal.backend` is `local`: every `terminal()` call runs in this user's own session,
with this user's reach. The `trismegistos-sandbox:local` image and the `docker_*` keys
stay in place, unused, as the way back.

## Context

The container backend was the original choice and it worked as designed. What it is
designed to do is show the agent exactly one tree — `docker_volumes` is a single
`/srv/data/projects:/srv/data/projects` — and that turned out to be the problem rather
than the point:

- **Everything outside the mount was simply absent.** `$HERMES_HOME`, `~/.config`, the
  nix store paths a build needs, a checkout kept anywhere else. Not refused with an
  error — absent, which reads as "the file does not exist" and costs a round of
  confusion each time.
- **The wrapper clamped the working directory to the mount.** `bin/trismegistos.in`
  rewrote any launch directory outside `/srv/data/projects` to the root itself, because
  an unmounted path would have landed the container in `/root`. Launch a session
  anywhere else and it started somewhere you did not ask for and could not see what you
  launched it from.
- **Two worlds to keep in step.** Tooling had to exist on the host for the Makefile and
  in the image for the agent, at the same version — `scripts/check.py` carries a
  graft-version check for exactly this. Each addition was two installs and a rebuild.

Against that, what the isolation actually bought here is thin: the agent runs as the host
user inside the container (`docker_run_as_host_user: true`) on a read-write bind mount of
the whole projects tree, with the network on. It could already rewrite every checkout on
the machine. The boundary stopped `rm -rf ~`, not the realistic damage.

## Decision

`terminal.backend: local`. The `docker_image`, `docker_volumes` and the other `docker_*`
keys are kept and labelled inert, so a flip back is one key rather than an archaeology
session, and `make test` keeps the mount in step with both plugins' `workdir_roots`.

The wrapper hands over `pwd -P` unclamped; `terminal.cwd` stays absent so that value
wins. `make check` reads the configured backend and probes for `ruff`, `pyright` and
`gitleaks` where `terminal()` actually runs.

## Alternatives considered

- **Widen `docker_volumes`** to mount `$HERMES_HOME`, the nix store and the home
  directory: each new mount is another path that has to spell identically on both sides,
  and a sandbox that mounts everything is not a sandbox — it is the host backend with
  extra failure modes.
- **Keep the sandbox and fix the clamp** so a launch outside the tree refuses loudly
  instead of silently relocating. Honest, and it addresses the smallest of the three
  problems: the directory would be right and its contents still missing.
- **Delete the image and the `docker_*` keys** now that nothing runs there. Refused: the
  `headless` skill has no other home, and keeping the keys costs a comment while
  deleting them costs the way back.
- **A second, wider image** for the sessions that need the host: two images to keep in
  step instead of one, for a boundary already established as thin.

## Consequences

- **The agent's shell is this user's shell.** No boundary between a `terminal()` call and
  anything this user can reach: `~/.ssh`, `~/.config`, the home-manager config, the other
  Hermes install under `/usr/local`. Prompt injection through a fetched page or a
  dependency now reaches all of it. This is the cost, taken deliberately.
- **ruff, pyright and gitleaks have to exist on the host**, and on this machine the login
  environment is home-manager's, so that is where they are declared — a nix shell this
  repo happens to be in does not reach a gateway started from the menu. `make check`
  fails when they are missing, because without them the agent cannot say its own work is
  wrong (see `verify`).
- **The `headless` skill is blocked on a choice**, not just on its install ticket: host
  browser, or `backend: docker` back for those runs. Recorded in the skill.
- **Decision 0002 keeps its answer and loses two of its reasons.** The scratch root is no
  longer justified by the mount or by the container's `noexec` `/tmp`; what justifies it
  now is being above every checkout and having a sweep. Amended there.
- **`$HERMES_HOME` is reachable from a terminal.** Convenient, and a new way to detach
  the profile by hand — `make check` already fails on a detached `config.yaml`.
