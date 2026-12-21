---
type: log
status: done
updated: 2026-12-21
---

# 2026-12-21 — the sandbox learns to read a shell.nix

The `setup` skill has been the rule for how a project declares itself since it was
written: `shell.nix` for the tools, `.envrc` for entering them, the Makefile for every
action. The sandbox could read all three and run none of them.

## What changed

- `sandbox/base.Dockerfile` — new. nix 2.36.1 from the official image, direnv 2.37.1
  from the pinned nixpkgs, `/opt/nixpkgs` unpacked at `sandbox/nixpkgs.rev`, the direnv
  hook in `/etc/bash.bashrc`, `DIRENV_WARN_TIMEOUT=1h`. Built as
  `trismegistos-sandbox-base:local`.
- `sandbox/nixpkgs.rev` — new, `30b364446a7a…`: the revision this host's
  `<nixpkgs>` resolves to (nixpkgs 26.05).
- `sandbox/Dockerfile` — `FROM ${BASE_IMAGE}` instead of the distro image.
- `Makefile` — `sandbox-base` with its own stamp (`nixbase-<rev>`), `sandbox` depends on
  it and passes `BASE_IMAGE`; the toolbox sweep narrowed from `sandbox*.stamp` to
  `sandbox-[0-9]*.stamp`.
- `scripts/check.py` — `SANDBOX_SETUP_TOOLS` and a probe that runs as uid 1000.
- `tests/test_stack.py` — four rules: the two files that name the base image agree, the
  nixpkgs pin reaches both the build and the stamp name, the sweeps do not collide, and
  check.py probes as the uid the agent actually runs as.

## What was learned

**A `chown -R` on a copied layer doubles it.** `COPY --from=nix /nix /nix` followed by
`chown -R 1000:1000 /nix` built a 3.13 GB image, 688 MB of which was a second copy of the
store carrying nothing but ownership. `COPY --chown=1000:1000` and installing direnv as
`pn` instead of root gets the same result in 2.45 GB. Ownership is not cosmetic here:
`docker_run_as_host_user` runs every agent command as uid 1000, and nix writes as
whoever invokes it.

**Pinning nixpkgs to the host's revision is the point, not a detail.** A sandbox on a
different nixpkgs evaluates the same `shell.nix` to different packages, so it reports
dependency problems the operator cannot reproduce and misses ones they have.

**The hook only covers the interactive half.** `/etc/bash.bashrc` is read by interactive
bash and not by `bash -c`, so a command issued without a prompt gets no project PATH.
That is not a bug to fix — it is why the `setup` skill names `nix-shell --run` and why
the runbook now names `direnv exec .`.

**`sh -c` and `bash -lc` are different images.** The first build put nix and direnv on
PATH with `ENV`, which `sh -c` honoured and a login shell did not: Debian's /etc/profile
assigns PATH rather than extending it, so `bash -lc` had neither binary while the probe
-- running under `sh -c` -- reported both. `/etc/profile.d/nix-path.sh` is where a login
shell gets them back, and the probe now asks both ways. The direnv hook was the same bug
one layer down: /etc/profile sources `/etc/bash.bashrc` before `/etc/profile.d`, so the
hook's own `command -v direnv` guard read the stripped PATH and skipped itself silently.
It bootstraps by absolute path now.

**nix's own build sandbox is off.** `sandbox = false`, because it needs `CLONE_NEWUSER`
and this container does not have it. Substituted paths are unaffected; a derivation that
builds locally is less isolated in here than on the host.

Verified as uid 1000 in the built image, in all three shell flavours: `sh -c` and
`bash -lc` both find nix 2.36.1 and direnv 2.37.1 and evaluate `<nixpkgs>` to 26.05,
`bash -li` carries the hook (`PROMPT_COMMAND=_direnv_hook`), the store is writable,
`nix-shell -p hello --run hello` substitutes and runs, and a two-line `.envrc` with
`use nix` loads through `direnv exec .`.
`make check` reports `sandbox setup tools: nix, direnv; nixpkgs 26.05pre-git`.

## What is not covered

- **The three running sandbox containers are still on the old image.**
  `docker_persist_across_processes` keeps one container per profile alive across
  sessions (`hermes-602b23ac`, `hermes-101825b4`, `hermes-57135139`, up 3-4 days), and a
  container keeps the image it was created from. Until they are removed and recreated,
  the live agent's terminal still has no nix.
- Nothing pins `NIX_VERSION` in a file the way `nixpkgs.rev` is pinned; it is a Makefile
  variable, and a bump there does not change the stamp name.
- The base is 2.45 GB, 1.55 GB of which is the python-nodejs image underneath. Nothing
  measures image size, so the next layer that doubles one will not be noticed either.
