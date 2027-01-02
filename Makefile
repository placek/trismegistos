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

#| trismegistos — Qwen3.8-27B with a reasoning-effort dial, and the profiles around it.
#|
#| ── First run, and after pulling ──────────────────────────────────────────────────────
#|   make install       everything needed to start: the Hermes checkout, the model, the
#|                      sandbox image, the voice, every profile, the services and the
#|                      gateway. Idempotent -- redoes only what changed
#|   make doctor        every check there is: the host, the unit tests, the live stack,
#|                      and leftovers from older installs. Start here when something is off
#|
#| ── These CHANGE the machine ──────────────────────────────────────────────────────────
#|   make update        the one entrypoint: `install`, then restarts the gateway so the new
#|                      code is in the session, then `doctor`. Refuses while a session is
#|                      mid-turn; FORCE=1 interrupts it. Moving a pin is NOT part of it
#|   make profiles      writes EVERY profile -- default, heavy, claudius, buddy:
#|                      links each config, SOUL.md, avatar and plugins, strips remote
#|                      keys from the local-only ones, rewrites ~/.local/bin/<name>
#|   make reload-hermes `profiles`, then restarts the gateway so it rereads them. Refuses
#|                      while a session is mid-turn; FORCE=1 interrupts them
#|   make enable-model  starts the router and the shims now, and at login
#|   make restart-model restarts them (after `install` regenerated a unit)
#|   make disable-model stops them and removes them from login
#|   make enable-gateway  installs the gateway as a systemd service and starts it, so it
#|                      runs without the desktop app. FORCE=1 reinstalls over an existing
#|   make profile-env   appends variables new in profile/env.example to the profile's .env
#|   make voices        fetches the piper voice the profiles name, if it is missing
#|   make pin-hermes    moves Hermes to another revision (REV=…), kept only if `check` passes
#|   make pin-llama     rewrites llama/image.lock with a new llama.cpp digest
#|   make cjk-bias      writes biases/<model>.json from each GGUF in presets.ini: the
#|                      CJK tokens the shims ban. FRAGMENTS=1 adds byte fragments
#|   make uninstall     deletes what `install` wrote outside the repo. PURGE=1 also deletes
#|                      $(STATE): every session, memory and board
#|
#| ── These only LOOK, and change nothing ───────────────────────────────────────────────
#|   make check         prove the live stack is wired, end to end
#|   make check-offline the same, without the router or the shims up
#|   make check-host    can this box run it? flags, display, VRAM, model files
#|   make test          consistency rules and unit tests; needs no Hermes at all
#|   make skill-eval    tier 1 of NVIDIA SkillEvaluator over every skill: schema,
#|                      security and PII checks, no LLM
#|   make status        are the services up, and is the model served?
#|   make report        join the outcome ledger to the predictions, per threshold
#|   make logs          follow the router and the shims (Ctrl-C to stop)
#|   make effort-logs   context, KV size, MTP acceptance, effort decisions
#|   make effort-verify measure what effort/README.md claims
#|   make cjk-check     20 code + 20 Polish prompts at temperature 1.0: any CJK? (minutes)
#|   make quality       does the model write code that passes a hidden test? (minutes)
#|   make perplexity    what a quant or a KV type costs in prediction quality. Needs the
#|                      router stopped; PPL_CTK/PPL_CTV/PPL_MODEL are the arms
#|   make prompt-cost   what a turn's prompt costs in tokens: tools, skills, SOUL.
#|                      SURFACE=cli adds the per-tool table
#|
#| ── These start something interactive ─────────────────────────────────────────────────
#|   make tui           open the agent (same as: trismegistos)
#|   make effort-run    drive a shim by hand (EFFORT=auto|none|low|medium|xhigh)
#|
#| Why a rule is shaped the way it is: docs/makefile-notes.md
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
# see docs/makefile-notes.md#projects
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
# see docs/makefile-notes.md#effort-low-port
EFFORT_LOW_PORT ?= 8091
# And one below it. `low` is not the floor: the template reads enable_thinking out of the
# same chat_template_kwargs, and measured against the live model, low leaves 155 chars of
# reasoning and 52 completion tokens where no-think leaves 0 and 13. A profile that speaks
# its answers aloud pays the difference in latency.
EFFORT_NONE_PORT ?= 8092
# see docs/makefile-notes.md#effort-explore
EFFORT_EXPLORE ?= 0
LAYA_VERSION ?= 0.6.0
# The stamp, not bin/python: `python3 -m venv` creates bin/python before pip runs, so
# a failed install would leave a target make considers up to date and silently skip
# the install next time -- which is how a venv with torch but no typing-extensions
# got built. The version is in the name, so a pin-hermes reinstalls.
EFFORT_STAMP := $(EFFORT_VENV)/.laya-$(LAYA_VERSION)

# -- Pinned versions -------------------------------------------------------------------
LLAMA_TAG   ?= ghcr.io/ggml-org/llama.cpp:server-cuda
# see docs/makefile-notes.md#pm-extras
PM_EXTRAS        ?= anthropic piper telegram trace-upload voice
# see docs/makefile-notes.md#hermes-extras
HERMES_EXTRAS    ?= ddgs anthropic
DEFUDDLE_VERSION ?= 0.19.13
# One pin for the host install and the sandbox image; pin-hermes both by changing it here.
GRAFT_VERSION    ?= 0.31.0
# Where `claude` is, discovered rather than assumed: the escalation rung runs it as a
# subprocess of Hermes, and the gateway unit's PATH is not a login shell's. On this box it
# lives in the user's nix profile, which no service PATH carries -- so `claude_task` failed
# with "command not found" while a terminal found 2.1.223. See docs/makefile-notes.md#gateway-env.
# ...and skipping our own launchers: $(BIN_DIR) holds one per named profile and comes FIRST
# on PATH, so a profile named after a binary hides it -- `command -v claude` returned a Hermes
# launcher for four hours on 2026-12-17 and this very line would have baked its directory into
# the gateway's drop-in. The marker is the one bin/profile.in writes, so Claude Code's own
# native installer in ~/.local/bin still counts.
CLAUDE_BIN       := $(shell IFS=:; for d in $$PATH; do c="$$d/claude"; [ -x "$$c" ] || continue; grep -q 'Generated by `make profiles`' "$$c" 2>/dev/null && continue; printf '%s' "$$c"; break; done)
CLAUDE_DIR       := $(patsubst %/,%,$(dir $(CLAUDE_BIN)))
REV              ?= main

