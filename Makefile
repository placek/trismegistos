# trismegistos — one local model, with a reasoning-effort dial in front of it.
#
# `make install` builds everything into place, like any other build: each target is
# a real file (a symlink, a unit, a venv stamp, an image stamp) and is only redone
# when its source changed. Nothing here needs root; NixOS provides the Nvidia
# driver, Docker and nvidia-container-toolkit, and shell.nix provides the rest.
#
# Lines starting `#|` are what `make help` prints. Keep them to things a person
# would actually type: the targets further down that only exist as pieces of
# `install` are deliberately not listed.

#| trismegistos — Qwen3.8-27B with a Laya-chosen reasoning-effort dial.
#|
#| Every day
#|   make tui             open the agent (same as: trismegistos)
#|   make status          are both services up, and is the model served?
#|   make logs            follow the router and the shim
#|   make check           prove the whole stack is wired, end to end
#|
#| The model and the effort dial          (what is measured: effort/README.md)
#|   make ready           can this box run it? flags, display, VRAM, model files
#|   make effort-verify   measure what effort/README.md claims
#|   make effort-logs     context, KV size, MTP acceptance, effort decisions
#|   make effort-run      drive the shim by hand (EFFORT=auto|low|medium|xhigh)
#|   make report          join the outcome ledger to the predictions, per threshold
#|
#| Setting up and changing it
#|   make install         build and link everything; safe to re-run
#|   make enable          start both services now and at login
#|   make restart         the router and the shim, after `install` regenerated a unit
#|   make reset           reload Hermes itself: relink the profile, restart the gateway
#|                        (refuses while a session is mid-turn; FORCE=1 interrupts them)
#|   make profiles        install the named profiles (heavy, mail, calendar) and their wrappers
#|   make gateway         run the gateway as a background service, not from the app
#|   make env-sync        add variables new in profile/env.example to the profile's .env
#|   make test            consistency rules and unit tests; needs no Hermes
#|   make check-offline   `check` without the router or the shim running
#|   make bump [REV=…]    move Hermes, kept only if `check` passes
#|   make pin-llama       pin a new llama.cpp image digest
#|   make uninstall       remove what `install` put outside the repo (PURGE=1: state too)
#|
#| Useful variables: MODELS PORT EFFORT EFFORT_EXPLORE EFFORT_PORT PREFIX STATE GPU_ARGS

SHELL := bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

# -- Where things go -------------------------------------------------------------------
REPO        := $(abspath .)
PREFIX      ?= $(HOME)/.local/share/trismegistos
STATE       ?= $(HOME)/.local/state/trismegistos
HERMES_HOME ?= $(STATE)/home
BIN_DIR     ?= $(HOME)/.local/bin
UNIT_DIR    ?= $(HOME)/.config/systemd/user
MENU_DIR    ?= $(HOME)/.local/share/applications
MODELS      ?= /srv/data/models
# The projects tree, and the one writable directory the sandbox container can see. Must
# agree with terminal.docker_volumes in config.yaml and with workdir_roots in both plugins
# (make test checks). ~/Projects is a symlink to it; the real path is what gets mounted and
# what git and a delegate_task child agree on, so the real path is what the wrapper hands
# the container. Decision 0005 adds a read-only slice of the operator's home beside it --
# this stays the only tree the agent can write.
PROJECTS    ?= /srv/data/projects
# Laya's checkpoints are the only thing in this cache; the GGUFs go straight to
# $(MODELS) with `hf download --local-dir`. On the big partition beside them, and
# declared only here: shell.nix used to export it too, which silently beat this
# `?=` and had the checkpoints downloaded into two caches.
HF_HOME     ?= $(MODELS)/.cache/huggingface

# -- The box ---------------------------------------------------------------------------
PORT        ?= 8088
DOCKER      ?= $(shell command -v docker)
# NixOS' nvidia-container-toolkit exposes GPUs through CDI. With the legacy runtime
# hook instead, use: make GPU_ARGS='--gpus all' install
GPU_ARGS    ?= --device=nvidia.com/gpu=all

# -- The one model ---------------------------------------------------------------------
# The -mtp file is what the preset loads. Upstream never evaluated it
# ("evaluated": false, null KLD in release-manifest.json), so the plain file comes
# down too and `make effort-verify` can measure one against the other.
QWEN_REPO   ?= ukisai/Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF
QWEN_MTP    ?= Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S-mtp.gguf
QWEN_PLAIN  ?= Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S.gguf

# -- The effort dial -------------------------------------------------------------------
# Hermes talks to the shim, not to llama.cpp, because Qwen3.8 reads reasoning_effort
# out of chat_template_kwargs and nothing in Hermes can put it there. EFFORT applies
# only to `make effort-run`; the unit always runs auto.
EFFORT      ?= auto
EFFORT_PORT ?= 8090
EFFORT_VENV := effort/.venv
# A SECOND shim, same effort/server.py with EFFORT pinned to low, for the mail and
# calendar profiles. Reading an agenda is not a reasoning problem, so asking Laya per turn
# spends a 421M classifier call on a question whose answer never changes.
#
# Two processes rather than one shim with a per-request rule, and the question was asked
# properly before answering it: the shim CAN distinguish, by the model name, because
# custom_providers is per-profile config and the name is in every request body. It would
# cost a rename step (llama.cpp answers `model 'orchestrator-low' not found`, measured) and
# a relaxation of the rule that every model a local provider lists is a real preset
# (scripts/stack.py). It was rejected on failure mode: a wrong mapping would route these
# profiles to the default policy SILENTLY, and the template's own default when nothing
# names a level is xhigh -- the most expensive, not the least. A second unit fails loudly
# instead, and costs nothing, because a fixed-effort shim needs no venv at all.
EFFORT_LOW_PORT ?= 8091
# And one below it. `low` is not the floor: the template reads enable_thinking out of the
# same chat_template_kwargs, and measured against the live model, low leaves 155 chars of
# reasoning and 52 completion tokens where no-think leaves 0 and 13. A profile that speaks
# its answers aloud pays the difference in latency.
EFFORT_NONE_PORT ?= 8092
# Off-policy exploration, baked into the effort unit (ledger ticket 03). 0 = off, which
# is the default because an explored turn runs REAL work at the non-greedy effort: a hard
# task can fail because of the experiment rather than the model. `make install
# EFFORT_EXPLORE=0.1` turns it on and restarts the shim; read the off-policy column in
# `make report`, never the on-policy rate, to judge what it bought.
EFFORT_EXPLORE ?= 0
LAYA_VERSION ?= 0.4.12
# The stamp, not bin/python: `python3 -m venv` creates bin/python before pip runs, so
# a failed install would leave a target make considers up to date and silently skip
# the install next time -- which is how a venv with torch but no typing-extensions
# got built. The version is in the name, so a bump reinstalls.
EFFORT_STAMP := $(EFFORT_VENV)/.laya-$(LAYA_VERSION)

