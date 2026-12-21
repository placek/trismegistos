---
title: Makefile notes
type: finding
status: confirmed
updated: 2026-12-17
tags: [makefile, nix, systemd, traps]
---

# Makefile notes
Why the rules in `Makefile` are shaped the way they are. Each section is named after
the target or variable it explains, and the Makefile carries a one-line pointer back.
Most of this is a trap somebody already fell into; that is why it is written down
rather than left to be rediscovered.

## projects

`PROJECTS`

The projects tree, and the one writable directory the sandbox container can see. Must
agree with terminal.docker_volumes in config.yaml and with workdir_roots in both plugins
(make test checks). ~/Projects is a symlink to it; the real path is what gets mounted and
what git and a delegate_task child agree on, so the real path is what the wrapper hands
the container. Decision 0005 adds a read-only slice of the operator's home beside it --
this stays the only tree the agent can write.

## effort-low-port

`EFFORT_LOW_PORT`

A SECOND shim, same effort/server.py with EFFORT pinned to low, for the mail and
calendar profiles. Reading an agenda is not a reasoning problem, so asking Laya per turn
spends a 421M classifier call on a question whose answer never changes.

Two processes rather than one shim with a per-request rule, and the question was asked
properly before answering it: the shim CAN distinguish, by the model name, because
custom_providers is per-profile config and the name is in every request body. It would
cost a rename step (llama.cpp answers `model 'orchestrator-low' not found`, measured) and
a relaxation of the rule that every model a local provider lists is a real preset
(scripts/stack.py). It was rejected on failure mode: a wrong mapping would route these
profiles to the default policy SILENTLY, and the template's own default when nothing
names a level is xhigh -- the most expensive, not the least. A second unit fails loudly
instead, and costs nothing, because a fixed-effort shim needs no venv at all.

## effort-explore

`EFFORT_EXPLORE`

Off-policy exploration, baked into the effort unit (ledger ticket 03). 0 = off, which
is the default because an explored turn runs REAL work at the non-greedy effort: a hard
task can fail because of the experiment rather than the model. `make install
EFFORT_EXPLORE=0.1` turns it on and restarts the shim; read the off-policy column in
`make report`, never the on-policy rate, to judge what it bought.

## pm-extras

`PM_EXTRAS`

Extras of the pm-managed venv, which is the one a session imports from. Separate from
HERMES_EXTRAS below: that one syncs $(PREFIX)/hermes/.venv, and a running session never
reads it.
anthropic    -- the SDK delegated work runs on (delegation.provider in config.yaml).
trace-upload -- pm pairs it with anthropic; refusing it refuses both.
voice        -- the chained voice chat's STT half: faster-whisper + av, and the
sounddevice/numpy pair the `audio-io` extra anchors. `stt-whisper`
alone would carry the model but not the mic, and with
security.allow_lazy_installs off speech/voice/mode.py's
ensure_import("audio-io") is refused rather than fetched.
piper        -- the TTS half (tts.provider: piper). Hermes pins piper-tts here, so
this is also what `pm.available("piper")` and the `hermes tools`
post-setup hook mean by the provider being installed; tts_tool's
_import_piper has no lazy-install feature of its own.
telegram      -- python-telegram-bot, for platforms/telegram in plugins.enabled. The
adapter's check_telegram_requirements() does try
pm.ensure_import("telegram") itself, but that path is closed here:
security.allow_lazy_installs is off, so a gateway without this extra
reports the platform unavailable rather than installing the SDK.
`messaging` would bring Discord and Slack too; this is the narrow one.

## hermes-extras

`HERMES_EXTRAS`

uv extras of the Hermes venv, synced at install and bump.
ddgs      -- keyless search backend (web/ddgs in config.yaml).
anthropic -- the SDK the delegated worker runs on (delegation.provider in
config.yaml). Declared here rather than fetched on demand: with
security.allow_lazy_installs off, the adapter's own ensure_import("anthropic")
is refused and the first delegated turn dies on an ImportError.

