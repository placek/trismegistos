# trismegistos

A local coding agent in one repository: the llama.cpp router that serves the
model, a pinned [Hermes Agent](https://github.com/NousResearch/hermes-agent)
install, the `trismegistos` profile (config, soul, skills, plugins), and the
shim that decides how hard the model thinks about each turn.

**One model does almost everything.** Swift 1.5 Qwen3.8-27B plans, decides,
reviews, edits and verifies. A 421M classifier reads each turn and sets its
reasoning effort before it starts. Claude Code is the one rung above it,
reachable only after a local attempt has failed its acceptance check and only
with your explicit say-so — the model proposes, you decide, and nothing spends
your subscription quota without that. One interface — the Hermes TUI — for all
of it.

Contents: [how work flows](#how-work-flows) · [layout](#layout) ·
[requirements](#requirements) · [install](#install) · [how-to](#how-to) ·
[reference](#reference) · [troubleshooting](#troubleshooting) ·
[known limits](#known-limits)

## How work flows

```
 you ──► effort shim (127.0.0.1:8090) ── Laya reads the turn and picks medium or
            │                            xhigh, then writes it into the request
            ▼
         llama.cpp router (127.0.0.1:8088) ── one preset, one slot
            │
            ▼
      Qwen3.8-27B ── plans, keeps the gates, verifies, does mechanical work itself
            │
            │  anything bigger than a surgical edit: /delegate
            ▼
      delegate_task child ── Claude through the API, a clean context, a couple at
            │                a time; a usage limit falls back to the local model
            ▼
      the parent runs the acceptance check itself. Nothing else will.
```

- **The effort dial has to be injected.** Qwen3.8's chat template reads
  `reasoning_effort` out of `chat_template_kwargs`, and nothing in Hermes can
  put it there — a `custom_providers` entry carries no request parameters. So
  Hermes' `model.base_url` points at `effort/server.py` rather than at
  llama.cpp, and the shim adds the level on the way past. While the shim is
  down there is no model at all, which is why it is a unit and why `make check`
  treats it as a hard failure. Only `low`, `medium` and `xhigh` exist;
  llama.cpp accepts `minimal`, `high` and `max` as well and the template raises
  on them, failing the request outright rather than quietly doing less.
- **Laya chooses, by ordering and not by threshold.** Each turn becomes one
  `noul` question — is this demanding? — answered by Convai's Laya on the CPU,
  in about 200–460 ms, on its 1,024-token `typed-decisions` checkpoint. Above
  `HARD_THRESHOLD` the turn gets `xhigh`, below it `medium`. The threshold is a
  knob, not a constant: Laya's probabilities are calibrated in distribution and
  this question is out of it, which upstream says plainly in its own
  `confidence.py`. Every decision logs the probability behind it, so the way to
  set the threshold is to read those logs. See
  [tune the effort switch](#tune-the-effort-switch).
- **Delegation buys a better model; the local one stays the orchestrator.**
  `delegation` in `config.yaml` points at Claude through Anthropic's API, so a
  `delegate_task` child is an API call rather than a slot on the router — which
  is why `max_concurrent_children` is no longer pinned to the preset's
  `parallel`, and why it is kept at 2 anyway: each child spends real money and
  the parent verifies every one by hand. `fallback_providers` points back at the
  local model, so a child that hits a usage limit resolves to the orchestrator
  instead of dying. `scripts/stack.py` checks a different rule set for each
  shape, so switching back to local children is four lines and a passing suite.
  (This is the experiment ADR 0003 left open: the metered lane, with Hermes
  owning the loop and the desktop showing tokens and cost per turn.)
- **Escalation is a proposal you answer.** A child that fails its acceptance
  check leaves three moves: a tighter brief, the work inline, or
  `escalate(ticket, workdir, failure)`. That asks Laya a second question — *is
  this beyond the local model, or was the brief loose?* — about a failure that
  actually happened rather than a prediction, then puts it to you through the
  same approval gate that guards dangerous shell commands. The model cannot
  skip that gate, cannot compute around it, and a denial is final for that
  ticket. Claude Code then runs headless (`claude -p`) in the checkout, with
  the subscription credential, a scoped shell, and about six minutes. Every
  decision — yours and Laya's — appends one line to
  `$HERMES_HOME/escalation/decisions.jsonl`. See
  [escalating a failed ticket](#escalating-a-failed-ticket).
- **Multi-token prediction is on, and it earns its place.** The GGUF carries an
  MTP head that llama.cpp loads and ignores without `--spec-type draft-mtp`.
  With it, measured draft acceptance runs 0.79–0.84 at a mean accepted length
  of 2.6 — about 2.6 tokens per forward pass of the target model. Upstream never
  evaluated these files, so those are the only numbers for them; `make
  effort-verify` reproduces them.
- **Every project gets [graft](https://github.com/trailhq/graft).**
  `graft_wire(workdir)` wires it in and commits only graft's own files: a
  section in `AGENTS.md` pointing agents at the `graft` CLI,
  plus a `.mcp.json` server, hooks and a skill. Agents then query a code graph
  (`graft map`, `ask`, `callers`, `skeleton`, `grep`) instead of re-exploring
  the repo every task. It refuses rather than mix its changes with uncommitted
  work. See [use graft in your projects](#use-graft-in-your-projects).

## Layout

| path | what | lands at |
|---|---|---|
| `llama/presets.ini` | the one preset, `orchestrator` | mounted into the router container |
| `scripts/stack.py` | the settings `presets.ini` and `config.yaml` must agree on | run by `make test` and `make check` |
| `llama/image.lock` | llama.cpp CUDA image, pinned by digest | created by `make pin-llama`; commit it |
| `systemd/trismegistos-llama.service.in` | the router as a user service | `~/.config/systemd/user/` |
| `effort/` | the shim (`server.py`), Laya's question (`laya_judge.py`), the benchmark and the claim list | runs from the checkout |
| `systemd/trismegistos-effort.service.in` | the shim as a user service, on `127.0.0.1:8090` | `~/.config/systemd/user/` |
| `hermes.rev` | the Hermes commit in use | `~/.local/share/trismegistos/hermes` (git + uv venv) |
| `profile/` | `config.yaml`, `SOUL.md`, `env.example` | symlinked into the Hermes home |
| `skills/` | the house method; see the [skill index](#skill-index) | symlinked as the profile's skills root |
| `plugins/trismegistos/graft/` | `graft_wire`: wire graft into a project and commit it | namespace symlinked into the plugins dir |
| `plugins/trismegistos/escalate/` | `escalate`, `escalation_mode`, `escalation_status`: Claude Code as the rung above, after Laya advises and you confirm | namespace symlinked into the plugins dir |
| `plugins/web/defuddle/` | clean page extraction + `web_research` | namespace symlinked into the plugins dir |
| `sandbox/Dockerfile` | built, and no longer what `terminal()` runs in — `terminal.backend` is `local` ([decision 0004](docs/decisions/0004-the-terminal-runs-on-the-host.md)). Kept as the way back and as the `headless` skill's only prepared home | image `trismegistos-sandbox:local` |
| `bin/trismegistos.in` | the `trismegistos` wrapper: pinned Hermes + this home + its `.env` | `~/.local/bin/trismegistos` |
| `scripts/` | install, bump, check | — |
| `tests/` | the graft plugin and the stack consistency rules (no Hermes needed) | — |
| `docs/issues/` | specs and tickets, committed with the code | — |

State lives outside the repo: the Hermes home (sessions, memories, `.env`) is
`~/.local/state/trismegistos/home`.

`make install` symlinks the running agent's home straight into this checkout,
so editing a skill, plugin or profile file changes the live agent; `AGENTS.md`
lists what takes effect when and what to run afterwards.

`skills/` is linked as a whole root because discovery (`rglob`) will not descend
into a symlink inside one. `plugins/` is the other way round: the home's
`plugins/` is a real directory that Hermes owns, with this repo's `trismegistos/`
and `web/` namespaces linked in. A catalog install (`hermes plugins install`)
writes into that directory, and Hermes refuses a target that resolves outside
the home or is itself a symlink, so the root cannot be the link. Plugin
discovery uses `iterdir()`, which does follow a symlinked subdirectory, so the
repo's own plugins stay live-editable either way.

## Requirements

On NixOS, only what needs root stays in `configuration.nix`:

```nix
hardware.nvidia-container-toolkit.enable = true;  # GPUs for Docker via CDI
virtualisation.docker.enable = true;
programs.nix-ld.enable = true;                     # uv's managed Python 3.14 is a generic Linux binary
users.users.placek.extraGroups = [ "docker" ];
```

Everything else comes from `shell.nix` — `uv`, `git`, `node`, `make`, `curl`,
`jq`, `ripgrep`, `hf` and `aria2`. Run `direnv allow` once and the tools are on
PATH; `make effort` refuses outright when the shell is not active, because the
shim's unit bakes a library path out of it. The Hermes venv must end up on a
Python 3.14 *release*: on 3.14.0rc2 Hermes cannot build its OpenAI client (see
[troubleshooting](#troubleshooting)).

The model goes in `/srv/data/models` (override with `MODELS=`), and `make model`
downloads it. Both files come down: `…IQ3_S-mtp.gguf` is what the preset loads,
and the plain `…IQ3_S.gguf` is the one upstream actually evaluated, so
`make effort-verify` can measure one against the other.

**The display should be on the integrated GPU.** The preset loads with it on
this card — measured, 13,232 MiB of 16,303 with the display holding about 896 —
but that 896 MiB is the difference between q4_0 and having room to try q8_0.

Laya's checkpoints (~842 MB each) land in `$HF_HOME`, and `make effort` builds
`effort/.venv` with `laya` and a CUDA torch (~5.6 GB). The shim pins Laya to the
CPU: the GPU is full, and a dense 27B leaves no CPU experts to compete with.

## Install

```sh
git clone git@github.com:placek/trismegistos.git && cd trismegistos
direnv allow        # or: nix-shell
make ready          # before anything starts: flags, display, VRAM, model files
make install        # Hermes venv, profile links, sandbox image, the model, both units
make enable         # start the router and the shim now and at login (loginctl enable-linger for boot)
make check          # plugins loaded, tools visible, preset served, the effort dial real
make tui            # or just: trismegistos
```

`make ready` first is worth the minute: an unsupported llama.cpp flag is a
server that never starts, and `make install` downloads 24 GB of weights.

`make check`'s last step is the one to read. It sends a deliberately invalid
`reasoning_effort` and expects the template to refuse it. If that request
*succeeds*, the template is ignoring the value and the whole dial is doing
nothing — which no other check would notice.

### Moving over from home.nix

This replaces three things in `placek/home.nix`, which can go once `make
check` passes:

- `machines/alpha/configuration.nix`: the `services.llama-cpp.*` block, its
  `systemd.services.llama-cpp` override, and the `hermes0` firewall rules for
  port 8088. The router now listens on `127.0.0.1:8088` only, and Hermes runs
  on the host, so nothing needs a bridge rule.
- `modules/utils/hermes-agent.nix`: but see below before removing it.
- `~/.hermes/profiles/trismegistos`: the old profile. Sessions and memories there
  are not migrated; this home starts clean.

**Careful:** the brain profile's Telegram gateway (`hermes-gateway.service`,
`~/.hermes`) runs the Hermes binary that `hermes-agent.nix` installs. Removing
the module removes that binary too. Either keep the module until the brain
profile moves, or point that service at this repo's venv
(`~/.local/share/trismegistos/hermes/.venv/bin/hermes`) with its own `HERMES_HOME`.

## How-to

### Where to launch it

`trismegistos` (installed in `~/.local/bin`) is the whole entry point; `make tui`
just execs it, so it only works from this checkout while the command works
anywhere. `trismegistos desktop` opens the Electron front end instead of the
TUI, and `make desktop` is the same alias for it. `make install` also puts a
**Trismegistos** item in the desktop menu (`menu/trismegistos.desktop.in` ->
`~/.local/share/applications/trismegistos.desktop`) whose `Exec` is that same
command, which is the only way a launcher launch gets the Electron libraries and
this profile; the item Hermes installs for itself does not and cannot (see
[troubleshooting](#troubleshooting)).

**One backend, two renderers.** The TUI and the desktop app are not two agents:
`display.interface: tui` and `trismegistos desktop` both drive the same
`tui_gateway` backend, with the same profile, plugins, skills, hooks and gates,
and both clients speak the same approval RPC (`approval.pending` ->
`approval.respond`). So the two surfaces have the same *abilities* by
construction, and `make test` keeps the launch environment from drifting: the
wrapper's exports sit in a shared prologue and the `desktop` branch may only add
what a prebuilt Electron needs. What legitimately differs is how a surface
*draws* things — `/skin`, `/statusbar`, `/timestamps`, `/pet`, `/redraw` are
terminal chrome, and the desktop has its own UI instead. The classic REPL
(`--cli`, prompt_toolkit) is a third surface kept as a fallback; its approval
prompt goes through the CLI panel rather than the gateway queue, which is the
one path verified end to end today.

There is one agent and its `terminal()` runs on this host, in your own session
([decision 0004](docs/decisions/0004-the-terminal-runs-on-the-host.md)): it reaches
whatever you reach. `graft_wire` and `escalate` still scope themselves to the projects
tree — that is their own `workdir_roots`, not a filesystem boundary.

What the launch directory decides is where the agent *starts*:

```sh
cd /srv/data/projects/foo && trismegistos   # the agent starts in foo
cd ~/.config/home-manager && trismegistos   # ...or here; anywhere is a valid start now
```

Launching inside a project is worth the `cd` for two things the agent cannot
recover on its own: its working directory, and the `AGENTS.md` chain, which Hermes
reads at session start from where it was launched — that is how a project's graft
section reaches the orchestrator's system prompt.

The wrapper resolves the directory with `pwd -P` before handing it over, so the
`~/Projects` symlink and the real path do not become two spellings of one tree. It no
longer clamps a launch outside `$(PROJECTS)` to the tree root; that clamp was there for
the bind mount, and under the host backend it was the reason a session could not see the
checkout it was launched from. Setting `terminal.cwd` in `config.yaml` is still the
wrong way to get a default: an explicit key there *overrides* the launch directory,
which would take the per-project behaviour away.

### Get a change made

Ask for it in the TUI. The orchestrator does mechanical work itself (commits,
moving files, surgical edits); anything bigger goes through the `delegate`
skill, which you can also start with `/delegate`. What to expect:

1. It writes a brief: goal, where, the exact acceptance command, "touch nothing
   outside …". No acceptance command means it writes the failing test first
   (`/tdd`).
2. A `delegate_task` child takes the brief with a fresh context, on the same
   model, one at a time.
3. The orchestrator runs the acceptance command itself. The child's report is a
   claim; only that run is evidence.
4. If the child fails, there is no next rung. The orchestrator either retries
   with a tighter brief or does the work inline, and tells you which — and if
   neither fits in a context, it hands the task back rather than grinding.

### Use graft in your projects

Ask for it, or let the orchestrator call `graft_wire` when it starts work in a
project that has no wiring. At the repository root it runs

```sh
graft init --no-global --no-statusline --no-build --agents agents claude
graft build
```

and commits only the files graft wrote, as "Wire in graft": the fenced section
in `AGENTS.md`, `.mcp.json`, `.claude/settings.json` (hooks), `.claude/helpers/`,
`.claude/skills/graft/`, and the `.gitignore` / `.ignore` entries for `graft/`.
The graph itself, `graft/`, is a local cache and stays out of git; every graft
query refreshes it from the working tree, so there is nothing to rebuild by
hand. `graft_wire`'s output says what happened.

It only wires git checkouts under `claude.workdir_roots`, and it skips (and
says why) when a file graft would write has uncommitted changes or a merge or
rebase is in progress; commit or stash those and the next task wires it. Your
other staged or unstaged work is never part of the wiring commit. If `init`,
`build` or the commit fails, graft's changes are rolled back and that repo is
not tried again until Hermes restarts.

- **Who uses it how.** Hermes reads the `AGENTS.md` chain when a session
  starts, so delegated children follow graft's section at once;
  the orchestrator session that triggered the wiring picks it up next session.
  Claude Code loads `.mcp.json`, the hooks and the skill on its own in `-p`
  runs; `mcp__graft` in `claude.allowed_tools` lets it call the tools.
- **Wire a project by hand** (e.g. one you only work on outside the harness):
  run the two commands above in its root with `trismegistos`'s PATH and commit
  what they wrote.
- **Turn it off:** `enabled: false` in `$HERMES_HOME/graft.yaml`. To unwire
  a project, `graft uninstall -y --no-global` in it and commit.
- **No telemetry:** the `trismegistos` wrapper sets `DO_NOT_TRACK=1` and the agent's
  terminal inherits it, so graft sends no usage pings. Its daily npm version check
  still runs.
- **The LLM layer is not used:** `graft build --deep` (concept nodes and
  per-symbol summaries) needs a provider key and is left off; the structural
  graph is free and deterministic.

### Tune the model

One model on the GPU: Swift 1.5 Qwen3.8-27B, `IQ3_S` with the MTP head
(12.12 GB), in the `orchestrator` preset. It plans, triages, writes the ticket and
verifies what comes back. It is no longer what `delegate_task` children run on —
`delegation` points at Claude Sonnet 5 through Anthropic's API (see above) — but it
is still where a child lands when that call fails, through `fallback_providers`.

- **128k context, KV cache at q4_0.** Qwen3.8 is hybrid — 16 of its 64 layers
  are full attention, the other 48 linear — so only those 16 grow with the
  context: 4 KV heads at head_dim 256, 32,768 elements per token. Measured, the
  whole thing sits at 13,232 MiB of 16,303. At q8_0 the KV alone is 3,653 MiB
  for 110k, leaving about 1,092 MiB: tight rather than impossible, and worth a
  try once the display is off this card.
- **Multi-token prediction.** `spec-type = draft-mtp`, `spec-draft-n-max = 2`.
  Without the flag llama.cpp loads the MTP tensors and ignores them.
  `make effort-verify` reports the acceptance rate it is actually getting.
- **Nothing sets layer placement.** A dense 27B has no experts to move, so
  `--fit` either fits it or does not, and `fit-target` (1024 MiB) is the
  headroom left over. Any `n-gpu-layers`, `cpu-moe` or `n-cpu-moe` makes
  `--fit` step aside; `make test` refuses them.
- **Two separate reasoning controls.** `reasoning-effort` sets how deeply the
  model thinks, and the shim overrides it per request. `reasoning-budget`
  (8192) is a hard truncation cap that ends a reasoning loop. Different axes;
  both apply.
- **Sampling is carried over and unverified.** `temperature` 0.7, `top-p` 0.95,
  `top-k` 20 are Poolside's numbers for the model this replaced. Check Qwen's
  own recommendation before reading anything into a quality result.

After changing the preset:

```sh
make test      # presets agree with config.yaml (scripts/stack.py)
make install   # restarts the router with the new presets
make check     # the router accepted every key, the model loaded, its real context, free VRAM
```

`make test` refuses what would only fail at runtime: a `context_length` in
`config.yaml` that differs from the preset's `ctx-size`, a context below
Hermes' minimum, a `delegation.max_concurrent_children` that differs from the
preset's `parallel`, a hand-set layer count that switches `--fit` off, K and V
caches of different types (the official CUDA image has flash-attention kernels
only for matching ones), and any `base_url` that does not name the effort
shim's port — that last one costs nothing at runtime and silently turns the
effort dial into the preset's server-wide default. `make check` adds what only
the running router knows: it ignores preset keys it does not recognise, with
only a log line, so `make check` compares its echo of each preset with the file.

### Tune the effort switch

The unit runs `EFFORT=auto`, with Laya choosing. To drive it by hand:

```sh
systemctl --user stop trismegistos-effort
EFFORT=medium make effort-run        # or xhigh, or low; foreground, logging each decision
```

Every request logs the decision and the number behind it:

```
effort=medium (P(hard)=0.369 < 0.5)
effort=xhigh (P(hard)=0.589 >= 0.5)
```

**The 0.5 is a placeholder, not a calibration.** Those two readings are a typo
fix and a refactor-with-schema-migration: 0.22 apart, with the default
threshold happening to land between them. That is an ordering, and ordering is
all Laya's probabilities give you out of distribution — upstream's own
`laya/confidence.py` says the checkpoints are over-confident as shipped and
that calibration does not transfer. Collect a few dozen lines from
`make effort-logs`, find where your turns actually split, and set
`HARD_THRESHOLD` there.

Settings, as environment in `systemd/trismegistos-effort.service.in`:

| variable | default | what |
|---|---|---|
| `EFFORT` | `auto` | `auto`, or a fixed `low` / `medium` / `xhigh` |
| `HARD_THRESHOLD` | `0.5` | P(hard) at or above which a turn gets `xhigh` |
| `LAYA_CHECKPOINT` | `typed-decisions` | 1,024-token context; the repo root's is 512 |
| `EFFORT_PORT` | `8090` | must match `base_url` in `config.yaml` |
| `LLAMA_URL` | `:8088` | the router behind the shim |

A fixed `EFFORT` needs nothing but the standard library, so a shim used purely
for A/B measurement does not need the venv at all. Laya costs about 200–460 ms
per turn on the CPU, plus roughly 16 s once for the cold preload.

### Escalating a failed ticket

Nothing escalates on its own. The sequence, once a `delegate_task` child has failed a
ticket's acceptance check:

1. The orchestrator parks the failure (`git stash push`) — `escalate` never looks at the
   tree, so Claude Code starts from the base the child was given.
2. It calls `escalate(ticket, workdir, failure=…)`. `failure` is required: the question
   Laya is asked is *"the local model already failed this — is the task beyond it, or was
   the brief loose?"*, and without the failure output that degenerates into predicting
   failure from a description, which is what the judge deleted in `bedf95b` could never do
   reliably.
3. **You get an approval prompt** naming the ticket and carrying Laya's probability.
   Denying costs nothing. Approving runs `claude -p` in the checkout.
4. The orchestrator runs the ticket's acceptance command itself afterwards. Claude Code's
   report is a claim on exactly the same terms as a child's.

The policy is a tool, not a slash command — the `/routing-mode` skill that used to drive
it went with the routing. Ask the agent for a mode and it calls `escalation_mode(mode=…)`,
which holds for the conversation and defaults to `auto`:

| mode | what it does |
|---|---|
| `local` | escalation refuses before Laya is even asked; a failed child comes back to you |
| `auto` | Laya advises, you confirm (every session starts here) |
| `claude` | Laya is skipped, you still confirm |

No mode spends quota without your say-so — `claude` means *stop consulting the
classifier*, not *stop asking me*. `escalation_status()` reports the mode and whether a
limit lockout is in force.

Settings live in `$HERMES_HOME/escalate.yaml` over the defaults in
`plugins/trismegistos/escalate/settings.py`. The two worth knowing:

| key | default | what |
|---|---|---|
| `allowed_tools` | scoped `Bash(...)` rules | **Nothing here is sandboxed any more** — the orchestrator's own `terminal()` runs on the host too ([decision 0004](docs/decisions/0004-the-terminal-runs-on-the-host.md)), so this list is the only thing narrowing what the escalated run can do, not a second-best next to a container. A bare `Bash` entry would hand over a full host shell, so the default lists only the commands an acceptance check needs — and not `git push` |
| `timeout_s` | 380 | Hermes abandons a tool call at 420 s **without killing the subprocess**, so a longer cap would leave `claude` editing the tree as an orphan while the model is told it timed out. See [known limits](#known-limits) |

Reading the decisions back:

```sh
jq -r '[.ts|todate, .decision, (.p_beyond|tostring), .ticket] | @tsv' \
    ~/.local/state/trismegistos/home/escalation/decisions.jsonl
```

A refusal at a high `p_beyond` and a confirmation at a low one are both calibration
evidence. That file is the only way `BEYOND_THRESHOLD` ever stops being a guess.

### Change a skill, plugin or the profile

The checkout is live (see `AGENTS.md`), so after touching `skills/`,
`plugins/` or `profile/`:

```sh
make test            # the graft plugin and the stack-consistency rules
make check-offline   # plugins load in the pinned Hermes, tools in the coding toolset, profile wired
```

A new skill goes in `skills/<name>/SKILL.md` with `name` matching the
directory; add it to the [skill index](#skill-index). `AGENTS.md` covers the
discovery traps.

Skills the agent writes for itself go elsewhere: `skills.create_dir` aims
`skill_manage` at `skills/.curated/`, which is gitignored and stays out of the
skill index (`skills list` shows them with `.curated` as their category). The
curator owns their lifecycle — inactivity-triggered at session start, it moves
one from active to stale (14d) to `skills/.archive/` (30d), and never deletes:

```sh
trismegistos curator status            # managed vs unmanaged, who is going stale
trismegistos curator ledger            # every skill mutation, with before/after hashes
trismegistos curator rollback <id>     # undo one
```

It only touches skills carrying `created_by: agent` in `skills/.usage.json`, so
the hand-authored ones above are out of its reach however long nobody loads
them. Promoting a curated skill into the repo means moving it to
`skills/<name>/` **and** `trismegistos curator pin <name>` — the marker lives in
`.usage.json`, not in the path, so without the pin the curator will archive a
now-tracked directory the moment it goes 30 days unused.

### Update Hermes, graft or the llama.cpp image

```sh
make bump                # Hermes to origin/main; kept only if `make check` passes, else rolled back
make bump REV=<sha>      # a specific commit; commit hermes.rev afterwards
make pin-llama           # re-resolve the llama.cpp image tag to a new digest; commit llama/image.lock
```

Graft is pinned by `GRAFT_VERSION` in the `Makefile`, once for both places it is
installed: change it, `make install` (reinstalls it on the host and rebuilds the
sandbox image), then `make check`, which fails if either copy differs from the pin.
Both copies now run on the host — Hermes' terminal and Claude Code share each
project's `graft/` cache — so the image's copy matters only for a flip back to
`backend: docker`, and the pin keeps it from drifting in the meantime.

Use `make bump`, not `hermes update`: the checkout is detached at the pinned
commit, and `bump` re-runs the plugin checks against the new build before
keeping it. After a bump, re-check the two facts this profile relies on: that
`delegate_task` children still take a `provider`/`base_url` override, and that
plugin handlers still receive `session_id` as a keyword argument.

**Plugin dependencies survive a bump, but only because the installer puts them
back.** A plugin installed from the catalog declares Python packages, and Hermes
records them as pm "members" in `$HERMES_HOME/installs/<id>/facts.json` — never in
`uv.lock`. The venv sync is `uv sync --frozen`, which prunes everything the lockfile
does not name, so it takes those packages with it; upstream re-applies them after its
own `hermes update`, which is exactly the command this profile does not use. So
`scripts/hermes-install.sh` runs `hermes pm repair` after the sync, and both paths to
it pass `HERMES_HOME` (repairing against the default `~/.hermes` would record this
install's dependency state in the wrong home). A repair failure is not fatal — `make
check` is what proves every plugin still loads, and a failed check is what rolls the
bump back — so read `make check` rather than the install log. `make test` holds both
rules.

## Reference

### Make targets

```
make ready          can this box run it? llama.cpp flags, display, VRAM, model files
make install        build/link everything (idempotent); after editing presets.ini it restarts the router
make model          download both Qwen3.8 GGUFs (part of install)
make graft          install the pinned graft on the host (part of install)
make effort         build the shim's venv and its unit (part of install)
make enable|disable start/stop the router and the shim now and at login
make restart        after `make install` regenerated a unit (new GPU_ARGS, MODELS, image)
make status         both services, served presets, whether the shim is answering
make logs           follow the router and the shim
make effort-run     run the shim in the foreground (EFFORT=xhigh|medium|low|auto)
make effort-logs    context, KV size, MTP acceptance and effort decisions
make effort-verify  measure what effort/README.md claims
make check          the installed stack is wired: profile, plugins, host tools, router, the dial
make check-offline  the same without the router and the shim
make tui            open the agent (same as `trismegistos`)
make desktop        the Electron desktop app (alias for `trismegistos desktop`)
make menu           re-write the desktop menu item (part of `install`)
make test           unit tests, no Hermes needed
make bump [REV=…]   move Hermes, kept only if `make check` passes
make pin-llama      pin a new llama.cpp image digest
make uninstall      remove the units, wrapper, menu item, links and the Hermes install; PURGE=1 also deletes the state
```

### Skill index

Invoke any of them as `/<name>`. What each one *is* — rule skill, procedure or
orchestrator — and who owns which concern: [`skills/README.md`](./skills/README.md).

| skill | what it is for |
|---|---|
| `delegate` | brief, run and verify implementation work bigger than a surgical edit |
| `ship` | run a feature end to end: grill, spec, tickets, failing tests, implement, verify, document |
| `implement` | implement a piece of work from a spec or tickets |
| `tdd` | test-first, red-green-refactor |
| `method` | which skill to reach for: the three shapes, the act-to-rule index, what starts itself and what needs your yes |
| `verify` | evidence before claiming anything is done, fixed or passing |
| `diagnose` | the diagnosis loop for hard bugs and performance regressions |
| `refactor` | behaviour-preserving refactoring in small test-gated steps |
| `review` | review changes since a fixed point against the repo's standards and the spec |
| `security` | standing security rules: classifying and storing secrets, rotating after exposure, planning security in a spec, personal data and GDPR |
| `threats` | threat-model a diff: injection, secrets, trust boundaries, dependencies |
| `perf` | performance work: baseline, budget, one change per measurement |
| `scratch` | where throwaway scripts, extracts and harnesses live, how they are named, and when they die |
| `branching` | git discipline: base branch check, feature branch, atomic commits, `--no-ff` merge with a work summary |
| `setup` | how a project runs: Nix file for tools, `.envrc` to enter, `.env` for secrets, Makefile for every action |
| `sources` | how facts reach the work: web, code graph, API, database, file, document — trust, primary sources, citation |
| `headless` | drive a headless browser (playwright-cli) as the UI seam for browser-facing projects |
| `conflicts` | resolve an in-progress merge or rebase |
| `research` | investigate against primary sources, save the findings as Markdown |
| `grill` | a relentless interview to sharpen a plan, one round of questions at a time |
| `issues` | how `docs/issues/` is laid out: fields, `Status:` values, claiming, finding work |
| `spec`, `tickets` | turn a conversation into a spec, or a spec into tracer-bullet tickets in `docs/issues/` |
| `triage` | move `docs/issues/` issues through triage and write agent-ready briefs |
| `wayfinder` | plan work too big for one session as an epic of decision tickets |
| `prototype` | a throwaway prototype to answer a design question |
| `design`, `deepen` | deep-module vocabulary; find and grill deepening opportunities |
| `domain` | sharpen the domain model, `CONTEXT.md` and ADRs |
| `docs` | keep `docs/` navigable: state, decisions, task log, findings, runbooks, one home per fact |
| `handover`, `report`, `questionnaire` | a handoff for another agent, a plain-language report, a questionnaire for someone else |
| `rephrase` | re-pitch a message that did not land |
| `authoring` | how to write skills, `AGENTS.md` and other agent-facing documents |

## Troubleshooting

| symptom | cause and fix |
|---|---|
| `make hermes` fails with `Failed to parse uv.lock` | `uv` is too old; use 0.12 or newer |
| the TUI cannot reach a model at all | the shim is down and `config.yaml` points at it: `systemctl --user status trismegistos-effort`, then `make check` |
| the shim answers but every request hangs | a response with neither `Content-Length` nor chunked framing; `make check` names this one explicitly |
| every request fails with `Unexpected reasoning effort` | something set a level outside `low`/`medium`/`xhigh` — llama.cpp accepts `minimal`/`high`/`max` and Qwen's template raises on them |
| `make effort` refuses with `TRISMEGISTOS_WHEEL_LIBS is unset` | run it inside the nix shell (`direnv allow`): the unit bakes that path in so torch can find `libstdc++` without a shell |
| the shim starts but Laya never loads | `effort/.venv` is half-built; `rm -rf effort/.venv && make effort` rebuilds it from the stamp |
| `make effort-logs` shows no `draft acceptance` lines | MTP is not running: check `spec-type = draft-mtp` survived in the preset and that `make ready` still lists the flag |
| a one-shot run fails with `_eval_type() got an unexpected keyword argument 'prefer_fwd_module'` | the Hermes venv is on Python 3.14.0rc2; remove `~/.local/share/trismegistos/hermes/.venv` and `.trismegistos-rev` there, then `PYTHON=3.14.<n> make hermes` with a release version |
| the router log shows the orchestrator failing to allocate its KV cache, or `make check` says it failed to load | too little VRAM for the context at load time: close what holds VRAM and `make restart`; otherwise lower `ctx-size` and `model.context_length` together (at least 64000), or set both cache types to `q4_0` |
| `make check` says the router ignored a preset key | a typo, an option this llama.cpp image lacks, or an alias of the option's long name; the router only logs a warning and runs without it |
| `make check` says the orchestrator's slot context differs from `context_length` | the preset and `config.yaml` disagree, or `parallel` split the context; `make test` names which |
| a delegated task fails instantly, or answers like the local model | `ANTHROPIC_API_KEY` is absent from `$HERMES_HOME/.env`, so the child's first turn fails and `fallback_providers` resolves it to the orchestrator — which looks like a weak child rather than a missing key. `make check` does not catch it: the key is profile state, not repo state |
| Claude Code is skipped although its limit has reset | the lockout came from the fallback or a misread reset; see [handle a Claude Code limit](#handle-a-claude-code-limit) |
| `trismegistos desktop` dies with `libnspr4.so: cannot open shared object file` | the wrapper was generated outside the nix shell, so it baked no library path: `direnv allow && make wrapper`. electron-builder packages a prebuilt, generic-FHS Electron and NixOS has none of its 26 GTK/NSS/X11 libraries on any default path — nix-ld resolves the *interpreter*, which is why the error names a library and not the loader. The wrapper hands them over for the `desktop` subcommand only |
| the desktop app opens on **"Set up Hermes Desktop"**, offering to install to `$HERMES_HOME/hermes-agent` | it could not find a backend, because the pinned install is under `$(PREFIX)` and Desktop looks in the profile home. **Do not pick "Install Hermes locally"** — that builds a second, unpinned Hermes with its own venv, outside `hermes.rev`, `make bump` and the pm-recorded plugin dependencies. The wrapper now exports `HERMES_DESKTOP_HERMES_ROOT`, which `resolveHermesBackend` honours before any bootstrap; re-run `make wrapper` if you still see the screen |
| the **menu entry** for Hermes Desktop does nothing | expected, and not fixable in place: `hermes desktop` installs `com.nousresearch.hermes.desktop` (plus a hidden `hermes.desktop` alias for old taskbar pins) with `Exec=` pointing at the pm venv's `hermes`, which bypasses the wrapper — no libraries, no `HERMES_HOME`, no `.env` — and it **rewrites both files on every launch**, so an `Exec=` edited into them does not survive. Use the **Trismegistos** item instead: `make menu` writes a third entry, which Hermes never touches, with `Exec=~/.local/bin/trismegistos desktop` |
| the **Trismegistos** menu item is missing, or its icon is generic | `make menu` (it is part of `make install`, so this only happens if the file was deleted or `BIN_DIR`/`MENU_DIR` moved). The icon is the themed name `hermes`, which resolves through the copy `hermes desktop` puts in `~/.local/share/icons/hicolor`; if that tree was cleared the item still launches, just with a placeholder |
| the desktop app starts, then logs `Could not dlopen native EGL: libEGL.so.1` | the same cause one layer down: ANGLE dlopens EGL at runtime, so it never appears in `ldd`. `libglvnd` covers it, and the wrapper includes it |
| a skill does not show up in `trismegistos skills list` | a symlink inside `skills/`, a `name` that differs from its directory, or invalid frontmatter; see `AGENTS.md` |
| `graft_wire` says `skipped — uncommitted changes in files graft writes` | commit or stash those files (`AGENTS.md`, `.mcp.json`, `.gitignore`, `.claude/…`), then call it again |
| `graft_wire` says `failed` | the reason names the step (`init`, `build`, or the commit, e.g. a pre-commit hook); fix it and restart Hermes, since a root that failed once is not retried in that process |
| `make check` fails on `graft (host)` (or `graft (sandbox)` under `backend: docker`) | a copy is missing or not at `GRAFT_VERSION`; `make install` |
| `make check` fails on `host checkers` | `ruff`/`pyright`/`gitleaks` are not on the agent's PATH; declare them in the login environment, not just `shell.nix` ([decision 0004](docs/decisions/0004-the-terminal-runs-on-the-host.md)) |
| Claude Code never calls graft's tools | the project is not wired (no `.mcp.json`), or `mcp__graft` is missing from `claude.allowed_tools` |

## Known limits

- **Nothing here measures quality.** Upstream published KLD for this quant at a
  512-token context and says plainly that it "does not establish quality at 32K
  or longer contexts". The file the preset loads is the MTP variant, which is
  `"evaluated": false` with a null KLD — the numbers belong to its plain
  sibling. The draft-acceptance and throughput figures in `effort/README.md`
  are speed, not correctness.
- **The effort threshold is not calibrated.** `HARD_THRESHOLD` is 0.5 because
  two samples happened to fall either side of it. Laya's absolute
  probabilities do not transfer to this question; only the ordering does. Until
  the logs say otherwise, treat a `medium` verdict as a guess that happens to
  be cheap.
- **Outcomes are no longer recorded.** The ledger went with the routing, so
  nothing accumulates labels: there is no `make report`, and the only evidence
  about the effort switch is what `make effort-logs` happens to still hold.
  Calibrating either threshold properly means recording outcomes again, which is
  `docs/issues/ledger/01-record-outcomes.md` — note that the hard part there is not the
  file but who writes a row, since the acceptance verdict exists only in the
  orchestrator's head.
- **An escalated run gets about six minutes.** Hermes abandons a sequential tool call at
  420 s (`agent/tool_executor.py`) and the exemption list is a hardcoded frozenset that a
  plugin cannot join — and past the deadline it tells the model the tool timed out
  **without killing the subprocess**. So `escalate` caps `claude` at 380 s to guarantee the
  subprocess dies first; a longer cap would leave it editing the checkout as an orphan
  while the orchestrator, told it timed out, asks to retry. Making long runs possible
  means making `escalate` non-blocking with polling, which is
  `docs/issues/escalation/01-non-blocking-escalation.md`.
- **Nothing is sandboxed.** `claude` is a subprocess of Hermes on the host with your
  user's privileges, and since [decision 0004](docs/decisions/0004-the-terminal-runs-on-the-host.md)
  so is the orchestrator's own `terminal()`. `allowed_tools` scopes the shell the
  escalated run is handed, but that is an allow-list of command patterns, not
  confinement, and the orchestrator has no such list. The blast radius is this user's
  whole account either way; the approval gate is what stands in front of it — more than
  the quota does.
- **The escalation threshold is a guess, and a weaker one than the effort dial's.**
  Measured separation on `beyond_local` was 0.476 against 0.570 — 0.09 apart, versus 0.22
  for the effort question, with both sitting near 0.5. Asking after an observed failure
  makes it a much easier question than predicting one, and the confirmation gate means a
  wrong answer costs you a prompt rather than quota. Only `decisions.jsonl` retires the
  guess.
- **The gate has bypasses, all human-initiated.** `/yolo`, `HERMES_YOLO_MODE` and
  `approvals.mode: off` each turn the approval gate into an auto-approval. `make test`
  refuses the last one; the other two are session-scoped and deliberate. And because
  `$HERMES_HOME/config.yaml` is a symlink into this repo, which the agent's own terminal
  can write, the agent can in principle edit the config that governs its own gate. That
  is the price of the repo being both the workspace and the configuration — and the host
  backend removed the one obstacle that used to be in the way, namely that
  `$HERMES_HOME` was not mounted.
- **The limit wording has still never been seen.** `LIMIT_PATTERN` and the reset shapes
  were written against the interactive CLI; the `-p` wording is undocumented. The first
  real limit hit writes its raw text to `$HERMES_HOME/escalation/lockout.json`, which is
  the only way the parser ever gets corrected from evidence.
- **The shim is a single point of failure.** `config.yaml` points at it, so
  while it is down Hermes has no model. It restarts on failure and `make check`
  fails loudly, but there is no bypass that keeps the dial.
- **Sampling is inherited, not chosen.** `temperature`, `top-p` and `top-k` are
  the previous model's recommended values, carried over unverified.
- **One slot, so no fan-out.** Delegated children run on the orchestrator's
  own model in its single slot, so `delegation.max_concurrent_children` is 1:
  fan-out skills (`review`, `research`) run their children in sequence.
- **Graft's wiring reaches the orchestrator's own system prompt only from its
  next session** (Hermes reads `AGENTS.md` at session start); delegated runs
  see it at once.
- **The escalated run's gate has only been proven headlessly.** The approval
  prompt renderer was verified against the CLI path; the TUI path
  (`display.interface: tui` routes through `tui_gateway`) was to be confirmed
  by a throwaway probe plugin, deleted 2026-10-21 with that verification
  item still open in `docs/issues/escalation/spec.md`. It is now
  `docs/issues/escalation/02-prove-the-tui-gate.md`, which asks for a test rather than
  another throwaway. `escalate` fails closed, so the risk is not an ungated run
  but escalation being quietly dead in the one interface the profile uses.

## Credits

Most skills are near-verbatim copies of [Matt Pocock's skills](https://github.com/mattpocock/skills)
(MIT, see `skills/LICENSE.mattpocock`), adapted to track issues as markdown in
`docs/issues/`; they came here from `placek/skills`.