# -- Pinned versions -------------------------------------------------------------------
LLAMA_TAG   ?= ghcr.io/ggml-org/llama.cpp:server-cuda
# Extras of the pm-managed venv, which is the one a session imports from. Separate from
# HERMES_EXTRAS below: that one syncs $(PREFIX)/hermes/.venv, and a running session never
# reads it.
#   anthropic    -- the SDK delegated work runs on (delegation.provider in config.yaml).
#   trace-upload -- pm pairs it with anthropic; refusing it refuses both.
#   voice        -- the chained voice chat's STT half: faster-whisper + av, and the
#                   sounddevice/numpy pair the `audio-io` extra anchors. `stt-whisper`
#                   alone would carry the model but not the mic, and with
#                   security.allow_lazy_installs off speech/voice/mode.py's
#                   ensure_import("audio-io") is refused rather than fetched.
#   piper        -- the TTS half (tts.provider: piper). Hermes pins piper-tts here, so
#                   this is also what `pm.available("piper")` and the `hermes tools`
#                   post-setup hook mean by the provider being installed; tts_tool's
#                   _import_piper has no lazy-install feature of its own.
#   telegram      -- python-telegram-bot, for platforms/telegram in plugins.enabled. The
#                   adapter's check_telegram_requirements() does try
#                   pm.ensure_import("telegram") itself, but that path is closed here:
#                   security.allow_lazy_installs is off, so a gateway without this extra
#                   reports the platform unavailable rather than installing the SDK.
#                   `messaging` would bring Discord and Slack too; this is the narrow one.
PM_EXTRAS        ?= anthropic piper telegram trace-upload voice
# uv extras of the Hermes venv, synced at install and bump.
#   ddgs      -- keyless search backend (web/ddgs in config.yaml).
#   anthropic -- the SDK the delegated worker runs on (delegation.provider in
#                config.yaml). Declared here rather than fetched on demand: with
#                security.allow_lazy_installs off, the adapter's own ensure_import("anthropic")
#                is refused and the first delegated turn dies on an ImportError.
HERMES_EXTRAS    ?= ddgs anthropic
DEFUDDLE_VERSION ?= 0.19.4
# One pin for the host install and the sandbox image; bump both by changing it here.
GRAFT_VERSION    ?= 0.30.1
REV              ?= main