## private-ns

`PRIVATE_NS`

plugins/ is NOT a whole-dir link: `hermes plugins install` refuses a target whose
resolved path leaves the home, or that is itself a symlink (pm/publication.py), so
linking the root blocked every catalog plugin. The namespaces this repo owns get
linked in individually instead; catalog installs land beside them.
`private` is excluded, and that exclusion is the confidentiality restriction. It holds
the mail and calendar plugins, which go into ONE named profile each and must not be
discoverable from the default profile -- discovery is a wildcard over this directory
(plugins_discovery.py scans <home>/plugins), so a namespace listed here is a namespace
every session can see. The `profiles` target links them in one at a time instead.

## profile-soul-buddy

`PROFILE_SOUL_buddy`

Which kanban board each profile works: the one, `default`, shared by the orchestrator,
`claudius` and `heavy`. `buddy` has none.
buddy's personality is buddy's, not a fork of it. One file, in the project it belongs to:
a copy here would be a second Polish voice to keep in step, and the two would drift on the
first correction. `make check` fails if the path stops resolving, so a moved repo is loud
rather than a profile with no personality.

NOTE: that file describes a body -- a display, two servos, a speaker. True when this
profile serves the robot through buddy's bridge; not true in a bare TUI session. If this
is ever used as a desk companion rather than the robot's brain, that is the line to change.

## private-skills

`PRIVATE_SKILLS`

The skills a local-only profile may see. Not "all of them minus the irrelevant": these
three and nothing else, because a profile that reads the operator's mail should not be
carrying instructions about shipping branches. `private-data` is the one that exists for
this posture; `scratch` is where a throwaway file goes; `verify` is evidence before
claims, which matters most where the claim is about somebody's correspondence.

`hermes profile create` seeds `autonomous-ai-agents` even under --no-skills, which is
neither needed nor relevant here, so the set below is applied as a replacement.

## check-host

`check-host`

======================================================================================
The model and the effort dial

What each claim behind this setup is worth, and which are measured rather than
assumed, is in effort/README.md.
======================================================================================

## desktop

`desktop`

The Electron desktop app, as an alternative front end to `make tui`, and like `tui`
only an alias: `trismegistos desktop` is the real entry point and carries the fix
itself, because that is the command anyone actually types. The wrapper hands the
prebuilt Electron the libraries NixOS does not give it; see bin/trismegistos.in and
shell.nix for why they are needed at all.

The desktop entry `hermes desktop` installs still will NOT work: its Exec names the
pm venv's hermes directly, so it bypasses the wrapper and gets neither those
libraries nor HERMES_HOME and .env. Point its Exec at $(WRAPPER) if you want the
menu item.

## desktop-build

`desktop-build`

