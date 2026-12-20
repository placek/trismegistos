---
type: runbook
status: current
updated: 2026-12-15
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

## Traps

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