# -- Derived: what install actually writes ---------------------------------------------
HERMES_REV    := $(shell cat hermes.rev)
HERMES_STAMP  := $(PREFIX)/hermes/.trismegistos-rev
HERMES_PY     := $(PREFIX)/hermes/.venv/bin/python
HERMES_BIN    := $(PREFIX)/hermes/.venv/bin/hermes
MNEMOSYNE     := $(HERMES_HOME)/plugins/mnemosyne/plugin.yaml
DESKTOP_APP   := $(PREFIX)/hermes/apps/desktop/release/linux-unpacked/Hermes
DEFUDDLE_BIN  := $(PREFIX)/tools/defuddle/node_modules/.bin/defuddle
GRAFT_DIR     := $(PREFIX)/tools/graft
GRAFT_STAMP   := $(GRAFT_DIR)/.trismegistos-$(GRAFT_VERSION)
LLAMA_IMAGE    = $(shell cat llama/image.lock)
SANDBOX_IMAGE := trismegistos-sandbox:local
PROFILE_FILES := config.yaml SOUL.md
PROFILE_LINKS := $(addprefix $(HERMES_HOME)/,$(PROFILE_FILES))
DIR_LINKS     := $(HERMES_HOME)/skills
# plugins/ is NOT a whole-dir link: `hermes plugins install` refuses a target whose
# resolved path leaves the home, or that is itself a symlink (pm/publication.py), so
# linking the root blocked every catalog plugin. The namespaces this repo owns get
# linked in individually instead; catalog installs land beside them.
# `private` is excluded, and that exclusion is the confidentiality restriction. It holds
# the mail and calendar plugins, which go into ONE named profile each and must not be
# discoverable from the default profile -- discovery is a wildcard over this directory
# (plugins_discovery.py scans <home>/plugins), so a namespace listed here is a namespace
# every session can see. The `profiles` target links them in one at a time instead.
PRIVATE_NS    := private
PLUGIN_NS     := $(filter-out $(PRIVATE_NS),$(patsubst plugins/%/,%,$(wildcard plugins/*/)))
PLUGIN_LINKS  := $(addprefix $(HERMES_HOME)/plugins/,$(PLUGIN_NS))
# Named profiles, one per role; the default profile (this repo's `profile/`) is the
# orchestrator and is not in this list. Hermes stores them under <home>/profiles/<id>/ and
# each one IS a HERMES_HOME -- proved rather than assumed: get_hermes_home() pointed at a
# profile dir returns it, and its plugins/ is that profile's own.
PROFILE_IDS   := heavy mail calendar buddy
# The profiles that must never reach a remote model. Their wrapper unsets remote
# credentials and `make check` fails if a remote key reappears in their .env. `buddy` is
# here with the other two: it hears whatever is said at the desk, and compaction ships a
# whole conversation to whatever auxiliary.compression names.
LOCAL_ONLY_IDS := mail calendar buddy
# The subset that reads a STORE of the operator's data and therefore needs the handling
# rules. Separate from the list above because the two questions are different: buddy takes
# no credentials AND needs no skills -- it has no `skills` toolset to surface them with,
# since every toolset is prompt weight on a profile whose budget is latency.
PRIVATE_SKILL_IDS := mail calendar
# Which plugin each local-only profile gets. One plugin, not the namespace: linking
# plugins/private wholesale would put BOTH manifests in BOTH profiles.
PROFILE_PLUGIN_mail     := private/mail
PROFILE_PLUGIN_calendar := private/agenda
# buddy gets the same host-side capabilities as the two profiles above plus the robot's own
# platform. A LIST, where the others are one each: there is no synchronous cross-profile call
# in Hermes, so "ask the mail profile" is not a thing a two-second voice turn can do.
PROFILE_PLUGIN_buddy    := private/mail private/agenda private/diurnus private/stackchan
# Which kanban board each profile works. `default` is the code board the orchestrator and
# heavy share; `personal` is mail + calendar and is a separate SQLite file.
# buddy's personality is buddy's, not a fork of it. One file, in the project it belongs to:
# a copy here would be a second Polish voice to keep in step, and the two would drift on the
# first correction. `make check` fails if the path stops resolving, so a moved repo is loud
# rather than a profile with no personality.
#
# NOTE: that file describes a body -- a display, two servos, a speaker. True when this
# profile serves the robot through buddy's bridge; not true in a bare TUI session. If this
# is ever used as a desk companion rather than the robot's brain, that is the line to change.
PROFILE_SOUL_buddy := /srv/data/projects/placek/buddy/hermes/SOUL.md
PROFILE_BOARD_heavy     := default
PROFILE_BOARD_mail      := personal
PROFILE_BOARD_calendar  := personal
PROFILE_BOARD_buddy     := personal
# The skills a local-only profile may see. Not "all of them minus the irrelevant": these
# three and nothing else, because a profile that reads the operator's mail should not be
# carrying instructions about shipping branches. `private-data` is the one that exists for
# this posture; `scratch` is where a throwaway file goes; `verify` is evidence before
# claims, which matters most where the claim is about somebody's correspondence.
#
# `hermes profile create` seeds `autonomous-ai-agents` even under --no-skills, which is
# neither needed nor relevant here, so the set below is applied as a replacement.
PRIVATE_SKILLS := private-data scratch verify
# Extracts that must be readable by the local profiles and unreadable by heavy. Mounted
# into their containers and into no other; NOT the scratch root, which lives inside the
# projects tree heavy mounts read-write.
PRIVATE_ROOT  ?= $(STATE)/private
LLAMA_UNIT    := $(UNIT_DIR)/trismegistos-llama.service
EFFORT_UNIT   := $(UNIT_DIR)/trismegistos-effort.service
# The fixed-effort shims, as `name:level:port`. One unit each from one template: a wrong
# mapping inside a single shim would route a profile to the default policy silently, and
# the default when nothing names a level is xhigh -- the most expensive, not the least.
FIXED_SHIMS   := low:low:$(EFFORT_LOW_PORT) none:none:$(EFFORT_NONE_PORT)
FIXED_UNITS   := $(foreach s,$(FIXED_SHIMS),$(UNIT_DIR)/trismegistos-effort-$(firstword $(subst :, ,$(s))).service)
EFFORT_LOW_UNIT := $(UNIT_DIR)/trismegistos-effort-low.service
UNITS         := trismegistos-llama.service trismegistos-effort.service \
                 $(foreach s,$(FIXED_SHIMS),trismegistos-effort-$(firstword $(subst :, ,$(s))).service)
WRAPPER       := $(BIN_DIR)/trismegistos
MENU          := $(MENU_DIR)/trismegistos.desktop

# check.py needs two URLs: config.yaml names only the shim, so the router has to be
# reached some other way.
CHECK_ENV = HERMES_HOME=$(HERMES_HOME) HERMES_DEFUDDLE_BIN=$(DEFUDDLE_BIN) \
            TRISMEGISTOS_PRESETS=$(REPO)/llama/presets.ini TRISMEGISTOS_SANDBOX_IMAGE=$(SANDBOX_IMAGE) \
            TRISMEGISTOS_GRAFT_VERSION=$(GRAFT_VERSION) PATH=$(GRAFT_DIR)/node_modules/.bin:$$PATH \
            TRISMEGISTOS_LLAMA_URL=http://127.0.0.1:$(PORT)/v1 \
            TRISMEGISTOS_EFFORT_URL=http://127.0.0.1:$(EFFORT_PORT)/v1 \
            TRISMEGISTOS_DESKTOP_APP=$(DESKTOP_APP)

.PHONY: help tui desktop status logs check check-offline test plugin-links \
	profiles profile-strip-credentials profile-skills gateway \
        ready model effort-verify effort-logs effort-run report \
        install enable disable restart reset env-sync bump pin-llama uninstall purge-state \
        profile-links \
        hermes profile runtime memory defuddle graft sandbox llama effort wrapper desktop-build menu

help:
	@sed -n 's/^#|//p' Makefile


# ======================================================================================
# Every day
# ======================================================================================

tui:
	@exec $(WRAPPER)

status:
	@for u in $(UNITS); do systemctl --user --no-pager status $$u | head -3 || true; done
	@curl -fsS http://127.0.0.1:$(PORT)/v1/models | python3 -c \
	    'import json,sys; print("presets:", [m["id"] for m in json.load(sys.stdin)["data"]])' || true
	@code=$$(curl -sS -m 10 -o /dev/null -w '%{http_code}' http://127.0.0.1:$(EFFORT_PORT)/v1/models || true); \
	    if [ "$$code" = 200 ]; then echo "effort shim: answering on $(EFFORT_PORT)"; \
	    else echo "effort shim: NOT answering on $(EFFORT_PORT) (code $$code) -- Hermes has no model"; fi

logs:
	journalctl --user -u trismegistos-llama.service -u trismegistos-effort.service -u trismegistos-effort-low.service -f

# The profile .env is sourced so the check sees what the running agent sees.
check:
	@set -a; [ ! -f $(HERMES_HOME)/.env ] || . $(HERMES_HOME)/.env; set +a; \
	    $(CHECK_ENV) $(HERMES_PY) scripts/check.py

check-offline:
	@$(CHECK_ENV) $(HERMES_PY) scripts/check.py --offline

test:
	uv run --no-project --quiet --with pytest --with pyyaml pytest -q tests


# ======================================================================================
# The model and the effort dial
#
# What each claim behind this setup is worth, and which are measured rather than
# assumed, is in effort/README.md.
# ======================================================================================

# Everything that can stop the preset loading, before a single token is generated.
ready:
	@effort/verify.sh flags
	@echo
	@echo "=== can this box load the preset ==="
	@printf '  display on this card: '; nvidia-smi --query-gpu=display_active --format=csv,noheader
	@nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader | sed 's/^/  VRAM now: /'
	@echo "  Measured: KV costs 18.0 KiB/token at q4_0, 34.1 at q8_0. Weights and"
	@echo "  buffers were 10,923 MiB just after load and 11,449 after sustained use;"
	@echo "  the budget below uses the larger, since an optimistic figure fails a load."
	@echo "  Display on this card: room for ~169k at q4_0 or ~90k at q8_0. Display on"
	@echo "  the iGPU: ~217k and ~115k. The preset asks 128k at q4_0 -- fits either"
	@echo "  way. 128k at q8_0 does not fit at all, and 112k at q8_0 clears by 15 MiB,"
	@echo "  which is not a margin."
	@for f in $(QWEN_MTP) $(QWEN_PLAIN); do \
	    if [ -f "$(MODELS)/$$f" ]; then echo "  have $$f"; else echo "  MISSING $$f (make model)"; fi; \
	done

effort-verify:
	@effort/verify.sh

# "KV self size" is deliberately absent: this llama.cpp build never prints it, even at
# verbosity 3 (confirmed by loading the model CPU-only and reading the whole log), so
# the KV figure comes from the nvidia-smi delta instead. See `make ready`.
effort-logs:
	@journalctl --user -u trismegistos-llama.service -u trismegistos-effort.service \
	    --since "-1h" --no-pager \
	    | grep -i -E "n_ctx_slot|common_speculative|draft acceptance|effort=|error|failed" \
	    | grep -v "Unexpected reasoning effort" | tail -30 \
	    || echo "nothing in the last hour; are the units running?"

# The unit runs the shim; this is for driving it by hand, in the foreground, with one
# effort= line per request in front of you. Stop the unit first or it holds the port:
# `make effort-run EFFORT=medium EFFORT_PORT=8091` runs beside it instead.
effort-run: $(EFFORT_STAMP)
	@test -n "$${TRISMEGISTOS_WHEEL_LIBS:-}" || { \
	    echo "TRISMEGISTOS_WHEEL_LIBS is unset: run this inside the nix shell"; \
	    echo "(direnv allow, or nix-shell), or torch dies on libstdc++.so.6."; exit 2; }
	env -u PYTHONPATH EFFORT=$(EFFORT) EFFORT_PORT=$(EFFORT_PORT) \
	    LD_LIBRARY_PATH=$$TRISMEGISTOS_WHEEL_LIBS HF_HOME=$(HF_HOME) \
	    $(EFFORT_VENV)/bin/python effort/server.py

# Read the outcome ledger against the two prediction logs, per threshold. A host op: it
# reads the real $HERMES_HOME and the shim's journal, so it is not in `make test` -- the
# join and the bucketing live there as pure functions (tests/test_ledger.py).
report:
	@HERMES_HOME=$(HERMES_HOME) python3 scripts/report.py


# The Electron desktop app, as an alternative front end to `make tui`, and like `tui`
# only an alias: `trismegistos desktop` is the real entry point and carries the fix
# itself, because that is the command anyone actually types. The wrapper hands the
# prebuilt Electron the libraries NixOS does not give it; see bin/trismegistos.in and
# shell.nix for why they are needed at all.
#
# The desktop entry `hermes desktop` installs still will NOT work: its Exec names the
# pm venv's hermes directly, so it bypasses the wrapper and gets neither those
# libraries nor HERMES_HOME and .env. Point its Exec at $(WRAPPER) if you want the
# menu item.
desktop: $(WRAPPER)
	@exec $(WRAPPER) desktop

# The packaged Electron app the menu item launches. `make menu` installed a launcher for
# it from the first commit; nothing ever built it, which worked only because the build
# predated this profile. Its node_modules and artifacts live in the pinned checkout, so
# PURGE=1 took them -- and a launch cannot rebuild them, because with
# security.allow_lazy_installs off the node-dependency step refuses ("Workspace
# dependencies are stale or missing and lazy installs are disabled; run an explicit
# build/update"). A menu click then did nothing at all, with no window and no error.
#
# --build-only is that explicit request, and builds without opening a window. Through
# $(WRAPPER), not hermes directly: the wrapper's `desktop` branch carries the GTK/NSS
# library path a prebuilt Electron cannot find on NixOS. 31 s from clean node_modules.
desktop-build: $(DESKTOP_APP)

$(DESKTOP_APP): $(HERMES_STAMP) $(WRAPPER)
	$(WRAPPER) desktop --build-only
	test -x $@


# ======================================================================================
# Setting up and changing it
# ======================================================================================

install: hermes profile runtime memory defuddle graft sandbox llama model effort wrapper desktop-build menu
	@echo "installed. next: make enable && make check"

enable:
	systemctl --user enable --now $(UNITS)

disable:
	systemctl --user disable --now $(UNITS)

restart:
	systemctl --user restart $(UNITS)

# Reload what Hermes reads. `profile/config.yaml` and `SOUL.md` are symlinks into this
# repo, so an edit is on disk the moment it is saved -- and a running agent never sees
# it: the gateway loads the profile once at startup, which is why that file's own
# comments say "take effect next session". The same restart is what picks up a venv
# generation `make runtime` repaired ("Restart Hermes to use the repaired dependency
# environment"), and what a newly filled TELEGRAM_BOT_TOKEN needs before the platform
# starts.
#
# Through `profile` first, so a config.yaml that Hermes detached by rewriting it (see
# AGENTS.md) is relinked before the gateway reads it -- otherwise a reset reloads the
# detached copy and nothing in this repo has any effect. That also runs `env-sync`.
#
# `gateway stop` and `gateway ensure` are both idempotent and both exit 0 with nothing
# to do, so this is safe where no gateway is running. `ensure` starts a DETACHED runtime
# and reports ready only once it is (exit codes: `gateway ensure --help`). It is the
# supported form here because this profile's gateway is not a systemd service, so
# `gateway start`/`restart` would find nothing to act on.
#
# NOT the router or the shim: those read llama/presets.ini at start and are $(UNITS), so
# a preset change wants `make restart` instead. `make check` proves the pair agree.
# `gateway stop` REFUSES while a session is mid-turn, and that refusal is correct: a
# reload is never worth interrupting work the agent is doing. It surfaces as a failed
# make target naming the live sessions, which is the honest outcome -- ignoring it would
# `ensure` against a gateway that never stopped and report a reload that did not happen.
# `make reset FORCE=1` interrupts them deliberately; that is the operator's call.
# `profiles` as well as `profile`: the latter links only the DEFAULT profile, whose home is
# the home root. A reload that skipped the named ones would carry content edits anyway --
# they arrive through symlinks that already exist -- but would miss any NEW file: an avatar,
# a SOUL.md, another plugin. That gap is invisible, because nothing fails; the roster just
# keeps painting a blob and the profile keeps its old shape.
reset: profile profiles
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway stop $(if $(FORCE),--yes,)
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway ensure
	@echo "hermes reloaded: config.yaml -> $$(readlink -f $(HERMES_HOME)/config.yaml)"

bump:
	HERMES_HOME=$(HERMES_HOME) scripts/hermes-bump.sh $(REV) $(PREFIX) $(REPO) $(HERMES_EXTRAS)
	cp hermes.rev $(HERMES_STAMP)

# Resolve the moving tag to a digest once; the unit runs the digest. Re-run to upgrade.
pin-llama:
	$(DOCKER) pull --quiet $(LLAMA_TAG) >/dev/null
	$(DOCKER) image inspect --format '{{index .RepoDigests 0}}' $(LLAMA_TAG) > llama/image.lock
	@echo "llama/image.lock -> $$(cat llama/image.lock); commit it"

# Removes what `install` placed outside the repo. State (the Hermes home with sessions
# and memories) survives unless PURGE=1.
uninstall:
	-systemctl --user disable --now $(UNITS)
	rm -f $(LLAMA_UNIT) $(EFFORT_UNIT) $(EFFORT_LOW_UNIT) $(WRAPPER) $(MENU) $(PROFILE_LINKS) $(DIR_LINKS) $(PLUGIN_LINKS)
	@# $(HERMES_HOME)/plugins itself is left alone: catalog-installed plugins are
	@# state, and PURGE=1 removes $(STATE) wholesale anyway.
	systemctl --user daemon-reload
	rm -rf $(PREFIX)
	$(if $(PURGE),$(MAKE) purge-state)
	@# A gateway started by the TUI or the desktop runs `hermes_cli.main gateway run` and
	@# is none of $(UNITS), so nothing above stops it. It then outlives the install it
	@# came from -- interpreter deleted, still holding $(HERMES_HOME)/state.db -- and
	@# `hermes doctor` reports every new session refusing to open on "a retired WAL
	@# generation". Reported rather than killed: the pid is the user's to end, and
	@# `hermes gateway stop` does not reach it (that stops the systemd service, and this
	@# one runs manually). Field 2 must be a python, or the pattern matches this recipe.
	@pids=$$(pgrep -af 'hermes_cli.main' | awk '$$2 ~ /python/ && /gateway run/ {print $$1}' | xargs echo); \
	    [ -z "$$pids" ] || { \
	        echo "a gateway from this install is still running (pid $$pids). It holds"; \
	        echo "$(HERMES_HOME)/state.db, and until it exits every new session refuses"; \
	        echo "to open. Stop it with:  kill $$pids"; }

# The sandbox container is root inside, so $(STATE)/home/sandboxes/ fills with files
# this user cannot unlink. `rm -rf $(STATE)` then fails there -- but only after it has
# deleted most of the state, leaving an install neither whole nor gone, and an exit 1
# that looks like the purge did nothing. So that subtree goes first, removed by the
# same tool that wrote it. Tolerated if docker or the image is missing: the `rm` below
# still reports what it cannot remove.
purge-state:
ifndef PURGE
	$(error purge-state deletes $(STATE) whole; it is a step of `make uninstall PURGE=1`)
endif
	-test -d $(STATE)/home/sandboxes && $(DOCKER) run --rm --user 0:0 \
	    -v $(STATE):/state $(SANDBOX_IMAGE) rm -rf /state/home/sandboxes
	rm -rf $(STATE)


# ======================================================================================
# Pieces of `install`
#
# Each of these is one component, named so `install` reads as a list and so a single
# piece can be rebuilt after changing its source. They are not in `make help` on
# purpose: `install` is idempotent and only redoes what changed, so reach for it
# first and for one of these only when you know which piece you mean.
# ======================================================================================

# Hermes: pinned checkout + uv venv.
hermes: $(HERMES_STAMP)

# Makefile is a prerequisite for HERMES_EXTRAS: adding an extra changes the venv this
# recipe syncs, and without it the stamp stays fresh and the new extra never arrives.
# `uv sync` is a no-op when the venv already matches, so a Makefile edit costs seconds.
$(HERMES_STAMP): hermes.rev scripts/hermes-install.sh Makefile
	HERMES_HOME=$(HERMES_HOME) scripts/hermes-install.sh $(HERMES_REV) $(PREFIX) $(HERMES_EXTRAS) >/dev/null
	cp hermes.rev $@

# The Hermes home: every source file a symlink back into this repo, so editing the
# checkout changes the live agent (AGENTS.md says what takes effect when).
profile: profile-links $(DIR_LINKS) plugin-links $(HERMES_HOME)/.no-bundled-skills env-sync

$(HERMES_HOME) $(STATE)/llama-cache $(BIN_DIR) $(UNIT_DIR) $(MENU_DIR):
	mkdir -p $@

# One idempotent recipe rather than a target per link, for the reason plugin-links
# gives below -- and for a sharper one. The mtime rule this replaces treated a DETACHED
# config.yaml as up to date whenever Hermes' own copy was newer than this repo's, which
# is exactly when a detach happens. So `make install`, the remedy `make check` names for
# a detached profile, relinked nothing and the check kept failing.
profile-links: | $(HERMES_HOME)
	for f in $(PROFILE_FILES); do ln -sfn $(REPO)/profile/$$f $(HERMES_HOME)/$$f; done
	@# The avatar the desktop roster paints, read from <home>/assets/avatar.<png|jpg|webp>
	@# (gateway/session_group_controls.py, _has_avatar). The DEFAULT profile's home is the
	@# home ROOT, not profiles/default -- which is why this is here and not in `profiles`.
	@# Linked rather than copied, so it is versioned with the profile it belongs to and
	@# survives a `hermes profile create` that rebuilds everything around it.
	@for ext in png jpg webp; do \
	    if [ -f $(REPO)/profile/avatar.$$ext ]; then \
	        mkdir -p $(HERMES_HOME)/assets; \
	        ln -sfn $(REPO)/profile/avatar.$$ext $(HERMES_HOME)/assets/avatar.$$ext; \
	        echo "avatar: $(HERMES_HOME)/assets/avatar.$$ext"; \
	    fi; \
	done

# The root itself is the link for the default profile, which wants every skill in the repo.
# The comment this replaces said discovery "will not descend into a symlink INSIDE a skills
# root" and that is no longer true: agent/skill_utils.iter_skill_index_files walks with
# os.walk(followlinks=True) and prunes link loops explicitly. Measured -- a root holding
# symlinks to two repo skills plus one real directory discovered all three. That is what
# lets `profiles` below give a named profile a hand-picked subset instead of all 37.
# Refuse to clobber a real directory.
$(DIR_LINKS): | $(HERMES_HOME)
	@if [ -e $@ ] && [ ! -L $@ ]; then echo "$@ is a real directory; move it away first" >&2; exit 1; fi
	ln -sfn $(REPO)/$(notdir $@) $@

# Plugins invert that: the root is real and Hermes owns it, because a catalog install
# writes into it and pm/publication.py rejects a target that resolves outside the home
# or one that is itself a symlink. Safe because plugin discovery is iterdir()
# (plugins/plugin_loader.py), which DOES follow a symlinked subdirectory — so this
# repo's namespaces stay live-editable, unlike skills above.
#
# One idempotent recipe rather than a target per link, and phony on purpose: while an
# older install's root link is still in place, $(HERMES_HOME)/plugins/<ns> already
# resolves, so file targets look up to date and the migration never runs.
plugin-links: | $(HERMES_HOME)
	@if [ -L $(HERMES_HOME)/plugins ]; then rm $(HERMES_HOME)/plugins; fi
	@mkdir -p $(HERMES_HOME)/plugins
	@for ns in $(PLUGIN_NS); do ln -sfn $(REPO)/plugins/$$ns $(HERMES_HOME)/plugins/$$ns; done

# The named profiles: heavy (Claude) plus the two local-only ones. Idempotent, and phony
# for the same reason plugin-links is -- and for a sharper one: `profiles/` is a real
# directory in this repo, so without .PHONY make calls the target up to date and runs
# nothing at all, silently.
#
# `hermes profile create` must have run first (it seeds the whole directory: cache, cron,
# sessions, locks). This target takes over the three things it gets wrong for this stack:
# the config it writes, the credentials it copies in, and the wrapper it points at the
# wrong Hermes.
profiles: $(WRAPPER)
	@for id in $(PROFILE_IDS); do \
	    home="$(HERMES_HOME)/profiles/$$id"; \
	    if [ ! -d "$$home" ]; then \
	        echo "profile '$$id' is not created yet -- skipping. Create it with:" >&2; \
	        echo "  HERMES_HOME=$(HERMES_HOME) $(PREFIX)/hermes/.venv/bin/hermes profile create $$id --no-skills --no-credentials" >&2; \
	        continue; \
	    fi; \
	    ln -sfn $(REPO)/profiles/$$id/config.yaml "$$home/config.yaml"; \
	    for ext in png jpg webp; do \
	        if [ -f $(REPO)/profiles/$$id/avatar.$$ext ]; then \
	            mkdir -p "$$home/assets"; \
	            ln -sfn $(REPO)/profiles/$$id/avatar.$$ext "$$home/assets/avatar.$$ext"; \
	        fi; \
	    done; \
	    soul=$(REPO)/profiles/$$id/SOUL.md; \
	    [ "$$id" = buddy ] && soul='$(PROFILE_SOUL_buddy)'; \
	    if [ -f "$$soul" ]; then ln -sfn "$$soul" "$$home/SOUL.md"; \
	    else echo "  WARNING: no SOUL.md for $$id at $$soul" >&2; fi; \
	    mkdir -p "$$home/plugins"; \
	    touch "$$home/.no-bundled-skills"; \
	    plugins=''; \
	    [ "$$id" = mail ] && plugins='$(PROFILE_PLUGIN_mail)'; \
	    [ "$$id" = calendar ] && plugins='$(PROFILE_PLUGIN_calendar)'; \
	    [ "$$id" = buddy ] && plugins='$(PROFILE_PLUGIN_buddy)'; \
	    if [ -n "$$plugins" ]; then \
	        mkdir -p "$$home/plugins/$(PRIVATE_NS)"; \
	        for entry in "$$home/plugins/$(PRIVATE_NS)"/*; do \
	            [ -e "$$entry" ] || continue; \
	            keep=0; \
	            for want in $$plugins; do \
	                [ "$(PRIVATE_NS)/$$(basename "$$entry")" = "$$want" ] && keep=1; \
	            done; \
	            [ "$$keep" = 1 ] || { rm -rf "$$entry"; echo "  unlinked $$(basename "$$entry") from $$id"; }; \
	        done; \
	        for want in $$plugins; do \
	            test -d $(REPO)/plugins/$$want || { echo "no such plugin: plugins/$$want" >&2; exit 1; }; \
	            ln -sfn $(REPO)/plugins/$$want "$$home/plugins/$$want"; \
	        done; \
	    fi; \
	    case " $(LOCAL_ONLY_IDS) " in \
	        *" $$id "*) \
	            $(MAKE) --no-print-directory profile-strip-credentials PROFILE_HOME="$$home"; \
	            case " $(PRIVATE_SKILL_IDS) " in \
	                *" $$id "*) $(MAKE) --no-print-directory profile-skills PROFILE_HOME="$$home";; \
	            esac; \
	            mkdir -p $(PRIVATE_ROOT); chmod 700 $(PRIVATE_ROOT); \
	            sed -e '/@LOCAL_ONLY_BEGIN@/d' -e '/@LOCAL_ONLY_END@/d' bin/profile.in > $(BIN_DIR)/$$id.tmp;; \
	        *) sed -e '/@LOCAL_ONLY_BEGIN@/,/@LOCAL_ONLY_END@/d' bin/profile.in > $(BIN_DIR)/$$id.tmp;; \
	    esac; \
	    board=default; \
	    [ "$$id" = heavy ] && board='$(PROFILE_BOARD_heavy)'; \
	    [ "$$id" = mail ] && board='$(PROFILE_BOARD_mail)'; \
	    [ "$$id" = calendar ] && board='$(PROFILE_BOARD_calendar)'; \
	    [ "$$id" = buddy ] && board='$(PROFILE_BOARD_buddy)'; \
	    sed -i -e 's|@KANBAN_BOARD@|'"$$board"'|g' $(BIN_DIR)/$$id.tmp; \
	    sed -i -e 's|@HERMES_HOME@|'"$$home"'|g' -e 's|@PREFIX@|$(PREFIX)|g' \
	           -e 's|@PROJECTS@|$(PROJECTS)|g' -e 's|@PROFILE@|'"$$id"'|g' $(BIN_DIR)/$$id.tmp; \
	    chmod +x $(BIN_DIR)/$$id.tmp; mv $(BIN_DIR)/$$id.tmp $(BIN_DIR)/$$id; \
	    echo "profile $$id: config linked, plugins [$${plugins:-none}], board $$board, wrapper $(BIN_DIR)/$$id"; \
	done

# `hermes profile create` COPIES OPENROUTER_API_KEY and ANTHROPIC_API_KEY out of the parent
# home into the new profile's .env -- measured on `mail`: 73 and 106 bytes, with --no-skills
# passed. For a profile whose entire purpose is that no remote model reads the operator's
# mail, that is the guarantee broken at birth, so the keys are emptied here rather than
# trusted to a flag. (`--no-credentials` does work -- `calendar` has neither key -- but it
# only helps a profile created after somebody remembered to pass it.)
#
# Emptied, not deleted, and the distinction is the point: an ABSENT key falls back to the
# process environment, so deleting the line would leave a profile launched from a shell
# that exports one authenticating against Claude perfectly well. An empty assignment is
# what a reader sees as "no key". The wrapper unsets them as well; this is the half that
# survives being launched some other way.
# A hand-picked skills root for one profile: real directory, symlinks to the repo skills
# in PRIVATE_SKILLS, and nothing else. Anything already there that is not in the set is
# removed, which is how `autonomous-ai-agents` leaves -- `hermes profile create` seeds it
# even under --no-skills.
#
# Symlinked ENTRIES rather than a symlinked root, which the default profile uses: the root
# cannot be a link here because the set is a subset, and the entries can be links because
# discovery walks with followlinks=True (see the comment above $(DIR_LINKS)).
profile-skills:
	@test -n "$(PROFILE_HOME)" || { echo "PROFILE_HOME= is required" >&2; exit 1; }
	@root="$(PROFILE_HOME)/skills"; \
	if [ -L "$$root" ]; then rm "$$root"; fi; \
	mkdir -p "$$root"; \
	for entry in "$$root"/*; do \
	    [ -e "$$entry" ] || continue; \
	    name=$$(basename "$$entry"); \
	    case " $(PRIVATE_SKILLS) " in \
	        *" $$name "*) ;; \
	        *) rm -rf "$$entry"; echo "  removed skill $$name from $$root";; \
	    esac; \
	done; \
	for name in $(PRIVATE_SKILLS); do \
	    test -d $(REPO)/skills/$$name || { echo "no such skill: skills/$$name" >&2; exit 1; }; \
	    ln -sfn $(REPO)/skills/$$name "$$root/$$name"; \
	done; \
	echo "  skills in $$root: $(PRIVATE_SKILLS)"

profile-strip-credentials:
	@test -n "$(PROFILE_HOME)" || { echo "PROFILE_HOME= is required" >&2; exit 1; }
	@env="$(PROFILE_HOME)/.env"; touch "$$env"; chmod 600 "$$env"; \
	for key in ANTHROPIC_API_KEY OPENROUTER_API_KEY OPENAI_API_KEY; do \
	    if grep -q "^$$key=." "$$env" 2>/dev/null; then \
	        sed -i "s|^$$key=.*|$$key=|" "$$env"; \
	        echo "  stripped $$key from $$env"; \
	    elif ! grep -q "^$$key=" "$$env" 2>/dev/null; then \
	        printf '%s=\n' "$$key" >> "$$env"; \
	    fi; \
	done

# The gateway as a background service, so it is up without the desktop app being open.
# That is what buddy needs: the robot talks to a socket the gateway owns, and a brain that
# only exists while a menu entry is running is not a brain a robot can rely on.
#
# Hermes writes this unit, unlike the other four in this repo, and the reason is the
# [Service] block rather than laziness. It carries a restart CONTRACT that is Hermes' own:
# RestartForceExitStatus / RestartPreventExitStatus / SuccessExitStatus distinguish "restart
# me" from "stop, this is fatal", plus HERMES_SUPERVISED_CHILD, ExecReload through SIGUSR1,
# and a watchdog when one is configured. A hand-rolled unit that got those wrong would
# either loop on a fatal error or treat a requested restart as a crash -- silently, both.
#
# User-level and never --system: this whole stack is `systemctl --user`, HERMES_HOME lives
# under this account, and a system unit would lose the gpg-agent sockets that sign commits.
#
# Idempotent by default. `make gateway FORCE=1` reinstalls over an existing definition,
# which is also what repoints a unit pinning some other HERMES_HOME.
gateway:
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway install \
	    $(if $(FORCE),--force,--if-missing) --start-on-login --start-now
	@HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway service-status

# `hermes update`-style bundled-skill syncing must never write into the repo.
$(HERMES_HOME)/.no-bundled-skills: | $(HERMES_HOME)
	touch $@

# Secrets stay out of the repo: created once from the template, never overwritten.
$(HERMES_HOME)/.env: | $(HERMES_HOME)
	install -m 600 profile/env.example $@
	@echo "fill in $@ (optional: TAVILY_API_KEY, FIRECRAWL_API_KEY)"

# "Never overwritten" is right about values and wrong about keys: a variable added to
# profile/env.example after the copy was made would never reach the profile, and the
# feature that needs it just stays quietly off. So append the names this template has
# and the copy does not, with empty values -- existing lines are never read, reordered
# or rewritten, so a filled-in secret cannot be touched. Idempotent, and ordered after
# the file target rather than beside it, because make may build prerequisites in any
# order and this one has to find a file already there.
env-sync: $(HERMES_HOME)/.env
	@added=''; \
	for key in $$(sed -n 's/^\([A-Z_][A-Z0-9_]*\)=.*/\1/p' profile/env.example); do \
	    grep -q "^$$key=" $< || { printf '%s=\n' "$$key" >> $<; added="$$added $$key"; }; \
	done; \
	[ -z "$$added" ] || echo "added to $< (fill them in):$$added"

# Tools the host-side plugins call.
defuddle: $(DEFUDDLE_BIN)

$(DEFUDDLE_BIN):
	npm install --silent --no-audit --no-fund --prefix $(PREFIX)/tools/defuddle defuddle@$(DEFUDDLE_VERSION)
	test -x $@

# Graft on the host: graft_wire runs it, and a project's MCP server runs it too.
# What pm holds for the runtime: its own tool closure, and the venv extras a session
# imports on demand. Both live in $(HERMES_HOME), so `uninstall PURGE=1` takes them and
# only this step brings them back -- and with security.allow_lazy_installs off nothing
# fetches them mid-run: the first delegated turn dies on an ImportError instead.
#
# --tools-only first, because pm refuses to sync its venv until node, npm, pnpm, ffmpeg
# and ripgrep are in its own store; the nix copies on PATH do not count.
#
# Two optional defaults are declined, and `--without` records the decline so later
# installs and updates carry it. cua-driver is a generic FHS binary that cannot load
# libX11 here, so every install otherwise ends on its failure. chromium is 413 MB for
# Hermes' own browser tools, whose plugins this profile disables -- and the browser the
# `headless` skill drives lives in the sandbox image instead, on purpose.
#
# Not stamped: pm's state is the record, and both commands are no-ops once satisfied.
runtime: hermes
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) pm install --tools-only --without cua-driver --without chromium
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) pm install $(addprefix --extra ,$(PM_EXTRAS))

# The memory provider. mnemosyne is a catalog plugin that lives in the Hermes home, so
# `uninstall PURGE=1` takes it with the rest of the state and this is the step that
# brings it back. config.yaml names it in `plugins.enabled` and `memory.provider`
# either way -- a home whose tree is missing just loads no memory at all.
#
# --no-enable because that selection is already in the file: `--enable` rewrites
# config.yaml, and config.yaml is a symlink into this repo, so the rewrite detaches the
# profile and `make check` fails on it. --yes-deps answers the Python dependency
# consent question, which an unattended install is otherwise refused at.
#
# Not blocked by security.allow_lazy_installs being off: that switch is read by the
# automatic paths (hermes_cli/default_plugins.py, catalog_platforms.py), not by an
# install someone asked for. Ordered after `profile` so the config it reads is this
# repo's and not a default one Hermes would write.
memory: $(MNEMOSYNE)

$(MNEMOSYNE): | profile
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) plugins install mnemosyne --yes-deps --no-enable
	test -f $@

