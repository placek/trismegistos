# The base the sandbox image is built on: nix and direnv, and nothing else.
#
# Why it is its own image. The `setup` skill is the rule for how every project in
# this stack declares what it needs: `shell.nix` lists the tools, `.envrc` enters
# the shell, the Makefile is the only way to run anything. An agent in a container
# with no nix could read those files and not one of them: no `direnv allow`, no
# `nix-shell --run`, no way to tell a missing dependency from a broken command. So
# the sandbox carries the two binaries that make a project's own declaration
# executable, and carries them one layer below the toolbox -- nix and a pinned
# nixpkgs are ~500 MB and minutes to build, while the layer above moves whenever a
# checker pin does. Built by `make sandbox-base` as trismegistos-sandbox-base:local
# and stamped on NIXPKGS_REV, so a checker bump never rebuilds this.
#
# Keep it to entering an environment. Tools the agent invokes directly belong in
# sandbox/Dockerfile; tools a project needs belong in that project's shell.nix.

# Nix itself comes from the official image rather than from the installer: the
# installer wants systemd for its multi-user mode and there is no init in here, and
# a `curl | sh` at build time is the one step that could change under a rebuild.
# /nix is copied whole, which brings the store, the default profile and nix's own
# closure in one layer.
ARG NIX_VERSION=2.36.1
FROM docker.io/nixos/nix:${NIX_VERSION} AS nix

FROM docker.io/nikolaik/python-nodejs:python3.13-nodejs22

# --chown, not a later `chown -R`: docker writes a whole second copy of a layer whose
# file metadata changed, and for /nix that was 688 MB of image for nothing but
# ownership. Ownership matters because docker_run_as_host_user runs every agent command
# as uid 1000 -- `pn` in this image -- and nix writes as whoever invokes it: the store on
# a build or a substitution, /nix/var on a profile or a gc root. Root-owned, those are
# failures the agent reads as "nix is broken" rather than "nix cannot write".
COPY --from=nix --chown=1000:1000 /nix /nix
ENV PATH=/nix/var/nix/profiles/default/bin:$PATH

# Single-user nix, written here because /etc is this image's, not the nix image's:
#   build-users-group=  -- empty: no nixbld group and no daemon to own it.
#   sandbox = false     -- nix's own build sandbox needs CLONE_NEWUSER, which this
#                          container does not have and is not getting.
# nix-command and flakes because a project may be a flake; `use flake` in an .envrc
# fails without them and the error names neither.
RUN mkdir -p /etc/nix \
 && printf '%s\n' \
      'build-users-group =' \
      'sandbox = false' \
      'experimental-features = nix-command flakes' \
      'substituters = https://cache.nixos.org' \
    > /etc/nix/nix.conf

# nixpkgs pinned to a revision in sandbox/nixpkgs.rev, which is the revision the HOST
# resolves `<nixpkgs>` to (`/nix/var/nix/profiles/per-user/root/channels/nixos`). The
# same shell.nix then evaluates to the same packages inside the container as it does
# in the operator's own direnv -- a sandbox that resolved a different nixpkgs would
# report a dependency problem the host does not have, or miss one it does.
#
# Unpacked into /opt/nixpkgs rather than added as a channel: a channel is state in a
# root profile that `nix-channel --update` can move, and the agent runs as uid 1000
# anyway. A path is inspectable, needs no network at evaluation time, and is exactly
# as pinned as the file it came from.
ARG NIXPKGS_REV
RUN test -n "${NIXPKGS_REV}" || { echo "NIXPKGS_REV is unset: build via make sandbox-base" >&2; exit 2; }; \
    mkdir -p /opt/nixpkgs; \
    curl -fsSL "https://github.com/NixOS/nixpkgs/archive/${NIXPKGS_REV}.tar.gz" \
      | tar -xz --strip-components=1 -C /opt/nixpkgs; \
    test -f /opt/nixpkgs/default.nix
ENV NIX_PATH=nixpkgs=/opt/nixpkgs

# direnv from that same pin, into the default profile so it is on PATH for every user in
# this image -- `nix-env -i` into a per-user profile would reach root only, and the agent
# is uid 1000. Installed AS pn for the same reason the copy above is chowned: run as root
# it writes root-owned store paths into a store the agent owns, and the only thing that
# would fix them is the chown layer this avoids.
RUN su pn -s /bin/bash -c \
      'nix-env --profile /nix/var/nix/profiles/default -f /opt/nixpkgs -iA direnv' \
 && direnv version

# PATH, for the login half. Debian's /etc/profile assigns PATH outright rather than
# extending it, so `bash -lc` threw away the ENV above and a login shell had no nix and
# no direnv at all -- while `sh -c` in the same image had both. /etc/profile.d runs
# after that assignment, which is the only place a login shell can get them back.
RUN printf '%s\n' \
      '# /etc/profile sets PATH outright and drops what this image put there with ENV.' \
      'PATH="/nix/var/nix/profiles/default/bin:$PATH"' \
    > /etc/profile.d/nix-path.sh

# The hook, for the interactive half. A `cd` into a project with an allowed .envrc
# then has its tools on PATH without anything being typed. Non-interactive commands
# get no hook and never did: those go through `direnv exec . <cmd>` or
# `nix-shell --run '<cmd>'`, which is what the `setup` skill tells the agent to do.
#
# By absolute path, because /etc/profile sources this file BEFORE /etc/profile.d -- so in
# an interactive login shell a `command -v direnv` guard here is still looking at the
# stripped PATH and skips the hook without a word. The prompt that the hook's own
# `direnv export` runs at comes later, by which time profile.d has fixed PATH.
RUN printf '\n%s\n%s\n' \
      '# direnv: a project .envrc is how its own tools get on PATH (the `setup` skill).' \
      '[ -x /nix/var/nix/profiles/default/bin/direnv ] && eval "$(/nix/var/nix/profiles/default/bin/direnv hook bash)"' \
    >> /etc/bash.bashrc

# direnv calls an .envrc slow at 5 seconds and says so on every prompt. A first
# `use nix` in a fresh container builds or substitutes a whole shell and takes
# minutes, which is not slow, it is the normal first run.
ENV DIRENV_WARN_TIMEOUT=1h
