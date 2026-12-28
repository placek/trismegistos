#!/usr/bin/env python3
"""`make check`: prove the installed stack is wired, against the exact Hermes build in use.

Run with the Hermes venv's Python and HERMES_HOME set (the Makefile does both). Exits
non-zero on the first class of failure, so `make pin-hermes` can roll back a Hermes update that
broke a plugin instead of finding out from a silent log line mid-task.

  --offline   skip the checks that need the running llama.cpp router
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

import stack  # scripts/stack.py: the settings that must agree between presets and config

REQUIRED_PLUGINS = {"trismegistos/announce": {"announce_done"},
                    "private/mail": {"mail_search", "mail_show"},
                    "private/agenda": {"calendar_agenda"},
                    "private/diurnus": {"diurnus_today", "diurnus_backlog",
                                        "diurnus_note", "diurnus_edit", "diurnus_drop"},
                    "private/corpus": {"corpus_search", "corpus_show"},
                    "trismegistos/graft": {"graft_wire"},
                    "trismegistos/repo": {"repo_select"},
                    "trismegistos/escalate": {"record_outcome", "claude_task", "claude_status",
                                             "claude_stop", "claude_card", "kanban_await", "heavy_card"},
                    "web/defuddle": {"web_research"}}
# Hooks-only plugins: they register no tools, so the loop above would report them as fine
# while they sat broken. The gate is the one that decides whether an orchestrator asks
# before it loads, so a silent failure there removes the gate without a word.
REQUIRED_HOOK_PLUGINS = {"trismegistos/gate": {"pre_tool_call", "post_tool_call",
                                               "on_session_end"},
                         # announce also registers a tool (above), but two of its three
                         # triggers are hooks and `register_hook` only WARNS on a name it
                         # does not know -- so a renamed hook upstream would leave the robot
                         # silent about every waiting decision with nothing failing.
                         "trismegistos/announce": {"on_human_input_request",
                                                   "on_human_input_resolved",
                                                   "post_tool_call", "on_session_end"}}
# The router llama.cpp serves, and the shim Hermes talks to instead. Two URLs on purpose:
# config.yaml names only the shim, so the router has to be reached some other way.
LLAMA_URL = os.environ.get("TRISMEGISTOS_LLAMA_URL", "http://127.0.0.1:8088/v1")
EFFORT_URL = os.environ.get("TRISMEGISTOS_EFFORT_URL", "http://127.0.0.1:8090/v1")

failures: list[str] = []


def ok(msg: str) -> None:
    print(f"  ok    {msg}")


def fail(msg: str) -> None:
    print(f"  FAIL  {msg}")
    failures.append(msg)


def warn(msg: str) -> None:
    print(f"  warn  {msg}")


def check_plugins() -> None:
    print("hermes plugins")
    from hermes_cli.plugins import discover_plugins, get_plugin_manager

    discover_plugins(force=True)
    loaded = get_plugin_manager()._plugins
    registered_by_plugin: dict[str, set[str]] = {}
    for key, tools in REQUIRED_PLUGINS.items():
        plugin = loaded.get(key) or next((p for p in loaded.values() if getattr(p.manifest, "key", None) == key), None)
        if plugin is None:
            fail(f"{key}: not discovered (is plugins/ linked into $HERMES_HOME?)")
            continue
        if plugin.error:
            fail(f"{key}: failed to load: {plugin.error}")
            continue
        if not plugin.enabled:
            fail(f"{key}: discovered but not enabled (plugins.enabled in config.yaml)")
            continue
        registered = set(plugin.tools_registered)
        registered_by_plugin[key] = registered
        missing = tools - registered
        if missing:
            fail(f"{key}: loaded but did not register {sorted(missing)}")
        else:
            # What it registered, not what REQUIRED_PLUGINS expected: echoing the
            # expectation makes a newly added tool invisible (record_outcome was live for
            # days while this line kept printing the original three), and it is the same
            # mistake as reporting a platform's liveness from the file we wrote.
            ok(f"{key}: loaded, tools {sorted(registered)}")

    for key, hooks in REQUIRED_HOOK_PLUGINS.items():
        plugin = loaded.get(key) or next(
            (p for p in loaded.values() if getattr(p.manifest, "key", None) == key), None)
        if plugin is None:
            fail(f"{key}: not discovered (is plugins/ linked into $HERMES_HOME?)")
            continue
        if plugin.error:
            fail(f"{key}: failed to load: {plugin.error}")
            continue
        if not plugin.enabled:
            fail(f"{key}: discovered but not enabled (plugins.enabled in config.yaml)")
            continue
        missing = hooks - set(plugin.hooks_registered)
        if missing:
            fail(f"{key}: loaded but did not register {sorted(missing)}")
        else:
            ok(f"{key}: loaded, hooks {sorted(set(plugin.hooks_registered))}")

    from toolsets import get_toolset

    coding = set((get_toolset("coding") or {}).get("tools", []))
    # Every tool these plugins actually registered, not the REQUIRED_PLUGINS expectation:
    # a tool absent from that constant was not merely unlisted, it was unchecked, which is
    # the same mistake one level up as hardcoding graft's set used to be one level down.
    # record_outcome shipped on 2026-12-02 and reached 2026-12-14 never once tested for
    # toolset membership -- the one trap this check exists for.
    # `private/` is in here too since the sixth amendment to decision 0006 moved those plugins
    # out of profiles of their own and into this one, where `coding_context: focus` collapses
    # the tool list to this toolset -- the same trap, one directory over.
    sets = [t for k, t in registered_by_plugin.items()
            if k.startswith(("trismegistos/", "private/"))]
    wanted = set().union(*sets) if sets else set()
    missing = wanted - coding
    if missing:
        fail(f"coding toolset lacks {sorted(missing)}: under coding_context: focus the agent would not see them")
    else:
        ok(f"{sorted(wanted)} are in the coding toolset (visible under coding_context: focus)")


# Everything the home links back into the repo, so editing the checkout edits the live
# agent. Hermes writes config.yaml itself on `plugins enable/disable` and `hermes model`
# switches, and it writes ATOMICALLY (pm/publication.py -> durable_write_bytes), which
# replaces the symlink with a regular file. The profile then silently detaches: the repo
# is no longer live, and the next edit here changes nothing. It is invisible without this
# check, because the detached file is perfectly valid and everything keeps working.
# `make install` relinks it; the write Hermes made has to be ported back by hand.
LINKED_INTO_REPO = ("config.yaml", "SOUL.md", "skills")


def check_profile() -> None:
    print("profile")
    home = Path(os.environ["HERMES_HOME"])
    presets = os.environ.get("TRISMEGISTOS_PRESETS")
    repo = Path(presets).resolve().parents[1] if presets else None
    for name in LINKED_INTO_REPO:
        path = home / name
        if not path.exists():
            fail(f"{name} missing from {home}")
        elif not path.is_symlink():
            fail(f"{name} is a regular file, not a link into the repo — the profile has "
                 f"detached (Hermes rewrote it). Port the change into {repo or 'the repo'} "
                 f"and run `make install` to relink")
        elif repo is not None and repo not in Path(os.path.realpath(path)).parents:
            fail(f"{name} -> {os.path.realpath(path)}, which is outside {repo}")
        else:
            ok(f"{name} -> {os.path.realpath(path)}")
    # plugins/ is the other way round: a real directory Hermes owns, because a catalog
    # install writes into it and refuses a target that resolves outside the home.
    plugins = home / "plugins"
    if not plugins.is_dir():
        fail(f"plugins missing from {home}")
    elif plugins.is_symlink():
        fail("plugins is a symlink; `hermes plugins install` refuses that — run `make install`")
    else:
        linked = sorted(d.name for d in plugins.iterdir() if d.is_symlink())
        ok(f"plugins is a real dir, namespaces linked in: {linked}")
    from hermes_yaml import safe_load

    cfg = safe_load((home / "config.yaml").read_text())
    port = int(EFFORT_URL.rsplit(":", 1)[1].split("/")[0])
    sys.path.insert(0, str(home / "plugins" / "trismegistos"))
    try:
        from escalate import settings as escalate_settings
        escalate_cfg = escalate_settings.load()
    except Exception as exc:  # noqa: BLE001 - report it, do not take the whole check down
        warn(f"the escalate plugin's settings could not be read ({exc}); its rules were skipped")
        escalate_cfg = None
    # The installed plugins tree, not the repo's: the namespaces are links into this
    # checkout, so a half-deleted plugin shows up here the same way -- and an enabled
    # entry that resolves to nothing shows up only here, where the config being read is
    # the one Hermes loads.
    found = stack.problems(_presets(), cfg, port, escalate_cfg,
                           local=stack.local_plugins(home / "plugins"))
    for msg in found:
        fail(msg)
    if not found:
        ok("presets and config.yaml agree (context, slots, base_urls, KV types, --fit, plugins on disk)")
    if not (home / "skills" / "delegate" / "SKILL.md").is_file():
        fail("skills/delegate/SKILL.md not found through the skills link")


def _presets() -> stack.Presets:
    path = os.environ.get("TRISMEGISTOS_PRESETS")
    if not path:
        sys.exit("TRISMEGISTOS_PRESETS is not set: run this through make check")
    return stack.parse(Path(path).read_text())


def check_memory() -> None:
    """The provider config.yaml selects, resolved the way agent init resolves it.

    `memory.provider` is `kind: exclusive`: it REPLACES the built-in store rather than
    adding to it, so a provider that is absent or fails to load leaves the agent with no
    memory at all. Hermes says so in a once-per-home warning at session start and nowhere
    else. The tree lives in $HERMES_HOME/plugins/, which `uninstall PURGE=1` deletes --
    and this file used to report "all checks passed" with mnemosyne gone in its entirety.
    Nothing re-fetches it either: with security.allow_lazy_installs off, the startup
    recovery that would reinstall a missing provider is refused, by design.
    """
    print("memory provider")
    # The provider's pip package (mnemosyne-hermes) is not in the Hermes venv: `hermes pm`
    # keeps plugin dependencies in their own environment under $HERMES_HOME/installs/, and
    # only `hermes_bootstrap` puts it on sys.path -- which is why hermes_cli/main.py calls
    # that import "the very first" one and refuses to skip it. Without it the provider
    # raises ModuleNotFoundError here and this check calls a working install broken.
    import hermes_bootstrap  # noqa: F401 -- imported for the PM activation it performs
    from yaml import safe_load

    home = Path(os.environ["HERMES_HOME"])
    config = safe_load((home / "config.yaml").read_text())
    name = str(((config or {}).get("memory") or {}).get("provider") or "").strip()
    if not name:
        ok("none selected: the built-in curated store is in force")
        return

    from plugins.memory import find_provider_dir, load_memory_provider

    if find_provider_dir(name) is None:
        fail(f"{name} is selected in config.yaml but not installed: `make install` puts it "
             "back (its `memory` step), and nothing else will — lazy installs are off")
        return
    provider = load_memory_provider(name)
    if provider is None:
        fail(f"{name} is installed but does not load, so the agent runs with no memory; "
             "`hermes memory status` names the error")
        return
    if not provider.is_available():
        try:
            why = provider.unavailable_reason() or ""
        except Exception:  # health: allow BLE001 -- a provider's hint must not break the check
            why = ""
        fail(f"{name} loads but reports unavailable, so external memory is off{f': {why}' if why else ''}")
        return
    ok(f"{name}: loaded and available")

    # The database is the one piece of this stack no reinstall can recreate, so name it
    # and its size: an empty store after a purge is the restore having silently not run.
    stores = sorted((home / name).rglob("*.db")) if (home / name).is_dir() else []
    if stores:
        for store in stores:
            ok(f"{name} store: {store.relative_to(home)} ({store.stat().st_size // 1024} KiB)")
    else:
        warn(f"{name} has no database under {name}/ yet: expected before its first write, "
             "but after a restore it means the copy did not land")


def check_tools() -> None:
    print("host tools")
    defuddle = os.environ.get("HERMES_DEFUDDLE_BIN", "")
    if defuddle and os.access(defuddle, os.X_OK):
        ok(f"defuddle: {defuddle}")
    else:
        fail(f"defuddle binary not executable: {defuddle or '(HERMES_DEFUDDLE_BIN unset)'}")
    want = os.environ.get("TRISMEGISTOS_GRAFT_VERSION", "")
    graft = shutil.which("graft")
    if graft:
        _graft_version("host", [graft, "--version"], want)
    else:
        fail("graft not on PATH: graft_wire cannot wire projects (make graft)")
    backend = _terminal_backend()
    # Where the agent's own commands run decides where the checkers have to be. On
    # `backend: local` the terminal is this user's shell, so the sandbox image holds
    # nothing the agent can reach and probing it would report a readiness that no
    # terminal() call benefits from.
    if backend == "local":
        _host_checkers()
    image = os.environ.get("TRISMEGISTOS_SANDBOX_IMAGE", "trismegistos-sandbox:local")
    if shutil.which("docker"):
        res = subprocess.run(["docker", "image", "inspect", image], capture_output=True, timeout=30)
        built = res.returncode == 0
        if backend == "docker":
            (ok if built else fail)(f"sandbox image {image}" + ("" if built else " not built"))
            if built:
                _graft_version("sandbox", ["docker", "run", "--rm", image, "graft", "--version"], want)
                _sandbox_checkers(image)
                _sandbox_setup_tools(image)
        # Not the backend, so not a failure: the image is only the way back to
        # `backend: docker` and the one home the `headless` skill has. Said either way,
        # because "built but unused" and "gone" are different answers to `make check`.
        elif built:
            ok(f"sandbox image {image} built but not in use (terminal.backend: {backend})")
        else:
            warn(f"sandbox image {image} not built; unused under terminal.backend: {backend}, "
                 "but `headless` and a flip back to docker both need it (`make sandbox`)")
    elif backend == "docker":
        fail("docker not on PATH")
    else:
        warn(f"docker not on PATH; not needed under terminal.backend: {backend}, but the llama.cpp "
             "router runs as a container and `make sandbox` cannot build the image")

    # The menu item launches the PACKAGED Electron app, so an app that was never built is
    # a launcher that does nothing: no window, no error, nothing in a log. It lives in the
    # pinned checkout, which `uninstall PURGE=1` deletes, and a launch cannot rebuild it --
    # with security.allow_lazy_installs off the node-dependency step refuses and asks for
    # an explicit build. `make install` runs one (`make desktop-build`).
    app = os.environ.get("TRISMEGISTOS_DESKTOP_APP")
    if not app:
        warn("TRISMEGISTOS_DESKTOP_APP unset: run this through `make check`")
    elif os.path.isfile(app) and os.access(app, os.X_OK):
        ok(f"desktop app built: {app}")
    else:
        fail(f"desktop app missing at {app}: the menu item would launch nothing. "
             "Build it with `make desktop-build`")


# The tools that can say a change is wrong, as opposed to find it. Checked wherever
# terminal() runs -- the host under `backend: local`, the image under `backend: docker`
# -- because that is the only place the agent can invoke them. Either side can lose
# them silently: an image rebuilt from a Dockerfile whose download step broke, or a
# backend switched to a host that never had them. Nothing else notices, and the agent
# simply stops being able to check its own work and says it verified anyway.
SANDBOX_CHECKERS = ("ruff", "pyright", "gitleaks")

# How a project says what it needs, and how the agent enters it: the `setup` skill's
# whole rule set is shell.nix + .envrc + Makefile, and without these two the agent can
# read all three and execute none of them -- `direnv allow` and `nix-shell --run` are
# the commands that skill tells it to use. They live in the base image
# (sandbox/base.Dockerfile), one layer under the toolbox.
SANDBOX_SETUP_TOOLS = ("nix", "direnv")


def _terminal_backend() -> str:
    """`terminal.backend` as Hermes reads it, defaulting the way Hermes defaults it.

    Read from the installed config (the symlink into this repo), not from the repo path,
    so a detached profile is judged on the file the agent actually loads.
    """
    from hermes_yaml import safe_load

    home = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))
    try:
        cfg = safe_load((home / "config.yaml").read_text())
    except OSError:
        return "local"
    terminal = cfg.get("terminal") if isinstance(cfg, dict) else None
    value = (terminal or {}).get("backend") if isinstance(terminal, dict) else None
    return str(value or "local").strip().lower()


def _host_checkers() -> None:
    """The same three tools, looked for where `backend: local` runs them.

    They used to be the sandbox image's job, which is why nothing on the host installs
    them. On this machine the login environment is home-manager's, so that is where they
    have to be declared -- a nix shell this repo happens to be in does not reach a
    gateway started from the menu.
    """
    missing = [tool for tool in SANDBOX_CHECKERS if not shutil.which(tool)]
    if missing:
        fail(f"host is missing {', '.join(missing)}: terminal.backend is local, so the agent "
             "has no way to typecheck or lint what it writes, or to scan a diff for secrets. "
             "Declare them in the login environment (home-manager), not just in shell.nix")
    else:
        ok(f"host checkers: {', '.join(SANDBOX_CHECKERS)}")


def _sandbox_setup_tools(image: str) -> None:
    """On PATH is the easy half; this asks whether nix can actually be used.

    As uid 1000, because `docker_run_as_host_user` is how every agent command enters
    this image and nix writes as whoever invokes it -- a root-owned store answers
    `command -v nix` just as happily and then fails on the first `nix-shell`. The
    nixpkgs evaluation is the other half: NIX_PATH has to resolve to the pinned tree,
    or an .envrc with `use nix` dies on <nixpkgs> and the error names no file.
    """
    probe = (
        "; ".join(f"command -v {tool} >/dev/null || echo MISSING:{tool}"
                  for tool in SANDBOX_SETUP_TOOLS)
        + "; test -w /nix/store || echo UNWRITABLE:/nix/store"
        + "; nix-instantiate --eval -E '(import <nixpkgs> {}).lib.version' 2>/dev/null"
        + " | tr -d '\"' | sed 's/^/NIXPKGS:/' || echo NIXPKGS:none"
        # A LOGIN shell, because Debian's /etc/profile assigns PATH rather than extending
        # it: `sh -c` found both binaries in an image where `bash -lc` found neither, and
        # a probe that only asked the first way called that image ready.
        + "; bash -lc 'command -v nix >/dev/null && command -v direnv >/dev/null'"
        + " || echo LOGINPATH:stripped")
    try:
        res = subprocess.run(["docker", "run", "--rm", "--user", "1000:1000", image, "sh", "-c", probe],
                             capture_output=True, text=True, timeout=180)
    except subprocess.SubprocessError as exc:  # noqa: BLE001 - report, do not abort the run
        warn(f"could not probe the sandbox setup tools ({exc})")
        return
    out = res.stdout.split()
    missing = [line.split(":", 1)[1] for line in out if line.startswith("MISSING:")]
    if missing:
        fail(f"sandbox is missing {', '.join(missing)}: a project's shell.nix and .envrc are "
             "unreadable to the agent as anything but text, so it cannot enter the environment "
             "the `setup` skill tells it to. `make sandbox-base` builds them in")
        return
    if any(line.startswith("LOGINPATH:") for line in out):
        fail("the sandbox loses nix and direnv in a login shell: /etc/profile assigns PATH "
             "outright, so `bash -lc` sees neither while `sh -c` sees both. "
             "sandbox/base.Dockerfile writes /etc/profile.d/nix-path.sh for this; rebuild it")
        return
    if any(line.startswith("UNWRITABLE:") for line in out):
        fail("the sandbox nix store is not writable by uid 1000: every agent command runs as "
             "that uid (docker_run_as_host_user), so nix-shell would fail on its first "
             "substitution. sandbox/base.Dockerfile chowns /nix; rebuild it")
        return
    version = next((line.split(":", 1)[1] for line in out if line.startswith("NIXPKGS:")), "none")
    if version == "none" or not version:
        fail("the sandbox cannot evaluate <nixpkgs>: NIX_PATH does not resolve to the pinned "
             "tree, so an .envrc with `use nix` fails. `make sandbox-base` rebuilds it")
    else:
        ok(f"sandbox setup tools: {', '.join(SANDBOX_SETUP_TOOLS)}; nixpkgs {version}")


def _sandbox_checkers(image: str) -> None:
    """One container for all of them; a start costs more than the three lookups."""
    probe = "; ".join(f"command -v {tool} >/dev/null || echo MISSING:{tool}"
                      for tool in SANDBOX_CHECKERS)
    try:
        res = subprocess.run(["docker", "run", "--rm", image, "sh", "-c", probe],
                             capture_output=True, text=True, timeout=120)
    except subprocess.SubprocessError as exc:  # noqa: BLE001 - report, do not abort the run
        warn(f"could not probe the sandbox checkers ({exc})")
        return
    missing = [line.split(":", 1)[1] for line in res.stdout.split() if line.startswith("MISSING:")]
    if missing:
        fail(f"sandbox is missing {', '.join(missing)}: the agent has no way to typecheck or "
             "lint what it writes, or to scan a diff for secrets. `make install` rebuilds it")
    else:
        ok(f"sandbox checkers: {', '.join(SANDBOX_CHECKERS)}")


# Platform plugins whose credential is also their enable switch: the adapter loads from
# plugins.enabled, and the gateway only starts the platform once the variable is set.
# key -> (extra pm must carry, enable variable, allowlist variable)
GATEWAY_PLATFORMS = {
    "platforms/telegram": ("telegram", "TELEGRAM_BOT_TOKEN", "TELEGRAM_ALLOWED_USERS")}


def _live_platform_states() -> Optional[dict]:
    """``platforms`` from the running gateway's own state file, or None when none runs.

    The gateway writes $HERMES_HOME/gateway_state.json and keeps a ``platforms`` map in
    it: per platform a ``state`` ("connected", ...), an ``error_code``/``error_message``
    and a ``needs_attention`` flag. That map is the only honest answer to "is this
    platform live", because it is the gateway's own verdict after it tried to connect.

    The file outlives the process that wrote it, so a recorded pid that is gone means a
    stale file and None -- otherwise a check would report a long-dead gateway's last
    good state as current.
    """
    home = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))
    try:
        state = json.loads((home / "gateway_state.json").read_text())
    except (OSError, ValueError):
        return None
    pid = state.get("pid")
    if not isinstance(pid, int) or not Path(f"/proc/{pid}").exists():
        return None
    platforms = state.get("platforms")
    return platforms if isinstance(platforms, dict) else None


def check_gateway_platforms() -> None:
    """For each enabled platform: can its adapter load, and did it actually connect?

    Two questions with two different sources of truth, and conflating them is what the
    first version of this check got wrong. Whether the SDK is installed is answerable
    here and now, from pm. Whether the platform is LIVE is not: the credential is the
    platform's enable switch, and Hermes resolves credentials through `get_secret`, which
    reads more than the profile's .env -- so a token the gateway is holding can be absent
    from the file this check used to read, and the check called a working Telegram bot
    "ready and waiting". The gateway's own `platforms` map answers it instead; the .env
    probe survives only as the no-gateway fallback, and says that is what it is.
    """
    from hermes_yaml import safe_load

    home = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))
    try:
        cfg = safe_load((home / "config.yaml").read_text())
    except OSError:
        return
    enabled = set((cfg.get("plugins") or {}).get("enabled") or [])
    selected = {key: spec for key, spec in GATEWAY_PLATFORMS.items() if key in enabled}
    if not selected:
        return
    print("gateway platforms")
    try:
        import pm
    except ImportError:
        pm = None
    live = _live_platform_states()
    for key, (extra, token_var, allow_var) in sorted(selected.items()):
        # The SDK gate is unconditional: with security.allow_lazy_installs off the
        # adapter cannot fetch its own SDK, so a missing extra means the platform can
        # never connect, whatever the credential says.
        if pm is None or not pm.available(extra):
            fail(f"{key}: the `{extra}` extra is not installed (PM_EXTRAS, `make runtime`); "
                 "the adapter cannot load, so the platform can never connect")
            continue
        name = key.rsplit("/", 1)[-1]
        entry = (live or {}).get(name) or {}
        state = str(entry.get("state") or "")
        if state == "connected" and not entry.get("needs_attention"):
            # Connected is the end state, and the authorization note below would fire on
            # every run here (the allowlist is resolved the same unreadable way as the
            # token), so it stays quiet. A check that always warns teaches people to
            # stop reading checks.
            ok(f"{key}: connected (`{extra}` installed)")
            continue
        if entry:
            detail = entry.get("error_message") or entry.get("error_code") or state or "no state"
            fail(f"{key}: the gateway has it enabled but not connected -- {detail}. "
                 "Nothing sent to this platform is delivered while that holds")
        elif live is not None:
            warn(f"{key}: `{extra}` installed, but the running gateway did not start this "
                 f"platform -- {token_var} is its enable switch, so it is most likely unset "
                 "where Hermes looks for it. `make profile-env` puts it in the profile's .env; "
                 "`make reload-hermes` starts the platform once it has a value")
        else:
            # No gateway to ask. The .env probe is weaker than the gateway's verdict and
            # must not be reported as one: a token held elsewhere reads as absent here.
            seen = "set" if os.environ.get(token_var, "").strip() else "not set"
            warn(f"{key}: `{extra}` installed; no gateway running, so whether this platform "
                 f"would connect is unknown ({token_var} {seen} in the profile's .env, which "
                 "is not the only place Hermes reads credentials). `make reload-hermes`, then re-check")
        # Only while the platform is still being wired up, which is when the allowlist
        # is worth a word: its failure mode is silence, not an error.
        if not os.environ.get(allow_var, "").strip():
            warn(f"{key}: {allow_var} is not visible from here. If it is genuinely unset, an "
                 "unlisted sender is refused and offered a pairing code to approve; if it IS "
                 "set, an id that is not yours is refused in SILENCE, because an allowlist "
                 "suppresses that offer. Worth confirming against the sender you expect")


# The ticket's live-walk question, pinned: when the TUI dispatches a plugin tool (on a
# worker thread), does its approval reach a human? The wiring has no set_approval_callback
# call — it is the HERMES_GATEWAY_SESSION latch plus the per-session notify callback
# (_wire_session_agent). If either side breaks, request_tool_approval fails closed and the
# user is never asked; the escalate plugin's gate would then block every escalation.
def check_tui_gate() -> None:
    """Replay the TUI approval wiring in-process against a fake client transport.

    Offline-safe: no router, no shim, no network — it imports the pinned tui_gateway and
    drives one plugin-tool approval through the live session wiring.
    """
    print("tui gate (the approval wiring a plugin-tool escalation takes to a human)")
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
    import tui_gate_scenario

    try:
        outcome = tui_gate_scenario.run()
    except tui_gate_scenario.Unavailable as exc:
        fail(f"pinned Hermes not importable: {exc}")
        return
    frames = [f for f in outcome["frames"] if f.get("method") == "approval"]
    if not frames:
        fail("the TUI client received no approval frame: the gateway did not route the "
             "plugin-tool approval to a human (it would fail closed)")
        return
    params = frames[0].get("params", {})
    if (params.get("session_id") != tui_gate_scenario.SID
            or params.get("pattern_key") != f"plugin_rule:{tui_gate_scenario.RULE}"):
        fail(f"the approval frame is not the probe's "
             f"({params.get('session_id')!r}, {params.get('pattern_key')!r})")
        return
    result = outcome["result"]
    if not isinstance(result, dict) or result.get("approved") is not True:
        fail(f"the gate did not resolve with the client's 'allow once': {result!r}")
        return
    ok("plugin-tool approval reached the TUI client and resolved with the client's choice")


def check_claude() -> None:
    """The escalation rung: the binary, the subscription login, and the lockout.

    Offline-safe on purpose -- none of this touches the network, and all of it is the
    difference between a hand-off working and failing at the moment someone
    is waiting on it.
    """
    print("claude code (the escalation rung)")
    claude = shutil.which("claude")
    if not claude:
        fail("claude not on PATH: hand-offs cannot run (and nothing else will tell you)")
        return
    out = subprocess.run([claude, "--version"], capture_output=True, text=True, timeout=30)
    version = out.stdout.strip()
    # WHICH `claude` THIS IS, and not merely that something answers. Every Hermes profile gets
    # a launcher in $BIN_DIR (~/.local/bin), which precedes the nix profile on PATH -- so a
    # profile named `claude` hides the binary. One existed for four hours on 2026-12-17, and
    # `runner.resolve_bin` resolves the rung with `shutil.which("claude")`: the escalation
    # would have started Hermes, with this check reporting the wrapper's own --version as fine.
    if "claude code" not in version.lower():
        fail(f"`claude` on PATH is {claude}, which is not Claude Code "
             f"({version or 'no version output'}): something shadows the binary -- most likely "
             f"a Hermes profile of the same name, whose launcher `make profiles` writes into "
             f"{Path(claude).parent}. Rename the profile; do not reorder PATH")
        return
    ok(f"claude: {version} ({claude})")

    # The subscription credential lives here. No login, no rung -- and the failure would
    # otherwise surface as an opaque run failure after the user approved spending quota.
    config_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude"))
    if config_dir.is_dir():
        creds = config_dir / ".credentials.json"
        ok(f"claude config dir: {config_dir}" + ("" if creds.exists() else " (no .credentials.json: run `claude` once to log in)"))
    else:
        fail(f"{config_dir} does not exist: hand-offs would run with no subscription login")

    # make check sources the profile .env, so it sees exactly what the agent sees. Any of
    # these outranks the subscription credential; escalate strips them, but anything else
    # running claude by hand would be on metered billing.
    # ANTHROPIC_API_KEY is deliberate: auxiliary.vision (config.yaml) calls Anthropic with it.
    leaked = [v for v in ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
                          "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK")
              if os.environ.get(v)]
    if leaked:
        warn(f"{leaked} set in the environment: the hand-off strips them, so the Max plan still pays "
             "for its runs -- but running claude by hand here would be metered API billing")

    sys.path.insert(0, str(Path(os.environ["HERMES_HOME"]) / "plugins" / "trismegistos"))
    try:
        from escalate import background, lockout, runlock
    except ImportError as exc:
        fail(f"the escalate plugin is not importable: {exc}")
        return
    running = runlock.holder()
    if running:
        warn(f"a Claude Code run is in flight ({running.waiting()}): both doors refuse a second one")
    # A backgrounded hand-off outlives the session that launched it, so the thing worth
    # reporting here is not only "something is running" but "something finished and nobody
    # read it" -- which blocks the next hand-off until claude_status collects it.
    latest = background.latest()
    if latest is not None and not latest.collected and not latest.alive:
        warn(f"hand-off {latest.id} finished uncollected in {latest.workdir}: claude_status "
             "collects it, and claude_task refuses until it does")
    elif latest is not None and latest.alive:
        ok(f"hand-off {latest.id} is running in {latest.workdir} (pid {latest.pid}, "
           f"{latest.elapsed():.0f}s)")
    lock = lockout.read()
    if lock:
        warn(f"Claude Code is locked out until {lock.until} ({lock.source}): hand-offs are refused "
             "until then. The first thing to check when one is refused.")
    else:
        ok("no limit lockout in force")


def _graft_version(where: str, argv: list, want: str) -> None:
    """Hermes (in the sandbox) and anything on the host must query the graph with the same graft."""
    try:
        out = subprocess.run(argv, capture_output=True, text=True, timeout=120,
                             env={**os.environ, "DO_NOT_TRACK": "1"})
    except (OSError, subprocess.SubprocessError) as exc:
        fail(f"graft ({where}) did not run: {exc}")
        return
    got = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else ""
    if out.returncode != 0 or not got:
        fail(f"graft ({where}) did not report a version: {out.stderr.strip()[:200]}")
    elif want and got != want:
        fail(f"graft ({where}) is {got}, the pin is {want}: make install")
    else:
        ok(f"graft ({where}) {got}")


def check_llama() -> None:
    print("llama.cpp router")
    base = LLAMA_URL.rstrip("/")
    presets = _presets()
    wanted = set(stack.models(presets))
    try:
        with urllib.request.urlopen(base + "/models", timeout=10) as resp:
            served = {m.get("id"): m for m in json.loads(resp.read()).get("data", [])}
    except OSError as exc:
        fail(f"{base}/models unreachable ({exc}); is trismegistos-llama.service running?")
        return
    missing = wanted - served.keys()
    (fail if missing else ok)(f"presets served: {sorted(wanted & served.keys())}"
                              + (f", missing {sorted(missing)}" if missing else ""))
    for name in sorted(wanted & served.keys()):
        status = served[name].get("status") or {}
        state = status.get("value")
        if status.get("failed"):
            fail(f"{name}: failed to load (exit code {status.get('exit_code')}): make logs shows why")
        elif state == "loading":
            warn(f"{name}: still loading; run make check again when it is up")
        elif state not in (None, "loaded", "sleeping"):
            fail(f"{name}: {state}, though every preset loads on startup: make logs shows why")
        if "preset" in status:
            ignored = stack.ignored_keys(stack.effective(presets, name), status["preset"])
            (fail if ignored else ok)(f"{name}: " + (f"the router ignored {ignored} (a typo, an option this "
                                                    "llama.cpp lacks, or an alias: use the long form)"
                                                    if ignored else "every preset key was accepted"))
    _check_context(base)
    _check_vram()


def _check_context(base: str) -> None:
    """The context the orchestrator really got, against the one Hermes will fill."""
    from hermes_yaml import safe_load

    config = safe_load((Path(os.environ["HERMES_HOME"]) / "config.yaml").read_text())
    name, want = config["model"]["default"], int(config["model"]["context_length"])
    root = base[:-3] if base.endswith("/v1") else base
    try:
        with urllib.request.urlopen(f"{root}/props?model={name}", timeout=30) as resp:
            got = json.loads(resp.read()).get("default_generation_settings", {}).get("n_ctx")
    except OSError as exc:
        fail(f"{name}: /props unreachable ({exc})")
        return
    (ok if got == want else fail)(f"{name}: slot context {got}, config.yaml context_length {want}")


def _check_vram() -> None:
    """--fit keeps fit-target MiB free at load; much less now means something else took it."""
    smi = shutil.which("nvidia-smi")
    if not smi:
        warn("nvidia-smi not on PATH: VRAM headroom not checked")
        return
    out = subprocess.run([smi, "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, timeout=30)
    try:
        used, total = (int(x) for x in out.stdout.splitlines()[0].split(","))
    except (ValueError, IndexError):
        warn(f"nvidia-smi gave no memory reading: {out.stderr.strip()[:200]}")
        return
    free = total - used
    line = f"VRAM: {used} of {total} MiB used, {free} free"
    (warn if free < 1024 else ok)(line + (" — under 1 GiB: a desktop spike can OOM the orchestrator" if free < 1024
                                          else ""))


def check_effort() -> None:
    """The shim Hermes actually talks to. While it is down there is no model at all, so this
    is the one failure that stops every task rather than degrading something."""
    print("effort shim")
    base = EFFORT_URL.rstrip("/")
    # Read the body to the end, not just the status: a shim that answers 200 and never closes
    # it looks healthy to a status-only probe and hangs Hermes on its first call.
    try:
        with urllib.request.urlopen(base + "/models", timeout=20) as resp:
            served = [m.get("id") for m in json.loads(resp.read()).get("data", [])]
    except OSError as exc:
        fail(f"{base}/models unreachable ({exc}): systemctl --user start trismegistos-effort")
        return
    ok(f"answering and closing the body; serves {served}")
    _check_template_validates()
    _check_shim_injects(base)
    _check_shim_overhead(base)


def _check_template_validates() -> None:
    """A level the template rejects must fail. If it succeeds, the template is ignoring
    reasoning_effort and the whole dial does nothing.

    Probed on llama.cpp directly, never through the shim: the shim replaces whatever the
    caller put in chat_template_kwargs, which is its entire job, so a bad level sent through
    it is discarded before the template ever sees it. Probing the shim here reported the
    dial broken when it was working."""
    body = json.dumps({"model": "orchestrator", "max_tokens": 1,
                       "messages": [{"role": "user", "content": "hi"}],
                       "chat_template_kwargs": {"reasoning_effort": "nonsense"}}).encode()
    req = urllib.request.Request(LLAMA_URL.rstrip("/") + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120):
            fail("the chat template accepted reasoning_effort = 'nonsense': it is ignoring the "
                 "value, so the effort dial does nothing")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode()
        if "reasoning effort" in detail.lower():
            ok("the chat template reads reasoning_effort (it refused a bad level)")
        else:
            warn(f"llama.cpp returned {exc.code} for a bad level, but not about the effort: "
                 f"{detail[:160]}")
    except OSError as exc:
        fail(f"{LLAMA_URL}/chat/completions failed ({exc})")


# The path around the model, not the model. Wall minus the server's own
# prompt_ms + predicted_ms is what a request pays outside generation, and it is the number
# that found a logit_bias shape costing 4.4-4.8 s on every turn for two days with every
# answer still correct and every other check still green
# (docs/log/2026-12-25-the-shape-of-a-ban.md). 1.0 s rather than the measured 0.22 because
# the auto shim asks Laya per request, which is 0.19-0.46 s of it.
SHIM_OVERHEAD_S = float(os.environ.get("TRISMEGISTOS_SHIM_OVERHEAD_S") or 1.0)


def _shim_overhead(base: str) -> Optional[float]:
    """One request, timed against what the server says it spent generating."""
    body = json.dumps({"model": "orchestrator", "max_tokens": 1,
                       "messages": [{"role": "user", "content": "hi"}]}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            payload = json.loads(resp.read())
    except (OSError, ValueError):
        return None
    wall = time.monotonic() - started
    timings = payload.get("timings") or {}
    if "predicted_ms" not in timings:
        return None
    return wall - (timings.get("prompt_ms", 0) + timings.get("predicted_ms", 0)) / 1000


def _check_shim_overhead(base: str) -> None:
    """Twice, and the second one is the number: the first request after a restart pays
    Laya's cold `Router(preload=True)` build -- 8.4 s measured -- which is per process, not
    per turn. Failing on that would be a gate that goes red after every restart."""
    first = _shim_overhead(base)
    if first is None:
        warn("could not time the shim's overhead: no `timings` in the response")
        return
    cost = _shim_overhead(base)
    if cost is None:
        warn("could not time the shim's overhead: no `timings` in the response")
    elif cost <= SHIM_OVERHEAD_S:
        ok(f"the shim adds {cost:.2f} s outside generation (cold {first:.2f} s)")
    else:
        fail(f"the shim adds {cost:.2f} s outside generation, over {SHIM_OVERHEAD_S:.2f} s: "
             "a turn pays this before a token is generated. Suspect what the shim puts in "
             "the body -- a logit_bias as an object rather than pairs cost 4.5 s")


def _check_shim_injects(base: str) -> None:
    """One real request through the shim. It reports the level it chose as X-Effort, which is
    the only external evidence that it injected anything."""
    body = json.dumps({"model": "orchestrator", "max_tokens": 1,
                       "messages": [{"role": "user", "content": "hi"}]}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            level = resp.headers.get("X-Effort")
            banned = resp.headers.get("X-Logit-Bias")
            resp.read()
    except OSError as exc:
        fail(f"{base}/chat/completions failed ({exc})")
        return
    if level in ("low", "medium", "xhigh"):
        ok(f"the shim injected reasoning_effort = {level}")
    elif level:
        fail(f"the shim chose {level!r}, which Qwen's template rejects: only low, medium and "
             "xhigh exist, and a bad one fails every request")
    else:
        fail("the shim sent no X-Effort header: it is forwarding requests without adding a "
             "level, so the model runs at the preset's server-wide default")
    # The CJK ban rides on the same request (scripts/gen_no_cjk.py -> biases/). A shim that
    # adds nothing here is serving the model with no ban at all, which nothing else notices
    # until a project comes back with Chinese in it.
    if banned and banned.isdigit() and int(banned) > 0:
        ok(f"the shim sent a logit_bias banning {banned} CJK tokens")
    else:
        fail("the shim sent no logit_bias: no biases/<gguf stem>.json for this model, or the "
             "shim predates it. make cjk-bias, then restart the effort units")


def check_approval_context() -> None:
    """Does a gateway session's approval context survive the thread a plugin tool lands on?

    The TUI and the desktop are two renderers over one `tui_gateway` backend, and both
    gates this stack owns -- `escalate` and the orchestrator gate -- reach the human
    through it. `tui_gateway/server.py` marks the session by setting HERMES_GATEWAY_SESSION,
    HERMES_EXEC_ASK and HERMES_INTERACTIVE in `os.environ`; a plugin tool is dispatched on
    another thread. Were that marking a contextvar instead, the mark would not propagate,
    `_is_gateway_approval_context()` would be false there, and a gate that fails closed
    would refuse every orchestrator and every escalation -- silently, in the only interface
    this profile uses.

    What this does NOT prove: that a notify listener is registered for the live session, so
    the prompt actually reaches a screen. That is per-session wiring, observable only in a
    running client, and it is the manual half of
    docs/issues/escalation/02-prove-the-tui-gate.md.
    """
    print("approval gate (the path both the TUI and the desktop use)")
    import threading

    from tools.approval_context import _is_gateway_approval_context, _is_interactive_cli

    marks = {"HERMES_GATEWAY_SESSION": "1", "HERMES_EXEC_ASK": "1", "HERMES_INTERACTIVE": "1"}
    saved = {k: os.environ.get(k) for k in marks}
    try:
        os.environ.update(marks)                      # what tui_gateway/server.py does
        seen: dict = {}

        def on_another_thread() -> None:              # what a plugin tool dispatch does
            seen["gateway"] = _is_gateway_approval_context()
            seen["interactive"] = _is_interactive_cli()

        worker = threading.Thread(target=on_another_thread)
        worker.start()
        worker.join(timeout=10)
        if worker.is_alive():
            fail("the approval-context probe thread hung")
        elif seen.get("gateway") and seen.get("interactive"):
            ok("a gateway session's marking reaches the thread a plugin tool is dispatched on")
        else:
            fail(f"a plugin tool's thread does not see the gateway session "
                 f"(gateway={seen.get('gateway')!r}, interactive={seen.get('interactive')!r}): "
                 "both gates would fail closed in the TUI and the desktop")

        for key in marks:
            os.environ.pop(key, None)
        unmarked: dict = {}
        unmarked_worker = threading.Thread(
            target=lambda: unmarked.update(gateway=_is_gateway_approval_context()))
        unmarked_worker.start()
        unmarked_worker.join(timeout=10)
        if unmarked.get("gateway"):
            fail("an unmarked thread reports a gateway approval context, so the probe above "
                 "proves nothing")
        else:
            ok("an unmarked session is not mistaken for one that can answer")
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


# The profiles that read the operator's own data, and the plugin each one is allowed. Must
# agree with LOCAL_ONLY_IDS / PROFILE_PLUGIN_* in the Makefile (tests/test_stack.py checks
# that the repo side agrees; this function checks the INSTALL against it).
# profile id -> the private plugins it is allowed, exactly. `buddy` carries several: a voice
# turn has to answer in seconds, and there is no synchronous cross-profile call in Hermes to
# borrow a capability with. It is on this list for the same reason as the other two -- it hears
# whatever is said at the desk, and compaction ships a whole conversation to whatever
# auxiliary.compression names.
# What each named profile is linked, exactly. Two profiles, because mail, calendar and diurnus
# stopped being profiles on 2026-12-17 and became plugins the two entrypoints carry: a quick
# lookup through a card cost a dispatcher tick and a cold session, which was a heavy answer to
# a question that turned out to be about WRITING, not about reading. See the sixth amendment to
# docs/decisions/0006.
LOCAL_ONLY_PROFILES = {
    # The robot: its body, plus Paweł's own data read-only. `read_only: true` in its own
    # diurnus.yaml is what withholds the one tool here that can write.
    "buddy": {"private/agenda", "private/diurnus", "private/mail", "private/stackchan"},
    # The card receiver. Not private data at all -- it spends the subscription.
    "claudius": {"trismegistos/escalate"},
}
# The profiles that read a STORE of the operator's data and therefore carry the handling
# skills. buddy does not: it has no `skills` toolset to surface them with, because every
# toolset is prompt weight on a profile whose budget is latency.
# Nothing: neither remaining named profile carries skills. buddy has no `skills` toolset to
# surface them with (every toolset is prompt weight on a profile whose budget is latency), and
# the claudius worker reads one card and forwards it.
PRIVATE_SKILL_PROFILES = ()
# Keys that would let a local-only profile reach a remote model. Emptied by
# `make profile-strip-credentials`; present-and-set means the restriction is off.
REMOTE_KEYS = ("ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY")


def _env_values(path: Path) -> dict:
    """`.env` as a dict, values unparsed. Not a dotenv parser -- just enough to answer
    "is this key set", which is the only question here."""
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    return values


# The host binaries the private plugins shell out to. Registered is not the same as
# working: the calendar profile resolved `calendar_agenda` perfectly and then got a gcalcli
# traceback, because the gateway's PYTHONPATH made it import python 3.14's pydantic_core.
_HOST_TOOL_PROBE = """
import json, sys
sys.path.insert(0, {plugins!r})
from agenda import gcalcli, settings as a_cfg
from mail import notmuch, settings as m_cfg
out = {{}}
try:
    out["calendar"] = len(gcalcli.agenda(1, a_cfg.DEFAULTS)["events"])