graft: $(GRAFT_STAMP)

$(GRAFT_STAMP):
	npm install --silent --no-audit --no-fund --prefix $(GRAFT_DIR) @nanonets/graft@$(GRAFT_VERSION)
	test -x $(GRAFT_DIR)/node_modules/.bin/graft
	rm -f $(GRAFT_DIR)/.trismegistos-* && touch $@

# The container every agent terminal() call runs in.
sandbox: $(STATE)/sandbox-$(GRAFT_VERSION).stamp

$(STATE)/sandbox-$(GRAFT_VERSION).stamp: sandbox/Dockerfile
	$(DOCKER) build --quiet --build-arg GRAFT_VERSION=$(GRAFT_VERSION) --tag $(SANDBOX_IMAGE) sandbox
	@mkdir -p $(STATE) && rm -f $(STATE)/sandbox*.stamp && touch $@

# The llama.cpp router, pinned by digest.
llama: $(LLAMA_UNIT) $(STATE)/presets.stamp | $(STATE)/llama-cache

llama/image.lock:
	$(MAKE) --no-print-directory pin-llama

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

# The model itself. Real file targets, so weights already on disk are not fetched
# again and a resumed install does not re-download 24 GB.
model: $(MODELS)/$(QWEN_MTP) $(MODELS)/$(QWEN_PLAIN)

