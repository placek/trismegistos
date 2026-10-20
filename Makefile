# trismegistos — local coding agent stack: llama.cpp router + pinned Hermes + profile.
#
# `make install` builds everything into place, like any other build: each
# target is a real file (a symlink, a unit, a venv stamp, an image stamp) and
# is only redone when its source changed. Nothing here needs root; NixOS only
# provides the Nvidia driver, Docker and nvidia-container-toolkit.
#
#   make install        build/link everything (idempotent)
#   make enable         start the llama.cpp router and the effort shim, now and at login
#   make check          prove the installed stack is wired (plugins, tools, router, shim)
#   make tui            open the agent
#   make bump [REV=…]   move Hermes to a new revision, keep it only if `check` passes
#   make test           unit tests and the presets/config consistency rules (no Hermes needed)
#
#   The model and its effort shim (effort/README.md):
#   make model          download the Qwen3.8 GGUFs (part of install)
#   make ready          can this box run it? flags, display, VRAM, model files
#   make effort-run     run the shim in the foreground (EFFORT=xhigh|medium|low|auto)
#   make effort-logs    what llama.cpp said about context, KV size and MTP
#   make effort-verify  measure what effort/README.md claims

SHELL := bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

REPO        := $(abspath .)
PREFIX      ?= $(HOME)/.local/share/trismegistos
STATE       ?= $(HOME)/.local/state/trismegistos
HERMES_HOME ?= $(STATE)/home
BIN_DIR     ?= $(HOME)/.local/bin
UNIT_DIR    ?= $(HOME)/.config/systemd/user

MODELS      ?= /srv/data/models
PORT        ?= 8088
# NixOS' nvidia-container-toolkit exposes GPUs through CDI. With the legacy
# runtime hook instead, use: make GPU_ARGS='--gpus all' install
GPU_ARGS    ?= --device=nvidia.com/gpu=all
DOCKER      ?= $(shell command -v docker)
LLAMA_TAG   ?= ghcr.io/ggml-org/llama.cpp:server-cuda
SANDBOX_IMAGE := trismegistos-sandbox:local
# Laya's checkpoints are the only thing that uses this cache; the GGUFs go
# straight to $(MODELS) with `hf download --local-dir`.
HF_HOME     ?= $(HOME)/.cache/huggingface

# The one model. The -mtp file is what the preset loads; upstream never evaluated
# it ("evaluated": false, null KLD in release-manifest.json), so the plain file
# comes down too and `make effort-verify` can measure one against the other.
QWEN_REPO   ?= ukisai/Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF
QWEN_MTP    ?= Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S-mtp.gguf
QWEN_PLAIN  ?= Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S.gguf
# The shim's port and its venv. EFFORT only affects `make effort-run`; the unit
# runs auto.
EFFORT      ?= auto
EFFORT_PORT ?= 8090
EFFORT_VENV := effort/.venv
# The stamp, not bin/python: `python3 -m venv` creates bin/python before pip runs,
# so a failed install would leave a target make considers up to date and silently
# skip the install next time -- which is how a venv with torch but no
# typing-extensions got built. The version is in the name, so a bump reinstalls.
LAYA_VERSION ?= 0.4.12
EFFORT_STAMP := $(EFFORT_VENV)/.laya-$(LAYA_VERSION)

# ddgs: keyless search backend (web/ddgs in config.yaml).
HERMES_EXTRAS    ?= ddgs
DEFUDDLE_VERSION ?= 0.19.4
# One pin for the host install and the sandbox image; bump both by changing it here.
GRAFT_VERSION    ?= 0.20.0
REV              ?= main

HERMES_REV    := $(shell cat hermes.rev)
HERMES_STAMP  := $(PREFIX)/hermes/.trismegistos-rev
HERMES_PY     := $(PREFIX)/hermes/.venv/bin/python
DEFUDDLE_BIN  := $(PREFIX)/tools/defuddle/node_modules/.bin/defuddle
GRAFT_DIR     := $(PREFIX)/tools/graft
GRAFT_STAMP   := $(GRAFT_DIR)/.trismegistos-$(GRAFT_VERSION)
LLAMA_IMAGE    = $(shell cat llama/image.lock)

PROFILE_FILES := config.yaml SOUL.md
PROFILE_LINKS := $(addprefix $(HERMES_HOME)/,$(PROFILE_FILES))
DIR_LINKS     := $(HERMES_HOME)/skills $(HERMES_HOME)/plugins
LLAMA_UNIT    := $(UNIT_DIR)/trismegistos-llama.service
EFFORT_UNIT   := $(UNIT_DIR)/trismegistos-effort.service
UNITS         := trismegistos-llama.service trismegistos-effort.service
WRAPPER       := $(BIN_DIR)/trismegistos

