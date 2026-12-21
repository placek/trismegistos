---
type: runbook
status: current
updated: 2026-12-21
---

# The sandbox

The agent's terminal, file and search tools run inside a docker container,
not on the host. The decisions behind the layout are in
[../decisions/0005-the-sandbox-with-named-exceptions.md](../decisions/0005-the-sandbox-with-named-exceptions.md).

## What the agent sees

- Its working directory and `$HOME` are container-local; probe them with
  `whoami && pwd` rather than assuming.
- Host-only resources are **not** visible: systemd units, the running
  agent's home, host processes. Anything host-side goes through the
  Makefile targets from a host shell.

## The named exceptions

Three host paths were the first named exceptions (decision 0005); the container now carries
more: the projects tree, the private extract root, read-only Downloads and Documents, the git
config, the gpg-agent and ssh-agent sockets, and an empty directory over the journal. The
authoritative list is `docker_volumes` in `profile/config.yaml`. The first three, and why:

| mount | what it buys |
|---|---|
| `/tmp` (writable) | scratch space for scripts and extracts — but see the `noexec` note below |
| the per-user runtime dir | sockets and per-user runtime state the tools expect |
| the systemd private dir | talking to the host's systemd where a target requires it |

## Entering a project's own environment

The container is built in two layers. `sandbox/base.Dockerfile` carries nix, direnv
and a pinned nixpkgs tree; `sandbox/Dockerfile` is the toolbox on top of it. They are
separate images so a checker bump does not rebuild ~1 GB of nix:

| image | built by | stamped on | holds |
|---|---|---|---|
| `trismegistos-sandbox-base:local` | `make sandbox-base` | `sandbox/nixpkgs.rev` | nix, direnv, `/opt/nixpkgs` |
| `trismegistos-sandbox:local` | `make sandbox` | `GRAFT_VERSION` + the Dockerfile | gh, ripgrep, uv, ruff, pyright, gitleaks, graft |

This is what makes the `setup` skill executable rather than readable: a project
declares its tools in `shell.nix` and its entry in `.envrc`, and the agent can now run
both.

```sh
direnv allow                       # once per project, then a `cd` loads it
direnv exec . make check           # non-interactive: no hook runs, so name it
nix-shell --run 'make check'       # the same, where a project has no .envrc
```

`NIX_PATH` points at `/opt/nixpkgs`, unpacked at the revision in
`sandbox/nixpkgs.rev` — which is the revision the **host** resolves `<nixpkgs>` to. A
`shell.nix` therefore evaluates to the same packages in here as in the operator's own
direnv. Bump the pin by writing a new revision into that file and running
`make sandbox-base`; the stamp carries the revision, so nothing else rebuilds.

## Traps

- **The direnv hook is interactive-only.** `/etc/bash.bashrc` loads it, which bash
  reads for interactive shells and not for `bash -c`. A command issued without a
  prompt gets the host PATH, not the project's — hence `direnv exec .` above. A
  "command not found" for a tool `shell.nix` clearly lists is almost always this.
- **The first `use nix` in a fresh container takes minutes**, substituting a whole
  shell closure from cache.nixos.org over the host network. `DIRENV_WARN_TIMEOUT=1h`
  stops direnv calling that a slow `.envrc` on every prompt. The store persists for
  the life of the container (`docker_persist_across_processes`), so it is a once-per
  -container cost, not once per session.
- **nix builds in-process, not in its own sandbox.** `sandbox = false` in
  `/etc/nix/nix.conf`, because nix's build sandbox needs `CLONE_NEWUSER` and this
  container does not have it. Substituted binaries are unaffected; a derivation that
  builds locally is less isolated than it would be on the host.

- **`/tmp` is `noexec`.** A venv or script created there cannot be
  executed. Put working venvs and harnesses under the scratch root
  (`skills/scratch`, `/srv/data/projects/.scratch/<session>/`), which is executable and swept
  after the session; a venv a project keeps for good is `.venv` inside it, gitignored.
- **`patch` refuses `profile/config.yaml`** — it is the live config (a
  symlink to the running home); edit it through the terminal with anchors,
  never through a file-writing tool's guard.
- **No git identity in the sandbox.** Before committing, set the repo-local
  `user.name` / `user.email`.

## Testing from the sandbox

`make test` does not work inside the container (uv cannot spawn pytest
there). Use:

```sh
uv run --no-project --quiet --with pytest --with pyyaml python -m pytest -q tests
```

Known environmental failures on this box: 25 (PermissionError on scripts in
`/tmp` — `tests/test_escalate.py`, `tests/test_graft.py`). Compare against
that baseline, not against zero.