$(MODELS)/$(QWEN_MTP):
	hf download $(QWEN_REPO) $(QWEN_MTP) --local-dir $(MODELS)

$(MODELS)/$(QWEN_PLAIN):
	hf download $(QWEN_REPO) $(QWEN_PLAIN) --local-dir $(MODELS)

# The effort shim: its unit, and the venv Laya needs.
effort: $(EFFORT_UNIT) $(FIXED_UNITS) $(EFFORT_STAMP)

# No TRISMEGISTOS_WHEEL_LIBS guard and no venv dependency, unlike the unit above: a fixed
# EFFORT never builds the judge, so this one runs on the system python and keeps working
# when effort/.venv is blown away.
# One unit per fixed-effort shim, from one template. No TRISMEGISTOS_WHEEL_LIBS guard and
# no venv dependency, unlike the Laya unit above: a fixed EFFORT never builds the judge, so
# these run on the system python and keep working when effort/.venv is blown away.
# Measured on bare python3 before being made units.
$(UNIT_DIR)/trismegistos-effort-%.service: systemd/trismegistos-effort-fixed.service.in effort/server.py Makefile | $(UNIT_DIR)
	@spec=$$(for s in $(FIXED_SHIMS); do \
	    case "$$s" in $*:*) echo "$$s";; esac; done); \
	test -n "$$spec" || { echo "no FIXED_SHIMS entry named '$*'" >&2; exit 2; }; \
	level=$$(echo "$$spec" | cut -d: -f2); port=$$(echo "$$spec" | cut -d: -f3); \
	users=$$(case "$*" in low) echo "the mail and calendar profiles";; \
	                      none) echo "the buddy profile -- answers are spoken aloud";; \
	                      *) echo "fixed-effort profiles";; esac); \
	sed -e 's|@REPO@|$(REPO)|g' -e "s|@EFFORT@|$$level|g" -e "s|@EFFORT_LOW_PORT@|$$port|g" \
	    -e "s|@USERS@|$$users|g" -e 's|@PORT@|$(PORT)|g' \
	    -e 's|@PYTHON3@|$(shell command -v python3)|g' $< > $@
	@if systemctl --user is-active --quiet trismegistos-effort-$*; then \
	    echo "effort-$* unit changed: restarting"; \
	    systemctl --user daemon-reload; systemctl --user restart trismegistos-effort-$*; fi