CHECK_ENV = HERMES_HOME=$(HERMES_HOME) HERMES_DEFUDDLE_BIN=$(DEFUDDLE_BIN) \
            TRISMEGISTOS_PRESETS=$(REPO)/llama/presets.ini TRISMEGISTOS_SANDBOX_IMAGE=$(SANDBOX_IMAGE) \
            TRISMEGISTOS_GRAFT_VERSION=$(GRAFT_VERSION) PATH=$(GRAFT_DIR)/node_modules/.bin:$$PATH \
            TRISMEGISTOS_LLAMA_URL=http://127.0.0.1:$(PORT)/v1 \
            TRISMEGISTOS_EFFORT_URL=http://127.0.0.1:$(EFFORT_PORT)/v1

.PHONY: help install hermes profile llama effort sandbox defuddle graft wrapper enable disable restart \
        status logs check check-offline test bump tui pin-llama uninstall \
        model ready effort-run effort-logs effort-verify

help:
	@sed -n 's/^#   make /  make /p' Makefile

install: hermes profile defuddle graft sandbox llama model effort wrapper
	@echo "installed. next: make enable && make check"

# -- Hermes: pinned checkout + uv venv ------------------------------------------
hermes: $(HERMES_STAMP)

$(HERMES_STAMP): hermes.rev scripts/hermes-install.sh
	scripts/hermes-install.sh $(HERMES_REV) $(PREFIX) $(HERMES_EXTRAS) >/dev/null
	cp hermes.rev $@

# -- Profile: the Hermes home, every source file a symlink into this repo -------
profile: $(PROFILE_LINKS) $(DIR_LINKS) $(HERMES_HOME)/.no-bundled-skills $(HERMES_HOME)/.env

$(HERMES_HOME) $(STATE)/llama-cache $(BIN_DIR) $(UNIT_DIR):
	mkdir -p $@

$(HERMES_HOME)/%: profile/% | $(HERMES_HOME)
	ln -sfn $(REPO)/$< $@

# Skill discovery (rglob) will not descend into a symlink INSIDE a skills root,
# so the root itself is the link. Refuse to clobber a real directory.
$(DIR_LINKS): | $(HERMES_HOME)
	@if [ -e $@ ] && [ ! -L $@ ]; then echo "$@ is a real directory; move it away first" >&2; exit 1; fi
	ln -sfn $(REPO)/$(notdir $@) $@

# `hermes update`-style bundled-skill syncing must never write into the repo.
$(HERMES_HOME)/.no-bundled-skills: | $(HERMES_HOME)
	touch $@

# Secrets stay out of the repo: created once from the template, never overwritten.
$(HERMES_HOME)/.env: | $(HERMES_HOME)
	install -m 600 profile/env.example $@
	@echo "fill in $@ (optional: TAVILY_API_KEY, FIRECRAWL_API_KEY)"

# -- Tools the host-side plugins call -------------------------------------------
defuddle: $(DEFUDDLE_BIN)

$(DEFUDDLE_BIN):
	npm install --silent --no-audit --no-fund --prefix $(PREFIX)/tools/defuddle defuddle@$(DEFUDDLE_VERSION)
	test -x $@

# Graft on the host: graft_wire runs it, and a project's MCP server runs it too.
graft: $(GRAFT_STAMP)

$(GRAFT_STAMP):
	npm install --silent --no-audit --no-fund --prefix $(GRAFT_DIR) @nanonets/graft@$(GRAFT_VERSION)
	test -x $(GRAFT_DIR)/node_modules/.bin/graft
	rm -f $(GRAFT_DIR)/.trismegistos-* && touch $@

# -- Terminal sandbox image ------------------------------------------------------
sandbox: $(STATE)/sandbox-$(GRAFT_VERSION).stamp

$(STATE)/sandbox-$(GRAFT_VERSION).stamp: sandbox/Dockerfile
	$(DOCKER) build --quiet --build-arg GRAFT_VERSION=$(GRAFT_VERSION) --tag $(SANDBOX_IMAGE) sandbox
	@mkdir -p $(STATE) && rm -f $(STATE)/sandbox*.stamp && touch $@