The packaged Electron app the menu item launches. `make menu` installed a launcher for
it from the first commit; nothing ever built it, which worked only because the build
predated this profile. Its node_modules and artifacts live in the pinned checkout, so
PURGE=1 took them -- and a launch cannot rebuild them, because with
security.allow_lazy_installs off the node-dependency step refuses ("Workspace
dependencies are stale or missing and lazy installs are disabled; run an explicit
build/update"). A menu click then did nothing at all, with no window and no error.

--build-only is that explicit request, and builds without opening a window. Through
$(WRAPPER), not hermes directly: the wrapper's `desktop` branch carries the GTK/NSS
library path a prebuilt Electron cannot find on NixOS. 31 s from clean node_modules.

## reset

`reset`

Reload what Hermes reads. `profile/config.yaml` and `SOUL.md` are symlinks into this
repo, so an edit is on disk the moment it is saved -- and a running agent never sees
it: the gateway loads the profile once at startup, which is why that file's own
comments say "take effect next session". The same restart is what picks up a venv
generation `make runtime` repaired ("Restart Hermes to use the repaired dependency
environment"), and what a newly filled TELEGRAM_BOT_TOKEN needs before the platform
starts.

Through `profile` first, so a config.yaml that Hermes detached by rewriting it (see
AGENTS.md) is relinked before the gateway reads it -- otherwise a reset reloads the
detached copy and nothing in this repo has any effect. That also runs `profile-env`.

`gateway stop` and `gateway ensure` are both idempotent and both exit 0 with nothing
to do, so this is safe where no gateway is running. `ensure` starts a DETACHED runtime
and reports ready only once it is (exit codes: `gateway ensure --help`). It is the
supported form here because this profile's gateway is not a systemd service, so
`gateway start`/`restart` would find nothing to act on.

NOT the router or the shim: those read llama/presets.ini at start and are $(UNITS), so
a preset change wants `make restart` instead. `make check` proves the pair agree.
`gateway stop` REFUSES while a session is mid-turn, and that refusal is correct: a
reload is never worth interrupting work the agent is doing. It surfaces as a failed
make target naming the live sessions, which is the honest outcome -- ignoring it would
`ensure` against a gateway that never stopped and report a reload that did not happen.
`make reset FORCE=1` interrupts them deliberately; that is the operator's call.
`profiles` as well as `profile`: the latter links only the DEFAULT profile, whose home is
the home root. A reload that skipped the named ones would carry content edits anyway --
they arrive through symlinks that already exist -- but would miss any NEW file: an avatar,
a SOUL.md, another plugin. That gap is invisible, because nothing fails; the roster just
keeps painting a blob and the profile keeps its old shape.

## purge-state

`purge-state`

The sandbox container is root inside, so $(STATE)/home/sandboxes/ fills with files
this user cannot unlink. `rm -rf $(STATE)` then fails there -- but only after it has
deleted most of the state, leaving an install neither whole nor gone, and an exit 1
that looks like the purge did nothing. So that subtree goes first, removed by the
same tool that wrote it. Tolerated if docker or the image is missing: the `rm` below
still reports what it cannot remove.

## hermes

`hermes`

======================================================================================
Pieces of `install`

Each of these is one component, named so `install` reads as a list and so a single
piece can be rebuilt after changing its source. They are not in `make help` on
purpose: `install` is idempotent and only redoes what changed, so reach for it
first and for one of these only when you know which piece you mean.
======================================================================================

## profile-links

`profile-links`

One idempotent recipe rather than a target per link, for the reason plugin-links
gives below -- and for a sharper one. The mtime rule this replaces treated a DETACHED
config.yaml as up to date whenever Hermes' own copy was newer than this repo's, which
is exactly when a detach happens. So `make install`, the remedy `make check` names for
a detached profile, relinked nothing and the check kept failing.

## dir-links

`$(DIR_LINKS)`

The root itself is the link for the default profile, which wants every skill in the repo.
The comment this replaces said discovery "will not descend into a symlink INSIDE a skills
root" and that is no longer true: agent/skill_utils.iter_skill_index_files walks with
os.walk(followlinks=True) and prunes link loops explicitly. Measured -- a root holding
symlinks to two repo skills plus one real directory discovered all three. That is what
lets `profiles` below give a named profile a hand-picked subset instead of all 37.
Refuse to clobber a real directory.

## plugin-links

`plugin-links`

Plugins invert that: the root is real and Hermes owns it, because a catalog install
writes into it and pm/publication.py rejects a target that resolves outside the home
or one that is itself a symlink. Safe because plugin discovery is iterdir()
(plugins/plugin_loader.py), which DOES follow a symlinked subdirectory — so this
repo's namespaces stay live-editable, unlike skills above.

One idempotent recipe rather than a target per link, and phony on purpose: while an
older install's root link is still in place, $(HERMES_HOME)/plugins/<ns> already
resolves, so file targets look up to date and the migration never runs.

## profiles

`profiles`

The named profiles: heavy (Claude) plus the two local-only ones. Idempotent, and phony
for the same reason plugin-links is -- and for a sharper one: `profiles/` is a real
directory in this repo, so without .PHONY make calls the target up to date and runs
nothing at all, silently.

`hermes profile create` must have run first (it seeds the whole directory: cache, cron,
sessions, locks). This target takes over the three things it gets wrong for this stack:
the config it writes, the credentials it copies in, and the wrapper it points at the
wrong Hermes.

## profile-skills

`profile-skills`

`hermes profile create` COPIES OPENROUTER_API_KEY and ANTHROPIC_API_KEY out of the parent
home into the new profile's .env -- measured on `mail`: 73 and 106 bytes, with --no-skills
passed. For a profile whose entire purpose is that no remote model reads the operator's
mail, that is the guarantee broken at birth, so the keys are emptied here rather than
trusted to a flag. (`--no-credentials` does work -- `calendar` has neither key -- but it
only helps a profile created after somebody remembered to pass it.)

Emptied, not deleted, and the distinction is the point: an ABSENT key falls back to the
process environment, so deleting the line would leave a profile launched from a shell
that exports one authenticating against Claude perfectly well. An empty assignment is
what a reader sees as "no key". The wrapper unsets them as well; this is the half that
survives being launched some other way.
A hand-picked skills root for one profile: real directory, symlinks to the repo skills
in `PROFILE_SKILLS` (which defaults to PRIVATE_SKILLS), and nothing else. The parameter
exists for `diurnus`, which takes `PROFILE_SKILLS_diurnus` — `private-data verify`, without
`scratch`: that skill describes a workspace under the projects tree, and this is the one
profile that mounts no part of it. A skill naming a path its container cannot reach is a
wasted turn, not a harmless extra. Anything already there that is not in the set is
removed, which is how `autonomous-ai-agents` leaves -- `hermes profile create` seeds it
even under --no-skills.

Symlinked ENTRIES rather than a symlinked root, which the default profile uses: the root
cannot be a link here because the set is a subset, and the entries can be links because
discovery walks with followlinks=True (see the comment above $(DIR_LINKS)).

## gateway

`gateway`

The gateway as a background service, so it is up without the desktop app being open.
That is what buddy needs: the robot talks to a socket the gateway owns, and a brain that
only exists while a menu entry is running is not a brain a robot can rely on.

Hermes writes this unit, unlike the other four in this repo, and the reason is the
[Service] block rather than laziness. It carries a restart CONTRACT that is Hermes' own:
RestartForceExitStatus / RestartPreventExitStatus / SuccessExitStatus distinguish "restart
me" from "stop, this is fatal", plus HERMES_SUPERVISED_CHILD, ExecReload through SIGUSR1,
and a watchdog when one is configured. A hand-rolled unit that got those wrong would
either loop on a fatal error or treat a requested restart as a crash -- silently, both.

User-level and never --system: this whole stack is `systemctl --user`, HERMES_HOME lives
under this account, and a system unit would lose the gpg-agent sockets that sign commits.

Idempotent by default. `make gateway FORCE=1` reinstalls over an existing definition,
which is also what repoints a unit pinning some other HERMES_HOME.

## profile-env

`profile-env`

"Never overwritten" is right about values and wrong about keys: a variable added to
profile/env.example after the copy was made would never reach the profile, and the
feature that needs it just stays quietly off. So append the names this template has
and the copy does not, with empty values -- existing lines are never read, reordered
or rewritten, so a filled-in secret cannot be touched. Idempotent, and ordered after
the file target rather than beside it, because make may build prerequisites in any
order and this one has to find a file already there.

## runtime

`runtime`

Graft on the host: graft_wire runs it, and a project's MCP server runs it too.
What pm holds for the runtime: its own tool closure, and the venv extras a session
imports on demand. Both live in $(HERMES_HOME), so `uninstall PURGE=1` takes them and
only this step brings them back -- and with security.allow_lazy_installs off nothing
fetches them mid-run: the first delegated turn dies on an ImportError instead.

--tools-only first, because pm refuses to sync its venv until node, npm, pnpm, ffmpeg
and ripgrep are in its own store; the nix copies on PATH do not count.

Two optional defaults are declined, and `--without` records the decline so later
installs and updates carry it. cua-driver is a generic FHS binary that cannot load
libX11 here, so every install otherwise ends on its failure. chromium is 413 MB for
Hermes' own browser tools, whose plugins this profile disables -- and the browser the
`headless` skill drives lives in the sandbox image instead, on purpose.

Not stamped: pm's state is the record, and both commands are no-ops once satisfied.

## memory

`memory`

The memory provider. mnemosyne is a catalog plugin that lives in the Hermes home, so
`uninstall PURGE=1` takes it with the rest of the state and this is the step that
brings it back. config.yaml names it in `plugins.enabled` and `memory.provider`
either way -- a home whose tree is missing just loads no memory at all.

--no-enable because that selection is already in the file: `--enable` rewrites
config.yaml, and config.yaml is a symlink into this repo, so the rewrite detaches the
profile and `make check` fails on it. --yes-deps answers the Python dependency
consent question, which an unattended install is otherwise refused at.

Not blocked by security.allow_lazy_installs being off: that switch is read by the
automatic paths (hermes_cli/default_plugins.py, catalog_platforms.py), not by an
install someone asked for. Ordered after `profile` so the config it reads is this
repo's and not a default one Hermes would write.

## unit-dir-trismegistos-effort-servic

`$(UNIT_DIR)/trismegistos-effort-%.servic`

No TRISMEGISTOS_WHEEL_LIBS guard and no venv dependency, unlike the unit above: a fixed
EFFORT never builds the judge, so this one runs on the system python and keeps working
when effort/.venv is blown away.
One unit per fixed-effort shim, from one template. No TRISMEGISTOS_WHEEL_LIBS guard and
no venv dependency, unlike the Laya unit above: a fixed EFFORT never builds the judge, so
these run on the system python and keep working when effort/.venv is blown away.
Measured on bare python3 before being made units.

## effort-stamp

`$(EFFORT_STAMP)`

Throwaway and gitignored: laya pulls torch and the CUDA wheels, ~5.6 GB, which belong
in neither the repo nor shell.nix. Not --quiet: when this fails, the reason is the
only useful thing on screen.

`env -u PYTHONPATH` on every venv invocation, here and in effort-run, because
shell.nix puts nix's own huggingface-hub on PYTHONPATH for the `hf` CLI -- and
PYTHONPATH outranks a venv's site-packages, so the venv python would import
huggingface-hub 1.16.0 instead of the 2.2.0 laya needs and fail on ResolvedRevision.
The systemd unit is unaffected: it inherits no PYTHONPATH at all.

## hermesctl

`hermesctl`

The script-side remote control for the running Desktop app, substituted from
`bin/hermesctl.in` the way the wrapper is. Five placeholders rather than the wrapper's three:
it needs @HERMES_PY@ (the pinned venv's interpreter, which is the only Python here with
`websockets`), @WRAPPER@ (to mint a gateway ticket against THIS profile's home), @DESKTOP_APP@
(the packaged binary a deep link is handed to as argv) and the same @ELECTRON_LIBS@ /
@ELECTRON_SCHEMAS@ pair, because a deep link starts a second Electron and a prebuilt Electron
finds none of its libraries on NixOS without them.

Not a dependency of `desktop-build`: the tool is useful against a packaged app that is already
built, and rebuilding the app to regenerate a 300-line script would be the tail wagging the dog.
It does check at runtime that the binary is there and that a window is open, which is the same
knowledge without the build-order coupling.

## menu

`menu`

The menu item, so the desktop app can be started from the launcher and not only from a
shell. Exec names the wrapper, which is the whole point: the entry Hermes installs for
itself calls a bare hermes and so gets neither the Electron libraries nor this profile.

$(WRAPPER) is order-only: the entry must not point at a launcher that is not there, but a
re-generated wrapper does not change a byte of this file and need not rewrite it.

No `update-desktop-database` afterwards: that builds mimeinfo.cache, which is consulted
when opening a file by type, and this entry registers no MimeType. Launchers read the
directory itself. The themed Icon=hermes resolves through the hicolor copy `hermes
desktop` puts there; without it the item still launches, just with a generic icon.

## voices

`voices`

The piper voice the profiles name, fetched into the one shared directory they all point
at (`tts.piper.voices_dir`). Without this `make install` delivered everything except the
file speech actually needs: a full rebuild came back with `make check` failing on
"pl_PL-bass-high.onnx missing — the first spoken reply will try to download it" for three
profiles at once. The voice is ~109 MB and is fetched only when absent.

Read out of `profile/config.yaml` rather than repeated here, so the Makefile cannot drift
from the profile that chose it. Fetched through `uv run --with piper-tts` instead of the
pm-managed environment, because that environment's path is a content hash and locating it
from make would be another thing to keep in step.

## doctor

`doctor`

Every check there is, in order of how much each needs to be running: the host, then the
repository's own rules (no Hermes at all), then the live stack, then what older installs
left behind. Each runs with `-` so one failure does not hide the rest — the point is a
complete picture, not a gate. `make check` is the gate.

It exists because the checks were scattered: `check-host` for the box, `test` for the
repo, `check` for the stack, and nothing at all for duplicates. Somebody with a broken
install had to know which of four commands to reach for, at exactly the moment they did
not know what was wrong.

## leftovers

`scripts/leftovers.py`

A second copy of the stack beside the first is a different failure from a broken one, and
`make check` cannot see it: a stale wrapper pointing at a deleted interpreter, an orphan
unit failing every five minutes, a duplicated menu entry. Every class it looks for was
found by hand on this machine during the rebuild, not imagined.

## gateway-env

`gateway-env`

A systemd drop-in carrying the environment `bin/trismegistos.in` gives an interactive
session. Moving the gateway to a service lost all of it, and the first symptom was Hermes
refusing every terminal call with "Docker CLI not found": the unit's baked PATH is the
generic FHS one, and on NixOS docker lives in `/run/current-system/sw/bin`, which is not
on it. graft, defuddle and the profile's `.env` were missing for the same reason.

A drop-in rather than `systemctl edit`, so it is written from this repo and survives
`hermes gateway install` rewriting the unit.

**No `EnvironmentFile=`, since 2026-12-16.** It used to carry
`EnvironmentFile=-$(HERMES_HOME)/.env`, because the `.env` is plain `KEY=value` lines and
that is exactly what systemd reads. Hermes now refuses to verify a unit whose
`EnvironmentFiles` is non-empty: `gateway_runtime_service_identity.py` treats it, with
`DynamicUser`, `PAMName`, `RootDirectory`, `RootImage`, `ExecStartPre` and `ExecCondition`,
as something that "can change its identity at start", and `hermes gateway ensure` answers
`{"state": "inaccessible", "reason_code": "service_identity_unverified"}`. The visible
symptom is `make reload-hermes` failing with exit 7 **after** it has already stopped the
gateway — so the agent is left with none.

Nothing is lost by dropping it: `gateway/run.py` loads `$HERMES_HOME/.env` itself at
import (`load_launch_home_dotenv`) and reloads it per turn, with the stated intent that
"user-managed env files must override stale shell exports on restart". The variables in it
are all read by Hermes after startup (search, OpenRouter and Anthropic keys, the Telegram
token and its allowlist), so the loader is the whole path and systemd was the weaker copy.
Inlining them as `Environment=` lines instead would be a downgrade: the `.env` is 600, the
drop-in is 644 and `systemctl --user show` prints every `Environment=` value.

`check.py` asserts the absence, because the drop-in is regenerated by a Makefile rule and
re-adding the line breaks the gateway only at the next reload.

**`SSH_AUTH_SOCK=%t/gnupg/S.gpg-agent.ssh`, since 2026-12-17.** The `diurnus` plugin pulls
the journal's repository before every call and pushes what it writes, and the key that
authorises both lives in the operator's gpg-agent (`enable-ssh-support`), not in any file
this unit could read. A `--user` unit inherits no agent socket, so without this line every
`git pull` answers "Could not read from remote repository", the plugin silently falls back
to the local checkout, and the only evidence is a journald line nobody reads — which is
exactly how the `buddy-diurnus.service` this replaces failed for weeks. `%t` is
`XDG_RUNTIME_DIR`.

`check.py` asserts both halves: the variable being declared, and the socket existing. A
path pointing at an agent that never started this boot reads exactly like a correct
configuration, and fails exactly like a missing line.

The cost, recorded in `state/known-limits.md` rather than only here: while that socket is
set, the gateway process can reach every repository the operator's key can, not just the
journal's. A deploy key scoped to one repository was the alternative; it was rejected
because nobody rotates one.

PATH is composed rather than appended: systemd has no append, so the drop-in reads the
unit's own baked PATH back out and puts graft, `claude`'s own directory and the system
bins in front of it.

`claude`'s directory is discovered rather than assumed (`CLAUDE_DIR`), like `SYSTEM_BINS`
is, because the escalation rung runs it as a subprocess of Hermes and the unit's PATH is
not a login shell's. On this box it lives in the user's nix profile, which no service PATH
carries: the first real `claude_task` died with "command not found" while a terminal found
2.1.223. The plugin also resolves the binary itself (`runner.resolve_bin`), so this entry
is the fast path rather than the only one.

**It is no longer `command -v`.** `$(BIN_DIR)` holds one launcher per named profile and
comes first on PATH, so a profile named after a binary hides it -- `profiles/claude/`
existed for four hours on 2026-12-17 and in that time `command -v claude` answered with a
Hermes launcher, which this very line would have baked into the gateway's PATH. `CLAUDE_BIN`
therefore walks PATH itself and skips any candidate carrying the marker `bin/profile.in`
writes. The marker and not the directory, because Claude Code's own native installer also
lands in `~/.local/bin` and that one is the real thing. The profile is now `claudius`, and
`test_stack` refuses a `PROFILE_IDS` entry named after a binary it would shadow.

`make profiles` also **prunes** every plugin directory a profile's `PROFILE_PLUGIN_*` does
not name, and empties `plugins/.install-metadata.json` when it does. Not tidiness: `hermes
profile create` installs the catalog's `default: true` entries into a fresh home before the
repo config (which carries `allow_lazy_installs: false`) is linked over it, and the gateway
then enables what it finds installed -- a write that replaces the symlink with a regular
copy and detaches the profile. Measured on `claudius` at 13:25:25, between two MCP discovery
passes: `hermes-mobile-app-connector`, `qqbot` and `weixin` joined `plugins.enabled` and the
link was gone. Pruning leaves the gateway nothing to reconcile.

## system-bins

`SYSTEM_BINS`

Where this host keeps docker, discovered rather than hardcoded: `/run/current-system/sw/bin`
on NixOS, `/usr/bin` nearly everywhere else. It exists because the gateway unit's PATH is
written by Hermes and cannot be assumed to contain it.

## cjk-bias

`biases/<gguf stem>.json` is derived from the GGUF, so it is generated on the box that has
the model (`make cjk-bias`, reading `$(MODELS)`), committed, and read by every effort shim at
start. One table per model file: a different GGUF has different token ids, and a stale table
bans the wrong tokens. After swapping `MODEL` in `presets.ini`, run it again. `FRAGMENTS=1`
also bans incomplete UTF-8 tokens led by 0xE3-0xE9; only when `make cjk-check` still finds
CJK with the whole-character table. `make check` fails if the shim sends no ban.