$(EFFORT_UNIT): systemd/trismegistos-effort.service.in effort/server.py effort/laya_judge.py Makefile | $(UNIT_DIR)
	@test -n "$${TRISMEGISTOS_WHEEL_LIBS:-}" || { \
	    echo "TRISMEGISTOS_WHEEL_LIBS is unset: run make inside the nix shell"; \
	    echo "(direnv allow, or nix-shell). The unit bakes the path in, so torch"; \
	    echo "can find libstdc++ without a shell being active."; exit 2; }
	sed -e 's|@REPO@|$(REPO)|g' -e 's|@EFFORT_PORT@|$(EFFORT_PORT)|g' -e 's|@PORT@|$(PORT)|g' \
	    -e 's|@HF_HOME@|$(HF_HOME)|g' -e 's|@VENV_PY@|$(REPO)/$(EFFORT_VENV)/bin/python|g' \
	    -e 's|@EFFORT_EXPLORE@|$(EFFORT_EXPLORE)|g' \
	    -e 's|@WHEEL_LIBS@|$(TRISMEGISTOS_WHEEL_LIBS)|g' $< > $@
	@if systemctl --user is-active --quiet trismegistos-effort; then \
	    echo "effort unit changed: restarting trismegistos-effort"; \
	    systemctl --user daemon-reload; systemctl --user restart trismegistos-effort; fi