# -- Derived: what install actually writes ---------------------------------------------
HERMES_REV    := $(shell cat hermes.rev)
HERMES_STAMP  := $(PREFIX)/hermes/.trismegistos-rev
HERMES_PY     := $(PREFIX)/hermes/.venv/bin/python
HERMES_BIN    := $(PREFIX)/hermes/.venv/bin/hermes
MNEMOSYNE     := $(HERMES_HOME)/plugins/mnemosyne/plugin.yaml
DESKTOP_APP   := $(PREFIX)/hermes/apps/desktop/release/linux-unpacked/Hermes
DEFUDDLE_DIR  := $(PREFIX)/tools/defuddle
DEFUDDLE_BIN  := $(DEFUDDLE_DIR)/node_modules/.bin/defuddle
# A stamp carrying the version, like graft's: the binary's path does not, so a
# bumped DEFUDDLE_VERSION left `make defuddle` with nothing to do and the old
# version in place -- and `check` only tests that the binary runs, never which
# version it is, so the drift was silent.
DEFUDDLE_STAMP := $(DEFUDDLE_DIR)/.trismegistos-$(DEFUDDLE_VERSION)
GRAFT_DIR     := $(PREFIX)/tools/graft
# see docs/makefile-notes.md#system-bins
SYSTEM_BINS   ?= $(shell dirname $$(command -v docker 2>/dev/null) 2>/dev/null)
GRAFT_STAMP   := $(GRAFT_DIR)/.trismegistos-$(GRAFT_VERSION)
LLAMA_IMAGE    = $(shell cat llama/image.lock)
SANDBOX_IMAGE := trismegistos-sandbox:local
# The layer under it: nix, direnv and a pinned nixpkgs, so a project's own
# shell.nix and .envrc are executable inside the sandbox (the `setup` skill).
SANDBOX_BASE  := trismegistos-sandbox-base:local
NIX_VERSION   ?= 2.36.1
# The revision the HOST resolves <nixpkgs> to; see sandbox/base.Dockerfile.
NIXPKGS_REV   := $(shell cat sandbox/nixpkgs.rev)
PROFILE_FILES := config.yaml SOUL.md
PROFILE_LINKS := $(addprefix $(HERMES_HOME)/,$(PROFILE_FILES))
DIR_LINKS     := $(HERMES_HOME)/skills
# see docs/makefile-notes.md#private-ns
PRIVATE_NS    := private
# Every namespace under plugins/, INCLUDING `private` since 2026-12-17. It was excluded for
# as long as the restriction was "mail and calendar must not be discoverable from a profile
# that talks to a remote model"; that restriction is retired (the sixth amendment to
# docs/decisions/0006) and the orchestrator carries all three on purpose. What replaced it is
# narrower and lives per profile: `read_only` for the one plugin that can write, and
# `auxiliary` pinned to the local model in the profile that now reads this data.
PLUGIN_NS     := $(patsubst plugins/%/,%,$(wildcard plugins/*/))
PLUGIN_LINKS  := $(addprefix $(HERMES_HOME)/plugins/,$(PLUGIN_NS))
# Named profiles, one per role; the default profile (this repo's `profile/`) is the
# orchestrator and is not in this list. Hermes stores them under <home>/profiles/<id>/ and
# each one IS a HERMES_HOME -- proved rather than assumed: get_hermes_home() pointed at a
# profile dir returns it, and its plugins/ is that profile's own.
PROFILE_IDS   := heavy buddy claudius
# The profiles that must never reach a remote model. Their wrapper unsets remote
# credentials and `make check` fails if a remote key reappears in their .env. `buddy` is
# here with the other two: it hears whatever is said at the desk, and compaction ships a
# whole conversation to whatever auxiliary.compression names.
LOCAL_ONLY_IDS := buddy claudius
# Which plugin each local-only profile gets. One plugin, not the namespace: linking
# plugins/private wholesale would put BOTH manifests in BOTH profiles.
# buddy reads Paweł's own data and writes none of it. mail and agenda cannot write at all
# (the subcommand is a literal in each; no path reaches `notmuch tag` or `gcalcli add`), and
# diurnus is held to its readers by `read_only: true` in this profile's own diurnus.yaml,
# written by this target below. The reason is the profile's own shape: it answers out loud in
# two seconds, which needs `enable_thinking: false`, and a model that does not think has no
# business committing to a git repository.
PROFILE_PLUGIN_buddy    := private/agenda private/diurnus private/mail private/stackchan
# The card receiver, and the first profile to be linked a plugin from the `trismegistos`
# namespace: this one spends the subscription rather than reading the operator's data.
#
# NAMED `claudius` AND NOT `claude`, which is the name it had for four hours. Every profile
# gets a wrapper in $(BIN_DIR), and $(BIN_DIR) comes before the nix profile on PATH -- so a
# profile called `claude` SHADOWS the Claude Code binary. `command -v claude` returned the
# wrapper, and with it `shutil.which("claude")` in the escalation rung and $(CLAUDE_DIR)
# baked into the gateway's own drop-in: `claude_task` would have launched Hermes. The check
# below (`check_claude`) now asserts the binary is really Claude Code.
PROFILE_PLUGIN_claudius := trismegistos/escalate
# see docs/makefile-notes.md#profile-soul-buddy
PROFILE_SOUL_buddy := /srv/data/projects/placek/buddy/hermes/SOUL.md
# One board, and two profiles are ever assigned anything on it. buddy has none: it reads its
# three capabilities itself and asks nobody.
PROFILE_BOARD_heavy     := default
PROFILE_BOARD_claudius  := default
# The hand-picked skill set is gone with the three profiles that carried it (2026-12-17).
# The profile that reads the operator's data is the orchestrator now, and it carries the whole
# skills/ tree -- so `private-data` arrives by default and there is no subset to curate.
# The journal's own checkout. Mounted into NO container: the diurnus plugin runs host-side,
# so its three tools are the only way in, and the masking mount below is what makes that true
# of the profiles that DO mount the projects tree.
JOURNAL_ROOT  ?= $(PROJECTS)/placek/diurnus-data
# An empty, read-only directory, mounted over JOURNAL_ROOT in every container that mounts the
# projects tree. Docker honours a mount over a subpath of another mount whatever the order, so
# this is a real mask rather than a convention: the journal is one `cat` away from any profile
# with the projects mount, and `cat` is not a tool any check could see.
EMPTY_ROOT    ?= $(STATE)/empty
# Extracts that must be readable by the local profiles and unreadable by heavy. Mounted
# into their containers and into no other; NOT the scratch root, which lives inside the
# projects tree heavy mounts read-write.
PRIVATE_ROOT  ?= $(STATE)/private
# The corpus: transcripts of the operator's own recordings, outside git and outside the
# projects tree (decision 0007). The card is found by UUID rather than by the label udisks
# mounts it under, because the label is a name and the UUID is the device.
CORPUS_ROOT   ?= $(HOME)/.corpus
RECORDER_UUID ?= 001F-CF21
# Silero, so whisper is handed speech and not silence. Without it the silence comes back as
# subtitle boilerplate -- see docs/findings/a-path-unit-cannot-watch-a-card.md's sibling note
# in docs/issues/intake/01.
VAD_MODEL     ?= $(HOME)/.whisper-cpp/ggml-silero-v5.1.2.bin
VAD_URL       := https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v5.1.2.bin
CORPUS_UNIT   := $(UNIT_DIR)/trismegistos-corpus.service
CORPUS_WATCH  := $(UNIT_DIR)/trismegistos-corpus.timer
LLAMA_UNIT    := $(UNIT_DIR)/trismegistos-llama.service
EFFORT_UNIT   := $(UNIT_DIR)/trismegistos-effort.service
# The fixed-effort shims, as `name:level:port`. One unit each from one template: a wrong
# mapping inside a single shim would route a profile to the default policy silently, and
# the default when nothing names a level is xhigh -- the most expensive, not the least.
FIXED_SHIMS   := low:low:$(EFFORT_LOW_PORT) none:none:$(EFFORT_NONE_PORT)
FIXED_UNITS   := $(foreach s,$(FIXED_SHIMS),$(UNIT_DIR)/trismegistos-effort-$(firstword $(subst :, ,$(s))).service)
EFFORT_LOW_UNIT := $(UNIT_DIR)/trismegistos-effort-low.service
# Only the .timer is enabled: the .service it triggers is a oneshot nothing else should start.
UNITS         := trismegistos-llama.service trismegistos-effort.service \
                 trismegistos-corpus.timer \
                 $(foreach s,$(FIXED_SHIMS),trismegistos-effort-$(firstword $(subst :, ,$(s))).service)
WRAPPER       := $(BIN_DIR)/trismegistos
HERMESCTL     := $(BIN_DIR)/hermesctl
MENU          := $(MENU_DIR)/trismegistos.desktop

# check.py needs two URLs: config.yaml names only the shim, so the router has to be
# reached some other way.
CHECK_ENV = HERMES_HOME=$(HERMES_HOME) HERMES_DEFUDDLE_BIN=$(DEFUDDLE_BIN) \
            TRISMEGISTOS_PRESETS=$(REPO)/llama/presets.ini TRISMEGISTOS_SANDBOX_IMAGE=$(SANDBOX_IMAGE) \
            TRISMEGISTOS_GRAFT_VERSION=$(GRAFT_VERSION) PATH=$(GRAFT_DIR)/node_modules/.bin:$$PATH \
            TRISMEGISTOS_LLAMA_URL=http://127.0.0.1:$(PORT)/v1 \
            TRISMEGISTOS_EFFORT_URL=http://127.0.0.1:$(EFFORT_PORT)/v1 \
            TRISMEGISTOS_DESKTOP_APP=$(DESKTOP_APP)

.PHONY: help tui desktop status logs check check-offline test skill-eval plugin-links cjk-bias cjk-check prompt-cost quality perplexity \
	profiles profile-strip-credentials enable-gateway gateway-env voices doctor \
        check-host model effort-verify effort-logs effort-run report corpus corpus-run vad-model \
        update install enable-model disable-model restart-model reload-hermes profile-env pin-hermes pin-llama uninstall purge-state \
        profile-links default-profile \
        hermes profile runtime memory defuddle graft sandbox sandbox-base llama effort wrapper hermesctl desktop-build menu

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
	@# Every shim, not just Laya's. The mail and calendar profiles talk to the fixed-low
	@# one and buddy to the no-think one, so a dead 8091 or 8092 leaves those profiles
	@# with no model while 8090 says everything is fine.
	@for s in auto:$(EFFORT_PORT) $(FIXED_SHIMS); do \
	    name=$${s%%:*}; port=$${s##*:}; \
	    code=$$(curl -sS -m 10 -o /dev/null -w '%{http_code}' http://127.0.0.1:$$port/v1/models || true); \
	    if [ "$$code" = 200 ]; then echo "effort shim $$name: answering on $$port"; \
	    else echo "effort shim $$name: NOT answering on $$port (code $$code) -- the profiles on it have no model"; fi; \
	done
	@# The gateway is a unit this repo does not name: Hermes writes it with a hash of
	@# HERMES_HOME in the name. Found by glob rather than listed, and worth its own lines
	@# because `is-active` reads `active` through a restart loop -- only NRestarts tells.
	@unit=$$(cd $(UNIT_DIR) 2>/dev/null && ls hermes-gateway-*.service 2>/dev/null | head -1); \
	    if [ -z "$$unit" ]; then echo "gateway: not installed as a service (make enable-gateway)"; \
	    else state=$$(systemctl --user is-active $$unit); \
	         enabled=$$(systemctl --user is-enabled $$unit 2>/dev/null); \
	         n=$$(systemctl --user show $$unit -p NRestarts --value); \
	         echo "gateway: $$unit $$state, $$enabled, $$n restarts"; \
	         $(HERMES_PY) -c 'import json,sys;d=json.load(open(sys.argv[1]));print("         serving:", d.get("gateway_state"), "| platforms:", list((d.get("platforms") or {}).keys()))' \
	            $(HERMES_HOME)/gateway_state.json 2>/dev/null || echo "         (no gateway_state.json)"; fi

logs:
	@# Every unit this stack runs, the gateway included -- it is where a refused turn, a
	@# failed platform connect and the kanban dispatcher all end up.
	journalctl --user $(foreach u,$(UNITS),-u $(u)) \
	    $$(cd $(UNIT_DIR) 2>/dev/null && ls hermes-gateway-*.service 2>/dev/null | sed 's/^/-u /') -f

# The profile .env is sourced so the check sees what the running agent sees.
# see docs/makefile-notes.md#doctor
doctor:
	@echo "── the host ──────────────────────────────────────────────────────────────────"
	-@$(MAKE) --no-print-directory check-host
	@echo; echo "── the repository (no Hermes needed) ─────────────────────────────────────────"
	-@$(MAKE) --no-print-directory test
	@echo; echo "── the live stack ────────────────────────────────────────────────────────────"
	-@$(MAKE) --no-print-directory check
	@echo; echo "── leftovers from older installs ─────────────────────────────────────────────"
	@$(HERMES_PY) scripts/leftovers.py

check:
	@set -a; [ ! -f $(HERMES_HOME)/.env ] || . $(HERMES_HOME)/.env; set +a; \
	    $(CHECK_ENV) $(HERMES_PY) scripts/check.py

check-offline:
	@$(CHECK_ENV) $(HERMES_PY) scripts/check.py --offline

test:
	uv run --no-project --quiet --with pytest --with pyyaml pytest -q tests

# Tier 1 of NVIDIA SkillEvaluator (https://github.com/NVIDIA/SkillEvaluator)
# over every skill in skills/: schema, security and PII checks, no LLM. A
# failing skill names its HIGH findings, and the target fails if any fails.
# SKILLEVAL_ARGS adds flags -- drop --no-llm for the LLM quality tier.
SKILLEVAL_ARGS ?= --no-llm
skill-eval:
	@n=0; f=0; \
	for d in skills/*/; do \
		[ -f "$$d/SKILL.md" ] || continue; \
		n=$$((n+1)); \
		if out=$$(uv run --no-project --quiet --with skillevaluator==1.5.0 \
			skillevaluator tier1 "$$d" $(SKILLEVAL_ARGS) 2>&1); then \
			echo "PASS $$d"; \
		else \
			f=$$((f+1)); echo "FAIL $$d"; \
			printf '%s\n' "$$out" | grep -E 'HIGH' | sed 's/^/    /' || true; \
		fi; \
	done; \
	echo "skill-eval: $$((n-f))/$$n skills passed tier 1"; \
	[ "$$f" -eq 0 ]


# see docs/makefile-notes.md#check-host

# Everything that can stop the preset loading, before a single token is generated.
check-host:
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

# The CJK ban (scripts/gen_no_cjk.py, docs/makefile-notes.md#cjk-bias). The table is read
# from each GGUF the presets load; the shims read it at start, hence the restart hint.
cjk-bias:
	uv run --no-project --quiet --with gguf python3 scripts/gen_no_cjk.py \
	    --models-dir $(MODELS) $(if $(FRAGMENTS),--byte-fragments)
	@echo "now: make restart-model (the shims read biases/ at start)"

# What a turn pays before a token is generated: the model's own tokenizer over the
# model's own chat template, every part measured by subtraction (scripts/prompt_cost.py).
# The profile .env is sourced, exactly as `check` does it, and for a reason this target
# learned the hard way: a tool's availability can depend on a key. With web.search_backend
# pinned to tavily, a probe process without TAVILY_API_KEY drops web_search and web_extract
# from the definitions, so this reported 38 tools where the agent is handed 42.
prompt-cost:
	@set -a; [ ! -f $(HERMES_HOME)/.env ] || . $(HERMES_HOME)/.env; set +a; \
	    $(CHECK_ENV) $(HERMES_PY) scripts/prompt_cost.py --python $(HERMES_PY) \
	    $(if $(SURFACE),--surface $(SURFACE),) --report $(STATE)/prompt-cost.json

# The first measurement of quality here: small self-contained tasks, the answer's code run
# against a hidden test in the sandbox, 3 runs each because the sampler is at temperature 1.0.
# The last task is a negative control that correct code cannot pass.
# The instrument `make quality` cannot be: how much a quantisation or a KV type costs in
# prediction quality. `llama perplexity` is in the pinned image and computes perplexity and
# KL-divergence against saved logits -- the measure upstream publishes, and one that does
# not depend on how hard somebody's tasks happen to be. Two things decide what its number
# means:
#   - It wants the whole card. The router holds ~11.5 GB plus its KV, so this REFUSES while
#     the router is up rather than OOM half way through a two-arm comparison.
#   - The corpus. The default is this repo's own prose: the distribution this agent actually
#     reads and writes, in no training set, and therefore NOT comparable to upstream's
#     wikitext figures. `-c 512` matches their protocol, not their text.
# Two arms, one variable, e.g. the KV type:
#   make disable-model
#   make perplexity PPL_CTK=q4_0 PPL_CTV=q4_0
#   make perplexity PPL_CTK=q8_0 PPL_CTV=q8_0
#   make enable-model
PPL_DIR    := $(STATE)/perplexity
PPL_CORPUS ?= $(PPL_DIR)/corpus.txt
PPL_CHUNKS ?= 40
# The context the measurement runs at, which is the whole question for a KV type: at 512
# tokens a KV cache barely exists, so upstream's protocol cannot see KV quantisation at all.
PPL_CTX    ?= 512
PPL_CTK    ?= q4_0
PPL_CTV    ?= q4_0
PPL_MODEL  ?= $(QWEN_MTP)

perplexity: $(PPL_CORPUS)
	@if systemctl --user is-active --quiet trismegistos-llama.service; then \
	    echo "the router holds the GPU. Stop it first (make disable-model) and start it again"; \
	    echo "afterwards (make enable-model): a two-arm comparison that OOMs half way through"; \
	    echo "is worse than one that never ran."; exit 2; fi
	$(DOCKER) run --rm $(GPU_ARGS) --user $(shell id -u):$(shell id -g) \
	    --volume $(MODELS):/models --volume $(PPL_DIR):/corpus:ro \
	    --volume $(STATE)/llama-cache:/cache --env HOME=/cache --env LLAMA_CACHE=/cache \
	    --entrypoint /app/llama $(LLAMA_IMAGE) perplexity \
	    --model /models/$(PPL_MODEL) --file /corpus/$(notdir $(PPL_CORPUS)) \
	    --ctx-size $(PPL_CTX) --chunks $(PPL_CHUNKS) \
	    --cache-type-k $(PPL_CTK) --cache-type-v $(PPL_CTV) $(PPL_ARGS)

# Held out by construction: never trained on, and regenerated from the tree rather than
# pinned, so a run names the commit it measured.
$(PPL_CORPUS):
	@mkdir -p $(PPL_DIR)
	@cat docs/*.md docs/*/*.md skills/*/SKILL.md > $@ 2>/dev/null || true
	@echo "corpus: $$(wc -c < $@) bytes of this repo's prose at $$(git rev-parse --short HEAD)"

quality:
	@$(CHECK_ENV) TRISMEGISTOS_SHIM_URL=http://127.0.0.1:$(EFFORT_PORT)/v1 \
	    python3 scripts/quality.py $(if $(RUNS),--runs $(RUNS),) $(if $(TASK),--task $(TASK),) \
	    --report $(STATE)/quality.json

cjk-check:
	python3 scripts/cjk_check.py --url http://127.0.0.1:$(EFFORT_PORT)/v1 \
	    --report $(STATE)/cjk-check.json

effort-verify:
	@effort/verify.sh

# "KV self size" is deliberately absent: this llama.cpp build never prints it, even at
# verbosity 3 (confirmed by loading the model CPU-only and reading the whole log), so
# the KV figure comes from the nvidia-smi delta instead. See `make check-host`.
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


# see docs/makefile-notes.md#desktop
desktop: $(WRAPPER)
	@exec $(WRAPPER) desktop

# see docs/makefile-notes.md#desktop-build
desktop-build: $(DESKTOP_APP)

$(DESKTOP_APP): $(HERMES_STAMP) $(WRAPPER)
	$(WRAPPER) desktop --build-only
	test -x $@


# ======================================================================================
# Setting up and changing it
# ======================================================================================

# The one entrypoint: bring the machine to everything this repo pins, and make it live.
#
# `install` already does the first half -- every target under it is a stamp or a real file, so
# it only works where something moved (hermes.rev, GRAFT_VERSION, LAYA_VERSION,
# llama/image.lock, the models) and is a no-op everywhere else. What it does NOT do is restart
# a gateway that is already running: `enable-gateway` installs the unit `--if-missing` and
# starts it only when it is stopped, so new plugin and tool code lands on disk and not in the
# session -- the trap in docs/log/2026-12-16-the-tools-the-session-never-had.md.
#
# Moving a pin is deliberately NOT here: `pin-hermes` and `pin-llama` change what the repo
# asks for; this target gets the machine to whatever that currently is.
update: install
	$(MAKE) reload-hermes
	@$(MAKE) --no-print-directory doctor

install: hermes default-profile runtime memory defuddle graft sandbox llama model voices effort corpus wrapper hermesctl desktop-build menu
	$(MAKE) profiles
	$(MAKE) enable-model
	$(MAKE) enable-gateway
	@echo "installed and running. next: make doctor"

enable-model:
	systemctl --user enable --now $(UNITS)

disable-model:
	systemctl --user disable --now $(UNITS)

restart-model:
	systemctl --user restart $(UNITS)

# see docs/makefile-notes.md#reload-hermes
reload-hermes: profiles
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway stop $(if $(FORCE),--yes,)
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway ensure
	@echo "hermes reloaded: config.yaml -> $$(readlink -f $(HERMES_HOME)/config.yaml)"

pin-hermes:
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
	-systemctl --user disable --now $(UNITS) $$(cd $(UNIT_DIR) 2>/dev/null && ls hermes-gateway-*.service 2>/dev/null)
	@# Everything DERIVED, never listed by hand. The hand-written list drifted: when the
	@# no-think shim and the named-profile wrappers were added, this line was not, so an
	@# uninstall left trismegistos-effort-none.service and four wrappers behind -- and the
	@# leftovers were only found by looking for them.
	rm -f $(addprefix $(UNIT_DIR)/,$(UNITS)) $(UNIT_DIR)/hermes-gateway-*.service
	rm -f $(WRAPPER) $(HERMESCTL) $(addprefix $(BIN_DIR)/,$(PROFILE_IDS)) $(MENU)
	rm -f $(PROFILE_LINKS) $(DIR_LINKS) $(PLUGIN_LINKS) $(HERMES_HOME)/assets/avatar.*
	@# Hermes writes its own menu entries beside ours; they point into $(PREFIX), which is
	@# about to go, so they would be dead launchers in the applications menu.
	rm -f $(MENU_DIR)/hermes.desktop $(MENU_DIR)/com.nousresearch.hermes.desktop
	@# And the three wrappers Hermes self-installs, for the same reason.
	rm -f $(BIN_DIR)/hermes $(BIN_DIR)/hermes-acp $(BIN_DIR)/hermes-agent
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

# see docs/makefile-notes.md#purge-state
purge-state:
ifndef PURGE
	$(error purge-state deletes $(STATE) whole; it is a step of `make uninstall PURGE=1`)
endif
	-test -d $(STATE)/home/sandboxes && $(DOCKER) run --rm --user 0:0 \
	    -v $(STATE):/state $(SANDBOX_IMAGE) rm -rf /state/home/sandboxes
	rm -rf $(STATE)


# see docs/makefile-notes.md#hermes

# see docs/makefile-notes.md#voices
voices:
	@voice=$$(python3 -c "import yaml;c=yaml.safe_load(open('profile/config.yaml'));print(c['tts']['piper']['voice'])"); \
	dir=$$(python3 -c "import yaml;c=yaml.safe_load(open('profile/config.yaml'));print(c['tts']['piper']['voices_dir'])"); \
	if [ -f "$$dir/$$voice.onnx" ]; then echo "piper voice $$voice: already there"; else \
	    echo "fetching piper voice $$voice into $$dir"; \
	    mkdir -p "$$dir"; \
	    uv run --no-project --quiet --with piper-tts==1.9.2 \
	        python -m piper.download_voices "$$voice" --download-dir "$$dir"; \
	fi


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
default-profile: profile-links $(DIR_LINKS) plugin-links $(HERMES_HOME)/.no-bundled-skills profile-env

$(HERMES_HOME) $(STATE)/llama-cache $(BIN_DIR) $(UNIT_DIR) $(MENU_DIR):
	mkdir -p $@

# see docs/makefile-notes.md#profile-links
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

# see docs/makefile-notes.md#dir-links
$(DIR_LINKS): | $(HERMES_HOME)
	@if [ -e $@ ] && [ ! -L $@ ]; then echo "$@ is a real directory; move it away first" >&2; exit 1; fi
	ln -sfn $(REPO)/$(notdir $@) $@

# see docs/makefile-notes.md#plugin-links
plugin-links: | $(HERMES_HOME)
	@if [ -L $(HERMES_HOME)/plugins ]; then rm $(HERMES_HOME)/plugins; fi
	@mkdir -p $(HERMES_HOME)/plugins
	@for ns in $(PLUGIN_NS); do ln -sfn $(REPO)/plugins/$$ns $(HERMES_HOME)/plugins/$$ns; done

# see docs/makefile-notes.md#profiles
profiles: default-profile $(WRAPPER)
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
	    [ "$$id" = buddy ] && plugins='$(PROFILE_PLUGIN_buddy)'; \
	    [ "$$id" = claudius ] && plugins='$(PROFILE_PLUGIN_claudius)'; \
	    : "A bundled plugin this profile never asked for is not just clutter: hermes profile"; \
	    : "create installs the catalog default: true entries into a fresh home BEFORE the repo"; \
	    : "config (with allow_lazy_installs: false) is linked over it, and the gateway then"; \
	    : "enables what it finds installed -- a write that replaces the symlink with a copy and"; \
	    : "detaches the profile. Measured on claudius, 2026-12-17 13:25:25, between two MCP"; \
	    : "discovery passes: three connectors joined plugins.enabled and the link was gone."; \
	    : "Pruning them leaves the gateway nothing to reconcile. The install record goes with"; \
	    : "them, because every plugin this stack wants is a symlink into the repo and has none."; \
	    keep_tops=''; \
	    for want in $$plugins; do keep_tops="$$keep_tops $${want%%/*}"; done; \
	    pruned=0; \
	    for entry in "$$home/plugins"/*; do \
	        [ -e "$$entry" ] || continue; \
	        base=$$(basename "$$entry"); \
	        case " $$keep_tops " in *" $$base "*) continue;; esac; \
	        rm -rf "$$entry"; pruned=1; \
	        echo "  pruned bundled plugin $$base from $$id (it would rewrite config.yaml)"; \
	    done; \
	    if [ "$$pruned" = 1 ]; then printf '{}' > "$$home/plugins/.install-metadata.json"; fi; \
	    if [ -n "$$plugins" ]; then \
	        : "namespaces, plural: claudius is linked out of trismegistos/ and the robot out of"; \
	        : "private/, so neither the mkdir nor the pruning may assume one. A missing"; \
	        : "namespace directory is what ln reports as 'no such file' naming the LEAF, which"; \
	        : "reads as a missing plugin and sends you looking in the repo for a plugin that"; \
	        : "was there all along."; \
	        for want in $$plugins; do mkdir -p "$$home/plugins/$$(dirname $$want)"; done; \
	        for ns in $$(for want in $$plugins; do dirname $$want; done | sort -u); do \
	            for entry in "$$home/plugins/$$ns"/*; do \
	                [ -e "$$entry" ] || continue; \
	                keep=0; \
	                for want in $$plugins; do \
	                    [ "$$ns/$$(basename "$$entry")" = "$$want" ] && keep=1; \
	                done; \
	                [ "$$keep" = 1 ] || { rm -rf "$$entry"; echo "  unlinked $$ns/$$(basename "$$entry") from $$id"; }; \
	            done; \
	        done; \
	        for want in $$plugins; do \
	            test -d $(REPO)/plugins/$$want || { echo "no such plugin: plugins/$$want" >&2; exit 1; }; \
	            ln -sfn $(REPO)/plugins/$$want "$$home/plugins/$$want"; \
	        done; \
	    fi; \
	    if [ "$$id" = buddy ]; then \
	        printf '%s\n' \
	          '# Written by `make profiles`. The robot reads the journal and does not write it:' \
	          '# it answers out loud in two seconds, which needs `enable_thinking: false`, and a' \
	          '# model that does not think has no business committing to a git repository. With' \
	          '# this on, the plugin registers diurnus_today and diurnus_backlog and NOT' \
	          '# diurnus_note -- withheld, not guarded: a tool that is absent cannot be called.' \
	          'read_only: true' > "$$home/diurnus.yaml"; \
	        echo "  diurnus.yaml: read_only for $$id"; \
	    fi; \
	    case " $(LOCAL_ONLY_IDS) " in \
	        *" $$id "*) \
	            $(MAKE) --no-print-directory profile-strip-credentials PROFILE_HOME="$$home"; \
	            mkdir -p $(PRIVATE_ROOT); chmod 700 $(PRIVATE_ROOT); \
	            mkdir -p $(EMPTY_ROOT); chmod 555 $(EMPTY_ROOT); \
	            sed -e '/@LOCAL_ONLY_BEGIN@/d' -e '/@LOCAL_ONLY_END@/d' bin/profile.in > $(BIN_DIR)/$$id.tmp;; \
	        *) sed -e '/@LOCAL_ONLY_BEGIN@/,/@LOCAL_ONLY_END@/d' bin/profile.in > $(BIN_DIR)/$$id.tmp;; \
	    esac; \
	    board=default; \
	    [ "$$id" = heavy ] && board='$(PROFILE_BOARD_heavy)'; \
	    [ "$$id" = claudius ] && board='$(PROFILE_BOARD_claudius)'; \
	    sed -i -e 's|@KANBAN_BOARD@|'"$$board"'|g' $(BIN_DIR)/$$id.tmp; \
	    sed -i -e 's|@HERMES_HOME@|'"$$home"'|g' -e 's|@PREFIX@|$(PREFIX)|g' \
	           -e 's|@PROJECTS@|$(PROJECTS)|g' -e 's|@PROFILE@|'"$$id"'|g' $(BIN_DIR)/$$id.tmp; \
	    chmod +x $(BIN_DIR)/$$id.tmp; mv $(BIN_DIR)/$$id.tmp $(BIN_DIR)/$$id; \
	    echo "profile $$id: config linked, plugins [$${plugins:-none}], board $$board, wrapper $(BIN_DIR)/$$id"; \
	done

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

# see docs/makefile-notes.md#gateway
enable-gateway: gateway-env
	@HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway service-status

# see docs/makefile-notes.md#gateway-env
gateway-env:
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) gateway install \
	    $(if $(FORCE),--force,--if-missing) --start-on-login --start-now
	@unit=$$(cd $(UNIT_DIR) && ls hermes-gateway-*.service | head -1); \
	    dir=$(UNIT_DIR)/$$unit.d; mkdir -p $$dir; \
	    base=$$(sed -n 's/^Environment="PATH=\(.*\)"$$/\1/p' $(UNIT_DIR)/$$unit); \
	    { echo "# Written by \`make enable-gateway\`. See docs/makefile-notes.md#gateway-env."; \
	      echo "[Service]"; \
	      echo "Environment=PATH=$(GRAFT_DIR)/node_modules/.bin:$(if $(CLAUDE_DIR),$(CLAUDE_DIR):,)$(SYSTEM_BINS):$$base"; \
	      echo "Environment=HERMES_DEFUDDLE_BIN=$(DEFUDDLE_BIN)"; \
	      echo "Environment=DO_NOT_TRACK=1"; \
	      echo "Environment=SSH_AUTH_SOCK=%t/gnupg/S.gpg-agent.ssh"; } > $$dir/10-trismegistos.conf; \
	    systemctl --user daemon-reload; systemctl --user restart $$unit; \
	    echo "gateway drop-in: $$dir/10-trismegistos.conf"


# `hermes update`-style bundled-skill syncing must never write into the repo.
$(HERMES_HOME)/.no-bundled-skills: | $(HERMES_HOME)
	touch $@

# Secrets stay out of the repo: created once from the template, never overwritten.
$(HERMES_HOME)/.env: | $(HERMES_HOME)
	install -m 600 profile/env.example $@
	@echo "fill in $@ (optional: TAVILY_API_KEY, FIRECRAWL_API_KEY)"

# see docs/makefile-notes.md#profile-env
profile-env: $(HERMES_HOME)/.env
	@added=''; \
	for key in $$(sed -n 's/^\([A-Z_][A-Z0-9_]*\)=.*/\1/p' profile/env.example); do \
	    grep -q "^$$key=" $< || { printf '%s=\n' "$$key" >> $<; added="$$added $$key"; }; \
	done; \
	[ -z "$$added" ] || echo "added to $< (fill them in):$$added"

# Tools the host-side plugins call.
defuddle: $(DEFUDDLE_STAMP)

$(DEFUDDLE_STAMP):
	npm install --silent --no-audit --no-fund --prefix $(DEFUDDLE_DIR) defuddle@$(DEFUDDLE_VERSION)
	test -x $(DEFUDDLE_BIN)
	rm -f $(DEFUDDLE_DIR)/.trismegistos-* && touch $@

# see docs/makefile-notes.md#runtime
runtime: hermes
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) pm install --tools-only --without cua-driver --without chromium
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) pm install $(addprefix --extra ,$(PM_EXTRAS))