except Exception as exc:
    out["calendar_error"] = f"{{type(exc).__name__}}: {{exc}}"[:200]
try:
    out["mail"] = len(notmuch.search("date:7d..", 3, m_cfg.DEFAULTS)["threads"])
except Exception as exc:
    out["mail_error"] = f"{{type(exc).__name__}}: {{exc}}"[:200]
json.dump(out, sys.stdout)
"""


def check_private_host_tools() -> None:
    """Do notmuch and gcalcli actually answer? Run them the way the plugins do.

    These are the capabilities the mail, calendar and buddy profiles exist to provide, and
    everything else in this file proves only that the TOOLS are reachable. A tool that
    resolves and then raises is indistinguishable from a working one until somebody asks.
    """
    print("private host tools (notmuch, gcalcli)")
    repo = Path(__file__).resolve().parents[1]
    probe = _HOST_TOOL_PROBE.format(plugins=str(repo / "plugins" / "private"))
    try:
        proc = subprocess.run([sys.executable, "-c", probe],
                              capture_output=True, text=True, timeout=180)
        result = json.loads(proc.stdout) if proc.returncode == 0 else {}
    except (OSError, subprocess.SubprocessError, ValueError):
        result = {}
    if not result:
        warn("could not run the host tools (is pyyaml available to this python?)")
        return
    for name, label in (("calendar", "gcalcli"), ("mail", "notmuch")):
        if f"{name}_error" in result:
            fail(f"{label} failed: {result[f'{name}_error']}")
        else:
            ok(f"{label} answers ({result[name]} rows)")


def check_low_effort_shim() -> None:
    """The fixed-low shim the mail and calendar profiles talk to.

    Separate from the Laya shim on purpose, and the reason is the failure mode: with one
    shim and a per-request rule, a wrong mapping would route those profiles to the default
    policy silently -- and the default when nothing names a level is `xhigh`, which the
    chat template states itself ("Supported types are xhigh (default), medium, and low").
    So: not reachable is a FAIL here, because the alternative to a loud failure is the
    operator's mail quietly running at the most expensive level nobody chose.
    """
    print("low-effort shim (mail, calendar)")
    url = os.environ.get("TRISMEGISTOS_EFFORT_LOW_URL", "http://127.0.0.1:8091/v1")
    try:
        with urllib.request.urlopen(f"{url}/models", timeout=5) as response:
            served = [m.get("id") for m in (json.load(response).get("data") or [])]
    except Exception as exc:                                        # noqa: BLE001
        fail(f"not answering on {url} ({type(exc).__name__}): "
             "`systemctl --user enable --now trismegistos-effort-low`")
        return
    if "orchestrator" in served:
        ok(f"answering on {url}; serves {served}")
    else:
        fail(f"{url} serves {served}, not ['orchestrator']")


# Run inside a subprocess with HERMES_HOME pointed at the profile: plugin discovery and
# config resolution are process-global, so asking these questions in-process would answer
# them for the default profile no matter which home was named.
_SESSION_TOOLS_PROBE = """
import json, sys
from hermes_cli.config import load_config
from hermes_cli.plugins import discover_plugins
from tools.toolsets import _get_platform_tools, _select_tool_names
from tools.schemas import get_tool_definitions
discover_plugins(force=True)
config = load_config() or {}
# Hermes' OWN resolution, not a re-reading of the key: an ABSENT platform_toolsets.cli
# does not mean "unrestricted", it means _platform_default_toolset("cli") -- `hermes-cli`.
# Modelling it as None was this probe's first bug and it hid the very failure the rule
# exists for: with None the plugin tools are all present and the check passed while a real
# session had none of them.
# EVERY declared surface, not one. A profile is reached from the wrapper (`cli`) and from
# the desktop (`local`), and they resolve separately -- calendar had 28 tools on cli and
# ZERO on local, because `local` was never declared and fell to the synthetic
# `hermes-local` composite. Probing one surface proves nothing about the other.
# The surfaces that MUST work, union whatever else is declared. Iterating only the
# declared ones makes an undeclared surface invisible -- which is the exact bug this
# rule exists for: `local` was missing and therefore never probed.
surfaces = sorted({"cli", "local"} | set((config.get("platform_toolsets") or {})))
disabled = ((config.get("agent") or {}).get("disabled_toolsets")) or None
out = {}
for surface in surfaces:
    enabled = sorted(_get_platform_tools(config, surface, include_default_mcp_servers=True))
    # Two layers, and only the second one is what the model is handed. _select_tool_names is
    # the REQUESTED set, before a tool's own availability check runs; get_tool_definitions is
    # what a request carries. They disagreed by three for a fortnight after `browser` and
    # `computer_use` were disabled, and this check happily reported the larger number.
    out[surface] = {"toolsets": enabled,
                    "tools": sorted(_select_tool_names(enabled, disabled, quiet_mode=True) or [])}