# -- The effort shim: Laya picks the level, Qwen obeys ------------------------------------
# Hermes' model.base_url points here, not at llama.cpp, because Qwen3.8 reads
# reasoning_effort out of chat_template_kwargs and nothing in Hermes can put it there.
effort: $(EFFORT_UNIT) $(EFFORT_STAMP)

$(EFFORT_UNIT): systemd/trismegistos-effort.service.in effort/server.py effort/laya_judge.py Makefile | $(UNIT_DIR)
	@test -n "$${TRISMEGISTOS_WHEEL_LIBS:-}" || { \
	    echo "TRISMEGISTOS_WHEEL_LIBS is unset: run make inside the nix shell"; \
	    echo "(direnv allow, or nix-shell). The unit bakes the path in, so torch"; \
	    echo "can find libstdc++ without a shell being active."; exit 2; }
	sed -e 's|@REPO@|$(REPO)|g' -e 's|@EFFORT_PORT@|$(EFFORT_PORT)|g' -e 's|@PORT@|$(PORT)|g' \
	    -e 's|@HF_HOME@|$(HF_HOME)|g' -e 's|@VENV_PY@|$(REPO)/$(EFFORT_VENV)/bin/python|g' \
	    -e 's|@WHEEL_LIBS@|$(TRISMEGISTOS_WHEEL_LIBS)|g' $< > $@
	@if systemctl --user is-active --quiet trismegistos-effort; then \
	    echo "effort unit changed: restarting trismegistos-effort"; \
	    systemctl --user daemon-reload; systemctl --user restart trismegistos-effort; fi

# -- llama.cpp router ---------------------------------------------------------------
llama: $(LLAMA_UNIT) $(STATE)/presets.stamp | $(STATE)/llama-cache

llama/image.lock:
	$(MAKE) --no-print-directory pin-llama

# Resolve the moving tag to a digest once; the unit runs the digest. Re-run to upgrade.
pin-llama:
	$(DOCKER) pull --quiet $(LLAMA_TAG) >/dev/null
	$(DOCKER) image inspect --format '{{index .RepoDigests 0}}' $(LLAMA_TAG) > llama/image.lock
	@echo "llama/image.lock -> $$(cat llama/image.lock); commit it"

$(LLAMA_UNIT): systemd/trismegistos-llama.service.in llama/image.lock Makefile | $(UNIT_DIR)
	sed -e 's|@REPO@|$(REPO)|g' -e 's|@STATE@|$(STATE)|g' -e 's|@MODELS@|$(MODELS)|g' \
	    -e 's|@PORT@|$(PORT)|g' -e 's|@DOCKER@|$(DOCKER)|g' -e 's|@GPU_ARGS@|$(GPU_ARGS)|g' \
	    -e 's|@UID@|$(shell id -u)|g' -e 's|@GID@|$(shell id -g)|g' -e 's|@IMAGE@|$(LLAMA_IMAGE)|g' \
	    $< > $@
	systemctl --user daemon-reload

# Presets are read at startup: restart a running router when they change.
$(STATE)/presets.stamp: llama/presets.ini
	@if systemctl --user is-active --quiet trismegistos-llama; then \
	    echo "presets changed: restarting trismegistos-llama"; systemctl --user restart trismegistos-llama; fi
	@mkdir -p $(STATE) && touch $@

# -- Entry point -----------------------------------------------------------------------
wrapper: $(WRAPPER)

$(WRAPPER): bin/trismegistos.in Makefile | $(BIN_DIR)
	sed -e 's|@HERMES_HOME@|$(HERMES_HOME)|g' -e 's|@PREFIX@|$(PREFIX)|g' $< > $@
	chmod +x $@

# -- Operating it ---------------------------------------------------------------------
enable:
	systemctl --user enable --now $(UNITS)

disable:
	systemctl --user disable --now $(UNITS)

restart:
	systemctl --user restart $(UNITS)