# see docs/makefile-notes.md#memory
memory: $(MNEMOSYNE)

$(MNEMOSYNE): | profile
	HERMES_HOME=$(HERMES_HOME) $(HERMES_BIN) plugins install mnemosyne --yes-deps --no-enable
	test -f $@

graft: $(GRAFT_STAMP)

$(GRAFT_STAMP):
	npm install --silent --no-audit --no-fund --prefix $(GRAFT_DIR) @nanonets/graft@$(GRAFT_VERSION)
	test -x $(GRAFT_DIR)/node_modules/.bin/graft
	rm -f $(GRAFT_DIR)/.trismegistos-* && touch $@

# The container every agent terminal() call runs in, and the nix layer under it.
# `sandbox-base` comes FIRST in the prerequisite list and make keeps that order, so
# the base exists before the image that is FROM it. Not a prerequisite of the stamp
# itself: a phony one there would make the stamp out of date on every run.
sandbox: sandbox-base $(STATE)/sandbox-$(GRAFT_VERSION).stamp

$(STATE)/sandbox-$(GRAFT_VERSION).stamp: sandbox/Dockerfile
	$(DOCKER) build --quiet --build-arg GRAFT_VERSION=$(GRAFT_VERSION) \
	    --build-arg BASE_IMAGE=$(SANDBOX_BASE) --tag $(SANDBOX_IMAGE) sandbox
	@mkdir -p $(STATE) && rm -f $(STATE)/sandbox-[0-9]*.stamp && touch $@