# Definitions in a SECOND pass, after every requested set is in hand: get_tool_definitions
# runs each tool's own availability check, and in a bare probe process that leaves plugin
# tools unavailable for every surface resolved after it -- which emptied buddy's session and
# failed five checks the first time this was tried in one pass.
for surface, resolved in out.items():
    defs = get_tool_definitions(resolved["toolsets"], disabled, quiet_mode=True) or []
    resolved["handed"] = sorted({(d.get("function") or {}).get("name") for d in defs} - {None})
json.dump(out, sys.stdout)
"""


def _session_tools(profile_home: Path) -> dict | None:
    """Per surface, the tool names a session in *profile_home* would be given, or None."""
    env = dict(os.environ, HERMES_HOME=str(profile_home))
    env.pop("HERMES_TUI_TOOLSETS", None)
    try:
        proc = subprocess.run([sys.executable, "-c", _SESSION_TOOLS_PROBE],
                              capture_output=True, text=True, timeout=180, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return None


# The tools each local-only profile exists to provide. A profile whose session does not
# carry these is a profile that cannot do its job -- which is exactly how this failed once:
# the plugin loaded and registered both tools, and the session had neither.
PROFILE_TOOLS = {
    # The robot's body, plus the five readers it answers questions from.
    "buddy": ("stackchan_say", "stackchan_status", "stackchan_battery",
              "mail_search", "mail_show", "calendar_agenda",
              "diurnus_today", "diurnus_backlog"),
    # The worker's whole job: start the run, watch it, report on the card.
    "claudius": ("claude_task", "claude_status", "kanban_comment", "kanban_complete"),
}
#: Tools that must NOT reach a profile's session. The positive list above cannot express this
#: and it is the half that matters here: `read_only` withholding `diurnus_note` from the robot
#: is the entire reason the three plugins could come back into a no-think profile at all. A
#: regression would be invisible -- the robot would simply start committing.
PROFILE_TOOLS_FORBIDDEN = {"buddy": ("diurnus_note", "diurnus_edit", "diurnus_drop")}
# Tools that can put data somewhere the operator did not choose. Having no remote
# credential keeps a remote MODEL out; these keep the AGENT from carrying the data out
# itself, which is a different hole and was a real one: the calendar profile went looking
# for Google Calendar through `manage_connections` and a browser rather than calling
# calendar_agenda, because `coding` is a composite that expands to include both.
EGRESS_MARKERS = ("browser_", "web_search", "web_extract", "manage_connections",
                  "vision_analyze", "code_execution")


#: What the desktop roster paints, read from ``<home>/assets/avatar.<ext>``
#: (gateway/session_group_controls.py, _has_avatar). The DEFAULT profile's home is the home
#: ROOT, which is why it is not under profiles/.
AVATAR_EXTS = ("png", "jpg", "webp")


def check_gateway_service() -> None:
    """Is the gateway a background service, or something an app window is holding up?

    buddy needs the first: the robot talks to a socket the gateway owns, and a brain that
    only exists while a desktop menu entry is running is not one a robot can rely on.

    NRestarts is checked because of how this failed when it was installed: `gateway run`
    found a standalone gateway already serving the profile, printed "nothing to start" and
    exited 0, and `Restart=always` turned that into a loop at six seconds a cycle. The unit
    reads `active` throughout -- only the counter says otherwise.
    """
    print("gateway service")
    unit = None
    units = Path.home() / ".config" / "systemd" / "user"
    if units.is_dir():
        unit = next((u.name for u in units.glob("hermes-gateway-*.service")), None)
    if unit is None:
        warn("not installed as a service -- it only runs while something starts it "
             "(`make gateway`)")
        return

    def _systemctl(*args: str) -> str:
        try:
            return subprocess.run(["systemctl", "--user", *args], capture_output=True,
                                  text=True, timeout=20).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    state, enabled = _systemctl("is-active", unit), _systemctl("is-enabled", unit)
    restarts = _systemctl("show", unit, "-p", "NRestarts", "--value") or "0"
    if state != "active":
        fail(f"{unit} is {state or 'unknown'}, not active")
    elif enabled != "enabled":
        fail(f"{unit} is active but {enabled or 'not enabled'} -- it will not come back")
    elif restarts.isdigit() and int(restarts) > 3:
        fail(f"{unit} has restarted {restarts} times -- a `gateway run` that finds another "
             "gateway already serving this profile exits 0 and systemd respawns it")
    else:
        ok(f"{unit}: active, enabled, {restarts} restarts")
    # Linger is what makes it survive a logout, which is the whole point for the robot.
    linger = subprocess.run(["loginctl", "show-user", os.environ.get("USER", ""), "-p", "Linger"],
                            capture_output=True, text=True).stdout.strip()
    (ok if linger.endswith("yes") else warn)(
        "linger enabled (survives logout)" if linger.endswith("yes")
        else "linger is off -- the service stops when you log out")


def _is_profile_wrapper(path: Path) -> bool:
    """Is this file one of ours -- a launcher `make profiles` wrote for a named profile?

    The marker is the line `bin/profile.in` puts at the top of every wrapper. Reading the
    file beats comparing directories: Claude Code's own native installer also lands in
    ~/.local/bin, and that one is not a shadow.
    """
    try:
        return "Generated by `make profiles`" in path.read_text(encoding="utf-8", errors="replace")[:400]
    except OSError:
        return False


def check_gateway_environment() -> None:
    """Can the RUNNING gateway reach the tools a turn needs?

    Moving it to a systemd service lost the environment `bin/trismegistos.in` gives an
    interactive session, and the first symptom was Hermes refusing every terminal call with
    "Docker CLI not found": the unit's baked PATH is the generic FHS one, and docker lives
    in /run/current-system/sw/bin on this host. Nothing reported it -- the service was
    active, enabled and serving telegram the whole time.
    """
    print("gateway environment")
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    unit = next((u.stem for u in unit_dir.glob("hermes-gateway-*.service")), None) if unit_dir.is_dir() else None
    if unit is None:
        warn("no gateway service; its environment is whatever started it")
        return
    try:
        pid = subprocess.run(["systemctl", "--user", "show", unit, "-p", "MainPID", "--value"],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        env = Path(f"/proc/{pid}/environ").read_bytes().decode(errors="replace").split("\0")
    except (OSError, subprocess.SubprocessError, ValueError):
        warn(f"{unit} is not running; cannot read its environment")
        return
    values = dict(e.split("=", 1) for e in env if "=" in e)
    path = values.get("PATH", "")
    # claude is here and not only in check_claude on purpose: that one resolves the binary
    # in THIS process, which has a login shell's PATH, and reported 2.1.223 while the
    # gateway could not find it at all -- `claude_task` failed with "command not found"
    # and the model went looking for it in the container.
    for tool in ("docker", "graft", "claude"):
        found = next((d for d in path.split(":") if d and (Path(d) / tool).exists()), None)
        (ok if found else fail)(
            f"{tool} on the gateway's PATH ({found})" if found else
            f"{tool} is NOT on the gateway's PATH -- every turn that needs it fails "
            "(`make enable-gateway` writes the drop-in)")
        # ...and that it is the tool and not a namesake. The gateway's own drop-in carries
        # $BIN_DIR, where every profile launcher lives, so a profile named after a binary
        # shadows it for the gateway too -- which is the process the escalation rung runs in.
        if found and _is_profile_wrapper(Path(found) / tool):
            fail(f"{found}/{tool} is a Hermes profile launcher, not {tool}: the gateway would "
                 f"run the profile. Rename the profile and re-run `make profiles`")
    # The .env is NOT asked of this environment, and that is the fix rather than a gap.
    # /proc/<pid>/environ is the environment at exec; the keys used to be there because the
    # drop-in carried `EnvironmentFile=-$HERMES_HOME/.env`, and that line is what makes
    # `hermes gateway ensure` answer service_identity_unverified -- it stops the gateway and
    # then refuses to start it. gateway/run.py loads the same file itself at import and
    # again per turn, so the keys reach the AGENT without reaching its exec environment.
    # Whether a platform actually connected is `check_gateway_platforms`, from the
    # gateway's own verdict; what is left to check here is that the line stays gone.
    # See docs/makefile-notes.md#gateway-env.
    dropin = unit_dir / f"{unit}.service.d" / "10-trismegistos.conf"
    carried = [l for l in dropin.read_text().splitlines() if l.startswith("EnvironmentFile")] \
        if dropin.is_file() else []
    if carried:
        fail(f"{dropin.name} carries {carried[0]!r}: Hermes refuses to verify a unit with a "
             "non-empty EnvironmentFiles, so the next `make reload-hermes` stops the gateway "
             "and cannot start it again (reason_code service_identity_unverified)")
    else:
        ok("the drop-in carries no EnvironmentFile (the gateway reads $HERMES_HOME/.env itself)")

    # The ssh agent socket, which is what lets the diurnus plugin pull and push the journal.
    # A --user unit inherits no agent socket, and the failure mode is the one the deleted
    # `buddy-diurnus.service` demonstrated for weeks: `git pull` answers "Could not read from
    # remote repository" on every call, the plugin falls back to the local checkout, and the
    # only evidence is a line in a journal nobody reads. So BOTH halves are checked -- the
    # drop-in declaring it, and the socket actually being there, because a stale %t path
    # (a gpg-agent that never started this boot) reads exactly like a correct configuration.
    sock = values.get("SSH_AUTH_SOCK", "")
    if not sock:
        fail("the gateway has no SSH_AUTH_SOCK: the journal can be read but never pulled or "
             "pushed, and `diurnus_note` will commit locally and fail to send "
             "(`make enable-gateway` writes the drop-in)")
    elif not Path(sock).exists():
        fail(f"the gateway's SSH_AUTH_SOCK points at {sock}, which does not exist -- the "
             "gpg-agent has not started with ssh support this boot, so every pull fails")
    else:
        ok(f"the gateway can reach the ssh agent ({sock})")
    env_file = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes")) / ".env"
    try:
        keys = [l.split("=", 1)[0] for l in env_file.read_text().splitlines()
                if l[:1].isalpha() and "=" in l and l.split("=", 1)[1].strip()]
    except OSError as exc:
        fail(f"{env_file} cannot be read ({exc}): the gateway loads it at startup, so every "
             "credential in it is absent from the agent")
        return
    mode = oct(env_file.stat().st_mode & 0o777)[2:]
    (ok if mode == "600" else warn)(
        f"{env_file.name}: {len(keys)} key(s) set, mode {mode}"
        + ("" if mode == "600" else " -- secrets should be owner-only"))
    # The home channel is configured as a `${VAR}` ref so the chat id stays out of git
    # (profile/config.yaml, platforms.telegram.home_channel). An unexpanded ref is worse
    # than no home channel at all: `_home_chat_id` returns the literal "${...}" as a chat id
    # and the send fails at Telegram instead of saying the home is unset.
    try:
        raw = (env_file.parent / "config.yaml").read_text()
    except OSError:
        return
    # Only the variables this repo declares as .env-backed. config.yaml also carries
    # ${HERMES_SESSION_ID} and ${HERMES_SKILL_DIR}, which Hermes substitutes per session and
    # per skill -- asking .env for those would report two failures that are not failures.
    declared = {l.split("=", 1)[0] for l in
                (Path(__file__).resolve().parent.parent / "profile" / "env.example")
                .read_text().splitlines() if l[:1].isalpha() and "=" in l}
    for var in sorted(set(re.findall(r"\$\{(?:env:)?([A-Z_][A-Z0-9_]*)\}", raw)) & declared):
        if var in keys:
            ok(f"config.yaml's ${{{var}}} has a value in .env")
        else:
            fail(f"config.yaml references ${{{var}}} and .env does not set it: the ref stays "
                 "literal, so whatever reads it gets the placeholder rather than a value "
                 "(platforms.telegram.home_channel is the one that does this)")


def check_avatars() -> None:
    """Every avatar this repo ships is installed, and still points back here.

    Linked rather than copied so it is versioned with the profile — which means it has the
    same failure mode as config.yaml: `hermes profile create` rebuilds the directory around
    it and a detached or missing file shows up as a generated blob in the roster, with
    nothing to say why.
    """
    print("profile avatars")
    repo = Path(__file__).resolve().parents[1]
    home = Path(os.environ["HERMES_HOME"])
    shipped = [("default", repo / "profile", home)]
    shipped += [(d.name, d, home / "profiles" / d.name)
                for d in sorted((repo / "profiles").iterdir()) if d.is_dir()]
    found = False
    for name, source, target in shipped:
        for ext in AVATAR_EXTS:
            if not (source / f"avatar.{ext}").is_file():
                continue
            found = True
            installed = target / "assets" / f"avatar.{ext}"
            if not installed.exists():
                fail(f"{name}: avatar.{ext} is in the repo but not installed -- `make profiles`")
            elif not installed.is_symlink():
                fail(f"{name}: assets/avatar.{ext} is a real file, detached from this repo")
            else:
                ok(f"{name}: avatar.{ext} installed, linked to this repo")
    if not found:
        ok("no avatars shipped (the roster paints generated ones)")


def check_private_profiles() -> None:
    """The confidentiality restriction, checked against what is INSTALLED rather than what
    the repo says.

    The restriction is that mail and the calendar are read by the local orchestrator and
    never by Claude or OpenRouter, and nothing at runtime can enforce it: a tool handler
    cannot see which model is about to receive its output. So it rests on four facts about
    the install, and this is where they are checked. Three of them are about what EXISTS
    (which plugin is discoverable where, which credential is present); the fourth, that a
    human does not paste a mail into a card on the other board, is not checkable at all
    and is recorded in decision 0006 rather than here.
    """
    print("named profiles (buddy, claudius)")
    home = Path(os.environ["HERMES_HOME"])

    # 1. The default profile DOES see them, and this rule is the inverse of what it was until
    #    2026-12-17. The restriction used to be "mail and the calendar must not be discoverable
    #    from a profile that talks to a remote model", enforced by keeping `private` out of
    #    this home. It is retired: the orchestrator carries all three on purpose, because a
    #    quick lookup through a card cost a dispatcher tick and a cold session. What replaced
    #    it is in rule 1b below -- the conversation that may now hold a mail body must not be
    #    compacted off this machine.
    if (home / "plugins" / "private").exists():
        ok("the default profile carries the private plugins (mail, calendar, journal)")
    else:
        fail("plugins/private is NOT linked into the default profile: mail_search, "
             "calendar_agenda and diurnus_* reach no ordinary session (`make install`)")

    # 1b. ...and therefore every auxiliary task here runs on the local model. `compression` is
    #    handed the WHOLE conversation and `title_generation` fires unprompted; with mail in
    #    that conversation, an OpenRouter pin here is the leak the retired restriction existed
    #    to prevent. Titling is expected OFF: it is the only unprompted one and the least
    #    useful.
    try:
        import hermes_yaml
        default_cfg = hermes_yaml.safe_load((home / "config.yaml").read_text()) or {}
    except Exception as exc:                                        # noqa: BLE001
        fail(f"cannot read the default profile's config.yaml: {exc}")
        default_cfg = {}
    aux = default_cfg.get("auxiliary") or {}
    remote = [task for task in ("compression", "title_generation")
              if (aux.get(task) or {}).get("enabled", True)
              and ((aux.get(task) or {}).get("provider") not in (None, "", "auto")
                   or (aux.get(task) or {}).get("model"))]
    if remote:
        fail(f"the default profile pins auxiliary {remote} off the local model while carrying "
             "mail_show: a compaction would ship somebody's mail to that provider")
    elif (aux.get("title_generation") or {}).get("enabled", True):
        warn("title_generation is on in the default profile: it is local, but it is also the "
             "only auxiliary task that fires unprompted, for a string nobody reads twice")
    else:
        ok("the default profile keeps every auxiliary task local, titling off")

    for profile_id, plugin in sorted(LOCAL_ONLY_PROFILES.items()):
        profile_home = home / "profiles" / profile_id
        if not profile_home.is_dir():
            warn(f"profile '{profile_id}' is not created yet (`make profiles` says how)")
            continue

        # 2. Exactly what it is meant to carry, across every namespace. Named rather than
        #    counted: `claudius` is linked out of `trismegistos/` and the robot out of
        #    `private/`, and a plugin that appears in the wrong home is the failure this
        #    catches -- the robot acquiring `claude_task`, say.
        installed = set()
        for namespace in ("private", "trismegistos"):
            root = profile_home / "plugins" / namespace
            if root.is_dir():
                installed |= {f"{namespace}/{entry.name}" for entry in root.iterdir()
                              if entry.is_dir() or entry.is_symlink()}
        expected = set(plugin or ())
        if installed == expected:
            ok(f"{profile_id}: {sorted(expected) or 'no plugin'} and nothing else")
        else:
            fail(f"{profile_id}: expected {sorted(expected) or 'nothing'}, "
                 f"found {sorted(installed) or 'nothing'}")

        # The config must still be THIS repo's file. Hermes writes config.yaml when it
        # seeds its default plugins, and the write replaces a symlink with a regular copy
        # -- the profile detaches and every rule below starts checking a stale snapshot.
        # Measured on `buddy`: three bundled plugins in plugins.enabled and a 4191-byte
        # file where a link had been. `security.allow_lazy_installs: false` is what stops
        # it; this is what notices if that ever stops working.
        config_link = profile_home / "config.yaml"
        if not config_link.is_symlink():
            fail(f"{profile_id}: config.yaml is DETACHED (a real file, not this repo's) "
                 "-- run `make profiles`")
        elif "trismegistos/profiles" not in str(config_link.resolve()):
            fail(f"{profile_id}: config.yaml points outside this repo: {config_link.resolve()}")
        else:
            ok(f"{profile_id}: config.yaml is this repo's file")

        # 3. No remote credential. `hermes profile create` copies these out of the parent
        #    home, so this regresses whenever a profile is recreated rather than drifting
        #    slowly -- which is why it is a FAIL and not a warning.
        values = _env_values(profile_home / ".env")
        live = [key for key in REMOTE_KEYS if values.get(key)]
        if live:
            fail(f"{profile_id}: {live} set in {profile_home}/.env -- run `make profiles`")
        else:
            ok(f"{profile_id}: no remote credentials")

        # 4. Every auxiliary task on the main (local) model. compression ships the WHOLE
        #    conversation and title_generation fires unprompted; a pin here would route the
        #    operator's mail to OpenRouter without any tool being involved.
        config_path = profile_home / "config.yaml"
        try:
            import hermes_yaml
            config = hermes_yaml.safe_load(config_path.read_text()) or {}
        except Exception as exc:                                    # noqa: BLE001
            fail(f"{profile_id}: cannot read {config_path}: {exc}")
            continue
        auxiliary = config.get("auxiliary") or {}
        pinned = [task for task in ("compression", "title_generation")
                  if (auxiliary.get(task) or {}).get("provider") not in (None, "", "auto")
                  or (auxiliary.get(task) or {}).get("model")]
        if pinned:
            fail(f"{profile_id}: auxiliary {pinned} pinned off the local model")
        else:
            ok(f"{profile_id}: every auxiliary task inherits the local model")

        # 5. A system prompt that says what the profile is for. SOUL.md and not
        #    `agent.coding_instructions`: operator instructions are emitted only when the
        #    coding posture is active (`if not self.is_coding: return [], [], []`), and a
        #    dispatched worker is not an interactive coding session -- so they would
        #    silently not appear. SOUL.md is identity slot #1 and loads unconditionally.
        if (profile_home / "SOUL.md").exists():
            ok(f"{profile_id}: SOUL.md states what the profile is for")
        else:
            fail(f"{profile_id}: no SOUL.md -- the worker starts with no stated purpose")

        # 6. Only the skills this data needs. `hermes profile create` seeds
        #    `autonomous-ai-agents` even under --no-skills, which is neither needed here nor
        #    harmless: it is context paid on every turn to no purpose.
        skills_root = profile_home / "skills"
        # Hermes keeps its own state in there (.bundled_manifest, .curator_state); those are
        # not skills and `make profiles` deliberately leaves them alone.
        skills = sorted(p.name for p in skills_root.iterdir()
                        if not p.name.startswith(".")) if skills_root.is_dir() else []
        if profile_id not in PRIVATE_SKILL_PROFILES:
            ok(f"{profile_id}: no skills of its own, by design")
        elif "private-data" not in skills:
            fail(f"{profile_id}: the private-data skill is not installed (skills: {skills or 'none'})")
        elif len(skills) > 5:
            fail(f"{profile_id}: {len(skills)} skills installed, expected a hand-picked few: {skills}")
        else:
            ok(f"{profile_id}: skills {skills}")

        # 7. The tools actually reach a session. This is the rule that was missing when the
        #    mail profile came up with no mail tools at all: checking that the plugin
        #    registers them is NOT the same question. Toolset resolution falls through to
        #    "the configured CLI toolsets" whenever the coding posture is inactive, and with
        #    no platform_toolsets key that default is `hermes-cli` -- neither `coding` nor
        #    any plugin tool. The plugin was loaded the whole time.
        session = _session_tools(profile_home)
        if session is None:
            fail(f"{profile_id}: could not resolve the session's tool surface")
        else:
            for surface, resolved in sorted(session.items()):
                have = set(resolved["tools"])
                leaked = [tool for tool in sorted(have)
                          if any(tool.startswith(m) or tool == m for m in EGRESS_MARKERS)]
                missing = [t for t in PROFILE_TOOLS[profile_id] if t not in have]
                forbidden = [t for t in PROFILE_TOOLS_FORBIDDEN.get(profile_id, ())
                             if t in have]
                if forbidden:
                    fail(f"{profile_id}/{surface}: {forbidden} IS in the session and must not "
                         f"be -- check `read_only` in {profile_home}/diurnus.yaml; a profile "
                         "that does not think must not be able to commit")
                elif missing:
                    fail(f"{profile_id}/{surface}: {missing} not in the session "
                         f"(toolsets {resolved['toolsets']}) -- declare "
                         f"platform_toolsets.{surface}")
                elif "terminal" not in have:
                    fail(f"{profile_id}/{surface}: no terminal() "
                         f"(toolsets {resolved['toolsets']})")
                elif leaked:
                    fail(f"{profile_id}/{surface}: {leaked} in the session -- add the "
                         "toolset to agent.disabled_toolsets")
                else:
                    ok(f"{profile_id}/{surface}: {list(PROFILE_TOOLS[profile_id])} reach "
                       f"the session ({len(have)} tools)")

        # 8. It listens in Polish. Hermes' default is `en` and a profile with no `stt:`
        #    block of its own silently inherits it -- which is how three of five profiles
        #    came to listen in English. A wrong language is not an error anywhere: the
        #    transcript comes back as plausible nonsense.
        stt = config.get("stt") or {}
        if stt.get("language") == "pl":
            ok(f"{profile_id}: listens in Polish on {(stt.get('local') or {}).get('model')}")
        else:
            fail(f"{profile_id}: stt.language is {stt.get('language')!r}, not 'pl' -- "
                 "Polish speech will be transcribed as English")

        # 9. It speaks with the local voice. Hermes' default provider is `edge` -- a cloud
        #    service -- and an absent `tts:` block inherits it, which for these profiles is
        #    the egress hole again under another name.
        tts = config.get("tts") or {}
        if tts.get("provider") == "piper":
            ok(f"{profile_id}: speaks locally as {(tts.get('piper') or {}).get('voice')}")
        else:
            fail(f"{profile_id}: tts.provider is {tts.get('provider')!r}, not 'piper' -- "
                 "an absent block means `edge`, which sends the audio off this machine")

        # The voice FILE, which is a separate question from the voice name. Without
        # `voices_dir` the path is per-profile, so a named profile starts empty and tries to
        # fetch 63 MB on its first spoken reply -- the desktop's "Piper voice download
        # failed". Checked on disk, because a configured path that is not there is the same
        # outcome as no path at all.
        voice_name = (tts.get("piper") or {}).get("voice")
        voices_dir = (tts.get("piper") or {}).get("voices_dir")
        if not voices_dir:
            fail(f"{profile_id}: tts.piper.voices_dir unset -- it will fetch its own copy")
        elif not (Path(voices_dir).expanduser() / f"{voice_name}.onnx").is_file():
            fail(f"{profile_id}: {voice_name}.onnx missing from {voices_dir} -- "
                 "the first spoken reply will try to download it")
        else:
            ok(f"{profile_id}: the voice file is on disk, shared")

        # 10. A registered platform is not a started one. The gateway builds an adapter only
        #    for a platform its config enables (gateway/config.py:782), so a profile whose
        #    plugin registers one must say so here too -- otherwise the plugin loads, every
        #    tool resolves, and no socket is ever opened for the device.
        if profile_id == "buddy":
            platforms = ((config.get("gateway") or {}).get("platforms") or {})
            if (platforms.get("buddy") or {}).get("enabled") is True:
                ok(f"{profile_id}: the robot's platform is enabled, not just registered")
            else:
                fail(f"{profile_id}: platform `buddy` is registered but not enabled -- "
                     "the gateway will never open a listener for the device")

            # 10b. And it registers as `trusted_inbound`. The robot's source carries no
            #    `user_id` -- there is no person behind it to allowlist or pair, only a
            #    figurine -- and `_hm_admit_event` drops an unauthorized source that has none
            #    with a single `logger.debug` and a bare `return None`
            #    (gateway/run_inbound.py:235-240). Every symptom of its absence points
            #    somewhere else: the HTTP surface answers 202, the device plays the keepalive
            #    silence, the turn window stays busy, and no session is created in any profile.
            #    It cost an afternoon of bisecting Hermes, so it is asserted rather than
            #    remembered.
            #
            #    Read off the source and not the registry: the registry is not populated in
            #    this pass, and what this guards against is the line being deleted as
            #    mysterious -- which, with no log above DEBUG, is exactly how it would go.
            _adapter_src = (Path(__file__).resolve().parents[1]
                            / "plugins/private/stackchan/adapter.py").read_text(encoding="utf-8")
            if "trusted_inbound=True" in _adapter_src:
                ok(f"{profile_id}: the robot's clips are trusted inbound, so they reach the agent")
            else:
                fail(f"{profile_id}: the stackchan adapter does not register `trusted_inbound` -- "
                     "every clip will be dropped at the ingress gate for having no user_id, silently")

            # The gate that stops a turn on silence recognises core's empty-transcript sentinel
            # by its own words. If that wording changes upstream, the gate stops dropping
            # anything -- the robot goes back to saying "nie słyszę" at every door and cough,
            # which is noisy rather than deaf, and is exactly the kind of silent regression
            # worth a check. Read from the pinned Hermes rather than remembered.
            try:
                from gateway import run_inbound_transcription as _stt_src
                from hermes_plugins.private__stackchan import heard as _heard  # noqa: F401
                _marker_present = _heard.SILENCE_MARKER in Path(_stt_src.__file__).read_text(
                    encoding="utf-8")
            except Exception:                                           # noqa: BLE001
                # The plugin is imported under a different name per Hermes home; fall back to
                # the repo's own copy, which is the file that would be edited anyway.
                _heard_src = (Path(__file__).resolve().parents[1]
                              / "plugins/private/stackchan/heard.py").read_text(encoding="utf-8")
                _marker = _heard_src.split('SILENCE_MARKER = "')[1].split('"')[0]
                from gateway import run_inbound_transcription as _stt_src
                _marker_present = _marker in Path(_stt_src.__file__).read_text(encoding="utf-8")
            if _marker_present:
                ok(f"{profile_id}: the silence sentinel the clip gate matches still exists in core")
            else:
                fail(f"{profile_id}: core no longer says what the clip gate looks for -- every "
                     "wake-word false firing will become a spoken 'nie słyszę' again "
                     "(plugins/private/stackchan/heard.py: SILENCE_MARKER)")

        # 11. The container has no network. The plugins run HOST-side, so notmuch and gcalcli
        #    are unaffected; the container writes an extract to a mounted path and needs
        #    nothing from the network to do it. Without this, `curl` from terminal() is an
        #    egress path no credential check and no disabled toolset would catch. Verified
        #    through the real backend: NO-DNS, EGRESS=000.
        if (config.get("terminal") or {}).get("docker_network") is False:
            ok(f"{profile_id}: the container is air-gapped (--network=none)")
        else:
            fail(f"{profile_id}: terminal.docker_network is not false -- curl from "
                 "terminal() leaves the machine")

        # 12. No children. A child inherits the parent's toolsets and the blocked-tool set
        #    is a hardcoded frozenset, so the tool cannot be withheld from one.
        if "delegation" in ((config.get("agent") or {}).get("disabled_toolsets") or []):
            ok(f"{profile_id}: delegation off, so no child can carry the text out")
        else:
            fail(f"{profile_id}: delegation is enabled -- a child could be spawned remote")

        # 13. The journal is not reachable as FILES. `diurnus` is the only profile allowed
        #    near it, and tools are only half of that: every other profile mounts the whole
        #    projects tree, so without a mask the journal is one `cat` away from a session
        #    that has no diurnus tool at all -- and `cat` is not something a tool check sees.
        _check_journal_mount(profile_id, config)


#: The journal's own checkout, and the empty directory mounted over it everywhere else.
JOURNAL_ROOT = "/srv/data/projects/placek/diurnus-data"


def _check_journal_mount(profile_id: str, config: dict) -> None:
    """Either the profile does not mount the journal's tree, or it masks the journal out.

    `diurnus` reaches the journal host-side, through its plugin, and mounts no part of the
    projects tree at all -- which is what makes "only diurnus has access" enforceable rather
    than promised. Every other profile mounts `/srv/data/projects`, so the same claim needs an
    empty read-only directory over the journal's path; docker honours a mount over a subpath
    of another mount whatever the order.
    """
    mounts = (config.get("terminal") or {}).get("docker_volumes") or []
    targets = [str(m).split(":")[1] for m in mounts if str(m).count(":") >= 1]
    covers = [m for m in targets if JOURNAL_ROOT == m or JOURNAL_ROOT.startswith(m.rstrip("/") + "/")]
    if profile_id == "diurnus":
        if covers:
            fail(f"diurnus: the container mounts {covers} which covers the journal -- the "
                 "point of this profile is that the files are reachable only through its "
                 "tools, host-side")
        else:
            ok("diurnus: the journal is not mounted into its container either")
        return
    if not covers:
        ok(f"{profile_id}: does not mount the journal's tree")
    elif JOURNAL_ROOT in targets:
        ok(f"{profile_id}: the journal is masked out of the container")
    else:
        fail(f"{profile_id}: mounts {covers} and does not mask {JOURNAL_ROOT} -- the journal "
             "is readable from this profile's shell with no diurnus tool involved")


# What this repo's own plugins put in front of the DEFAULT profile's agent. Registering
# them is a different question from the session having them, and only the second one
# matters -- see check_default_session.
DEFAULT_PROFILE_TOOLS = ("claude_task", "claude_status", "claude_stop",
                         "record_outcome", "graft_wire",
                         # The card door and the wait that makes a board usable from one turn.
                         "claude_card", "heavy_card", "kanban_await",
                         # Paweł's own data, read here and written in the one place it may be:
                         # this is the profile that thinks before it commits.
                         "mail_search", "mail_show", "calendar_agenda",
                         "diurnus_today", "diurnus_backlog", "diurnus_note", "diurnus_edit",
                         "diurnus_drop")


def check_default_session() -> None:
    """Do this repo's plugin tools reach a session in the DEFAULT profile, on every surface?

    The private profiles have been asked this since the mail profile came up with no mail
    tools; the default profile never was, and it had the same hole for longer. Toolset
    resolution only reaches `coding` -- where every plugin here registers -- through the
    `focus` posture, which needs an interactive surface AND a code-workspace cwd
    (agent/coding_context.py). Telegram is not an interactive coding platform at all, so a
    message to the bot reached an agent with no escalate, no claude_task and no graft_wire,
    while the same agent in a TUI started inside the repo had all three. `local`/`desktop`
    defaulted to a composite that expands to nothing: zero tools.

    So this asks the session, not the registry, and it asks every declared surface.
    """
    print("default profile session")
    home = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))
    session = _session_tools(home)
    if session is None:
        fail("could not resolve the default profile's session tool surface")
        return
    for surface, resolved in sorted(session.items()):
        # `tools` is the REQUESTED set and stays the basis of every assertion here and in
        # the named-profile checks, which share this probe: a bare probe process registers
        # this repo's plugin tools into the toolsets but does not get them into
        # get_tool_definitions, so asserting on that layer emptied buddy's session and failed
        # five checks. `handed` is the model-facing count, reported beside it because the two
        # are different numbers and the smaller one is what the prompt actually carries.
        have = set(resolved["tools"])
        missing = [t for t in DEFAULT_PROFILE_TOOLS if t not in have]
        if not have:
            fail(f"default/{surface}: the session gets NO tools at all "
                 f"(toolsets {resolved['toolsets']}) -- declare platform_toolsets.{surface}")
        elif missing:
            fail(f"default/{surface}: {missing} not in the session "
                 f"(toolsets {resolved['toolsets']}) -- add `coding` to "
                 f"platform_toolsets.{surface}; registering a tool is not the same as a "
                 "session having it")
        else:
            handed = len(resolved.get("handed") or [])
            extra = f", {handed} of them in the definitions a request carries" \
                if handed and handed != len(have) else ""
            ok(f"default/{surface}: {len(have)} tools{extra}, including this repo's own")
    # The research tool is the one the profile's rules tell the agent to prefer, and it is
    # NOT in `coding` -- so a surface given `coding` alone would lose it silently.
    for surface, resolved in sorted(session.items()):
        if "web_research" not in set(resolved["tools"]):
            warn(f"default/{surface}: no web_research, though the profile's rules tell the "
                 "agent to prefer it (the `coding` toolset does not carry it)")

    # And the second layer: being IN the session is not being callable. Hermes defers every
    # plugin tool behind tool_search/tool_describe/tool_call and activates that bridge on
    # the first deferrable tool. The local model cannot drive it -- given the schema it
    # needed, it spent a whole turn budget alternating tool_search with "I MUST use
    # tool_call now" and never issued the call -- so a bridge that is on is a toolset that
    # is gone. `defer` cannot exempt a plugin tool; `enabled: off` is the only lever.
    from tools import deferral
    cfg = deferral.load_config()
    hidden = [t for t in DEFAULT_PROFILE_TOOLS
              if deferral.is_deferrable_tool_name(t, cfg.effective_defer_tools)]
    if cfg.enabled != "off" and hidden:
        fail(f"tools.tool_search.enabled is {cfg.enabled!r}, so {hidden} are hidden behind "
             "the tool_search bridge -- the local model cannot drive it and loops on "
             "tool_search instead of calling the tool. Set tools.tool_search.enabled: off")
    else:
        ok(f"tool_search bridge off: {len(hidden)} plugin tool(s) stay directly callable")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    check_profile()
    check_plugins()
    check_memory()
    check_approval_context()
    check_tui_gate()
    check_tools()
    check_gateway_platforms()
    check_gateway_service()
    check_gateway_environment()
    check_avatars()
    check_default_session()
    check_private_profiles()
    check_private_host_tools()
    if not args.offline:
        check_low_effort_shim()
    check_claude()
    if not args.offline:
        check_llama()
        check_effort()
    if failures:
        print(f"\n{len(failures)} check(s) failed")
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
