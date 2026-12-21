# The container every terminal() call of the agent runs in (Hermes' docker
# terminal backend). Hermes itself runs on the host; only the commands the
# agent issues land here. Built by `make install` as trismegistos-sandbox:local.
#
# Keep it a toolbox, not a platform: language runtimes and the CLI tools the
# skills lean on. Per-project dependencies belong in the project, declared in its
# shell.nix and entered through its .envrc -- which is what the base image below
# carries nix and direnv for. The project tree itself lives on the mounted
# /srv/data/projects anyway.
#
# The base is built from sandbox/base.Dockerfile by `make sandbox-base`, and it is
# where nix, direnv and the pinned nixpkgs live. Everything in THIS file is a tool
# the agent invokes by name.
ARG BASE_IMAGE=trismegistos-sandbox-base:local
FROM ${BASE_IMAGE}

# gh: /setup and the tracker flows in the skills; ripgrep/fd/jq: what the
# agent reaches for when searching; build-essential: native wheels and addons;
# curl: the pinned release downloads below.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      gh ripgrep fd-find jq less make build-essential sqlite3 curl ca-certificates \
 && ln -s /usr/bin/fdfind /usr/local/bin/fd \
 && rm -rf /var/lib/apt/lists/*

# uv for Python projects; the base image ships pip only.
RUN pip install --no-cache-dir uv

# ─────────────────────────────────────────────────────────────────────────────
# Checkers. Everything above this line finds or builds code; these are the only
# tools in the image that can say a change is WRONG, and they are the cheapest
# error filter the stack has: a type error costs the model no reasoning tokens to
# find, and it catches exactly what a 27B gets wrong -- a signature that moved, an
# import that is not there, an attribute that does not exist.
#
# A fallback tier, not a replacement for the project's own dev dependencies: when a
# project pins ruff or mypy, its version wins (`uv run ruff`), and these answer for
# the projects that pin nothing, where the alternative is no check at all.
#
# Versions are pinned HERE rather than in the Makefile because nothing outside this
# image shares them, and the sandbox stamp already depends on this file -- so a bump
# on any line below rebuilds on the next `make install`.
# ─────────────────────────────────────────────────────────────────────────────

# ruff: lint + format for Python, one binary, no config required.
ARG RUFF_VERSION=0.17.7
RUN pip install --no-cache-dir ruff==${RUFF_VERSION}

# pyright over mypy deliberately: on a project with no annotations -- which is most
# of what this agent will be handed -- mypy's default settings report almost
# nothing, while pyright still infers enough to catch a bad call. It needs node,
# which this base image already carries.
ARG PYRIGHT_VERSION=1.1.414
RUN npm install -g --no-audit --no-fund pyright@${PYRIGHT_VERSION}

# gitleaks: the /threats skill asks for secrets in a diff, and a 27B reading
# a diff by eye is not a control. Single Go binary from the pinned release.
ARG GITLEAKS_VERSION=8.30.1
RUN set -eu; \
    case "$(dpkg --print-architecture)" in \
      amd64) arch=x64 ;; \
      arm64) arch=arm64 ;; \
      *) echo "gitleaks: no release asset for $(dpkg --print-architecture)" >&2; exit 1 ;; \
    esac; \
    curl -fsSL -o /tmp/gitleaks.tar.gz \
      "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_${arch}.tar.gz"; \
    tar -xzf /tmp/gitleaks.tar.gz -C /usr/local/bin gitleaks; \
    rm /tmp/gitleaks.tar.gz; \
    gitleaks version

# graft: the code graph every project's AGENTS.md tells the agent to query. Pinned by
# GRAFT_VERSION in the Makefile, the same version as the host install; no telemetry.
ARG GRAFT_VERSION=0.31.0
RUN npm install -g --no-audit --no-fund @nanonets/graft@${GRAFT_VERSION}
ENV DO_NOT_TRACK=1

# docker_run_as_host_user runs this as your uid, which has no passwd entry
# here; give such users a writable HOME so tools can cache.
ENV HOME=/tmp/home
RUN mkdir -p /tmp/home && chmod 1777 /tmp/home

WORKDIR /srv/data/projects