# Stamped on the nixpkgs revision, under a name the sweep above does not match: this
# layer is ~500 MB and minutes to build, and a bumped RUFF_VERSION has no business
# rebuilding it.
sandbox-base: $(STATE)/nixbase-$(NIXPKGS_REV).stamp

$(STATE)/nixbase-$(NIXPKGS_REV).stamp: sandbox/base.Dockerfile sandbox/nixpkgs.rev
	$(DOCKER) build --quiet --build-arg NIX_VERSION=$(NIX_VERSION) \
	    --build-arg NIXPKGS_REV=$(NIXPKGS_REV) --file sandbox/base.Dockerfile \
	    --tag $(SANDBOX_BASE) sandbox
	@mkdir -p $(STATE) && rm -f $(STATE)/nixbase-*.stamp && touch $@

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

corpus: $(CORPUS_UNIT) $(CORPUS_WATCH) $(VAD_MODEL)

# A real file target: 885 KB fetched once, and never again on a reinstall.
$(VAD_MODEL):
	@mkdir -p $(dir $@)
	curl -sSL --fail -o $@ $(VAD_URL)
	@echo "VAD model: $@"

# One run by hand, for a card that is already plugged in.
vad-model: $(VAD_MODEL)

corpus-run: $(CORPUS_UNIT)
	systemctl --user start trismegistos-corpus.service
	@journalctl --user -u trismegistos-corpus.service -n 20 --no-pager