status:
	@for u in $(UNITS); do systemctl --user --no-pager status $$u | head -3 || true; done
	@curl -fsS http://127.0.0.1:$(PORT)/v1/models | python3 -c \
	    'import json,sys; print("presets:", [m["id"] for m in json.load(sys.stdin)["data"]])' || true
	@code=$$(curl -sS -m 10 -o /dev/null -w '%{http_code}' http://127.0.0.1:$(EFFORT_PORT)/v1/models || true); \
	    if [ "$$code" = 200 ]; then echo "effort shim: answering on $(EFFORT_PORT)"; \
	    else echo "effort shim: NOT answering on $(EFFORT_PORT) (code $$code) -- Hermes has no model"; fi

logs:
	journalctl --user -u trismegistos-llama.service -u trismegistos-effort.service -f

tui:
	@exec $(WRAPPER)

# -- Verification ---------------------------------------------------------------------
# The profile .env is sourced so the check sees what the running agent sees.
check:
	@set -a; [ ! -f $(HERMES_HOME)/.env ] || . $(HERMES_HOME)/.env; set +a; \
	    $(CHECK_ENV) $(HERMES_PY) scripts/check.py

check-offline:
	@$(CHECK_ENV) $(HERMES_PY) scripts/check.py --offline

test:
	uv run --no-project --quiet --with pytest --with pyyaml pytest -q tests

bump:
	scripts/hermes-bump.sh $(REV) $(PREFIX) $(REPO) $(HERMES_EXTRAS)
	cp hermes.rev $(HERMES_STAMP)

# Removes what `install` placed outside the repo. State (the Hermes home with
# sessions and memories) survives unless PURGE=1.
uninstall:
	-systemctl --user disable --now $(UNITS)
	rm -f $(LLAMA_UNIT) $(EFFORT_UNIT) $(WRAPPER) $(PROFILE_LINKS) $(DIR_LINKS)
	systemctl --user daemon-reload
	rm -rf $(PREFIX)
	$(if $(PURGE),rm -rf $(STATE))

# -- Operating the model and its shim --------------------------------------------------
# What each of the claims behind this setup is worth, and which are measured rather
# than assumed, is in effort/README.md.

# Everything that can go wrong before a single token is generated.
ready:
	@effort/verify.sh flags
	@echo
	@echo "=== can this box load the preset ==="
	@printf '  display on this card: '; nvidia-smi --query-gpu=display_active --format=csv,noheader
	@nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader \
	    | sed 's/^/  VRAM now: /'
	@echo "  Measured: the orchestrator holds 13,232 MiB of 16,303 at the full 128k,"
	@echo "  and it loaded with a display on this card using about 896 MiB. Moving the"
	@echo "  display to the integrated GPU buys that back -- enough to try q8_0 -- but"
	@echo "  it is not a precondition for q4_0."
	@for f in $(QWEN_MTP) $(QWEN_PLAIN); do \
	    if [ -f "$(MODELS)/$$f" ]; then echo "  have $$f"; else echo "  MISSING $$f (make model)"; fi; \
	done

model: $(MODELS)/$(QWEN_MTP) $(MODELS)/$(QWEN_PLAIN)

# Real file targets: weights already on disk are not fetched again, so a resumed
# install does not re-download 24 GB.
$(MODELS)/$(QWEN_MTP):
	hf download $(QWEN_REPO) $(QWEN_MTP) --local-dir $(MODELS)

$(MODELS)/$(QWEN_PLAIN):
	hf download $(QWEN_REPO) $(QWEN_PLAIN) --local-dir $(MODELS)

# The unit runs the shim; this is for driving it by hand, in the foreground, with
# one effort= line per request in front of you. Stop the unit first or it has the
# port: EFFORT=medium make effort-run EFFORT_PORT=8091 to run beside it instead.
effort-run: $(EFFORT_STAMP)
	@test -n "$${TRISMEGISTOS_WHEEL_LIBS:-}" || { \
	    echo "TRISMEGISTOS_WHEEL_LIBS is unset: run this inside the nix shell"; \
	    echo "(direnv allow, or nix-shell), or torch dies on libstdc++.so.6."; exit 2; }
	EFFORT=$(EFFORT) EFFORT_PORT=$(EFFORT_PORT) LD_LIBRARY_PATH=$$TRISMEGISTOS_WHEEL_LIBS \
	    HF_HOME=$(HF_HOME) $(EFFORT_VENV)/bin/python effort/server.py

# Throwaway and gitignored: laya pulls torch and the CUDA wheels, ~5.6 GB, which
# belong in neither the repo nor shell.nix. Not --quiet: when this fails, the
# reason is the only useful thing on screen.
$(EFFORT_STAMP):
	python3 -m venv $(EFFORT_VENV)
	$(EFFORT_VENV)/bin/pip install laya==$(LAYA_VERSION)
	touch $@

effort-logs:
	@journalctl --user -u trismegistos-llama.service -u trismegistos-effort.service \
	    --since "-1h" --no-pager \
	    | grep -i -E "KV self size|n_ctx_slot|common_speculative|draft acceptance|effort=|error|failed" \
	    | grep -v "Unexpected reasoning effort" | tail -30 \
	    || echo "nothing in the last hour; are the units running?"

effort-verify:
	@effort/verify.sh