# Throwaway and gitignored: laya pulls torch and the CUDA wheels, ~5.6 GB, which belong
# in neither the repo nor shell.nix. Not --quiet: when this fails, the reason is the
# only useful thing on screen.
#
# `env -u PYTHONPATH` on every venv invocation, here and in effort-run, because
# shell.nix puts nix's own huggingface-hub on PYTHONPATH for the `hf` CLI -- and
# PYTHONPATH outranks a venv's site-packages, so the venv python would import
# huggingface-hub 1.16.0 instead of the 2.2.0 laya needs and fail on ResolvedRevision.
# The systemd unit is unaffected: it inherits no PYTHONPATH at all.
$(EFFORT_STAMP):
	env -u PYTHONPATH python3 -m venv $(EFFORT_VENV)
	env -u PYTHONPATH $(EFFORT_VENV)/bin/pip install laya==$(LAYA_VERSION)
	touch $@

# The `trismegistos` entry point. bin/trismegistos.in is a template, not a script:
# @HERMES_HOME@, @PREFIX@ and @PROJECTS@ are substituted here and the result is made
# executable. @PROJECTS@ is the cwd clamp: under the container backend a launch outside
# that tree lands the agent in /root (measured, decision 0005).
wrapper: $(WRAPPER)

$(WRAPPER): bin/trismegistos.in Makefile | $(BIN_DIR)
	sed -e 's|@HERMES_HOME@|$(HERMES_HOME)|g' -e 's|@PREFIX@|$(PREFIX)|g' \
	    -e 's|@PROJECTS@|$(PROJECTS)|g' \
	    -e 's|@ELECTRON_LIBS@|$(TRISMEGISTOS_ELECTRON_LIBS)|g' \
	    -e 's|@ELECTRON_SCHEMAS@|$(TRISMEGISTOS_ELECTRON_SCHEMAS)|g' $< > $@
	chmod +x $@


# The menu item, so the desktop app can be started from the launcher and not only from a
# shell. Exec names the wrapper, which is the whole point: the entry Hermes installs for
# itself calls a bare hermes and so gets neither the Electron libraries nor this profile.
#
# $(WRAPPER) is order-only: the entry must not point at a launcher that is not there, but a
# re-generated wrapper does not change a byte of this file and need not rewrite it.
#
# No `update-desktop-database` afterwards: that builds mimeinfo.cache, which is consulted
# when opening a file by type, and this entry registers no MimeType. Launchers read the
# directory itself. The themed Icon=hermes resolves through the hicolor copy `hermes
# desktop` puts there; without it the item still launches, just with a generic icon.
menu: $(MENU)

$(MENU): menu/trismegistos.desktop.in Makefile | $(MENU_DIR) $(WRAPPER)
	sed -e 's|@WRAPPER@|$(WRAPPER)|g' $< > $@