$(CORPUS_UNIT): systemd/trismegistos-corpus.service.in scripts/corpus.py Makefile | $(UNIT_DIR)
	sed -e 's|@REPO@|$(REPO)|g' -e 's|@CORPUS@|$(CORPUS_ROOT)|g' \
	    -e 's|@UUID@|$(RECORDER_UUID)|g' -e 's|@PYTHON@|$(HERMES_PY)|g' \
	    -e 's|@NIXBIN@|$(HOME)/.nix-profile/bin|g' $< > $@
	systemctl --user daemon-reload

$(CORPUS_WATCH): systemd/trismegistos-corpus.timer.in Makefile | $(UNIT_DIR)
	sed -e 's|@REPO@|$(REPO)|g' $< > $@
	systemctl --user daemon-reload

# Presets are read at startup: restart-model a running router when they change.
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

# see docs/makefile-notes.md#unit-dir-trismegistos-effort-servic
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

# see docs/makefile-notes.md#effort-stamp
$(EFFORT_STAMP):
	env -u PYTHONPATH python3 -m venv $(EFFORT_VENV)
	env -u PYTHONPATH $(EFFORT_VENV)/bin/pip install laya==$(LAYA_VERSION)
	rm -f $(EFFORT_VENV)/.laya-* && touch $@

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


# see docs/makefile-notes.md#hermesctl
hermesctl: $(HERMESCTL)

$(HERMESCTL): bin/hermesctl.in Makefile | $(BIN_DIR)
	sed -e 's|@HERMES_PY@|$(HERMES_PY)|g' -e 's|@WRAPPER@|$(WRAPPER)|g' \
	    -e 's|@DESKTOP_APP@|$(DESKTOP_APP)|g' \
	    -e 's|@ELECTRON_LIBS@|$(TRISMEGISTOS_ELECTRON_LIBS)|g' \
	    -e 's|@ELECTRON_SCHEMAS@|$(TRISMEGISTOS_ELECTRON_SCHEMAS)|g' $< > $@
	chmod +x $@


# see docs/makefile-notes.md#menu
menu: $(MENU)

$(MENU): menu/trismegistos.desktop.in Makefile | $(MENU_DIR) $(WRAPPER)
	sed -e 's|@WRAPPER@|$(WRAPPER)|g' $< > $@
