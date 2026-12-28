import copy
import importlib.util
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stack", ROOT / "scripts" / "stack.py")
stack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stack)


def effort_port() -> int:
    """The Makefile owns the shim's port; read it rather than hardcode a copy that drifts."""
    makefile = (ROOT / "Makefile").read_text()
    return int(re.search(r"^EFFORT_PORT \?= (\d+)$", makefile, re.M).group(1))


PRESETS = """
[*]
flash-attn = on
load-mode = mmap

[big]
model = /models/big.gguf
ctx-size = 131072
cache-type-k = q4_0
cache-type-v = q4_0
parallel = 1
load-on-startup = true
"""
SHIM = "http://127.0.0.1:8090/v1"
CONFIG = {
    "model": {"default": "big", "provider": "llama-router", "context_length": 131072, "base_url": SHIM},
    "custom_providers": [{"name": "llama-router", "model": "big", "models": {"big": {}}, "base_url": SHIM}],
    "delegation": {"model": "big", "max_concurrent_children": 1, "max_iterations": 60, "base_url": SHIM},
    "plugins": {"enabled": ["mnemosyne", "trismegistos/announce", "trismegistos/graft",
                            "trismegistos/escalate", "trismegistos/gate"]},
    "memory": {"provider": "mnemosyne"},
    "security": {"allow_lazy_installs": False},
    "skills": {"auto_load": ["verify", "delegate"]},
    "agent": {"coding_context": "focus"},
}


ESCALATE = {"workdir_roots": ["/srv/data/projects"], "background_timeout_s": 7200,
            "background_max_turns": 60, "background_max_turns_ceiling": 200}


def check(presets=PRESETS, config=CONFIG, port=8090, escalate=None, local=None):
    return stack.problems(stack.parse(presets), config, port,
                          ESCALATE if escalate is None else escalate, local=local)


def edited(**paths):
    """CONFIG with dotted paths replaced, e.g. edited(**{"model.context_length": 65536})."""
    cfg = copy.deepcopy(CONFIG)
    for path, value in paths.items():
        *parents, leaf = path.split(".")
        node = cfg
        for p in parents:
            node = node[p]
        node[leaf] = value
    return cfg


def test_the_repo_itself_is_consistent():
    presets = stack.parse((ROOT / "llama" / "presets.ini").read_text())
    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    # The repo's own plugins/ tree too: `make install` links these namespaces into the
    # Hermes home, so a directory here that cannot load is one the agent tries to load.
    local = stack.local_plugins(ROOT / "plugins")
    assert stack.problems(presets, config, effort_port(), local=local) == []


def test_there_is_exactly_one_preset():
    """The premise of this stack: one model. A second preset means something crept back in."""
    presets = stack.parse((ROOT / "llama" / "presets.ini").read_text())
    assert stack.models(presets) == ["orchestrator"]


def test_a_consistent_stack_has_no_problems():
    assert check() == []


def test_context_length_must_match_the_orchestrator_ctx_size():
    [msg] = check(config=edited(**{"model.context_length": 65536}))
    assert "must match" in msg and "131072" in msg


def test_context_below_hermes_minimum_is_refused():
    small = PRESETS.replace("ctx-size = 131072", "ctx-size = 32768")
    assert any("below Hermes' minimum" in m
               for m in check(small, edited(**{"model.context_length": 32768})))


def test_delegation_must_name_a_preset_with_as_many_slots_as_children():
    assert any("delegation.model is 'coder'" in m for m in check(config=edited(**{"delegation.model": "coder"})))
    [msg] = check(config=edited(**{"delegation.max_concurrent_children": 3}))
    assert "parallel = 1" in msg
    no_parallel = PRESETS.replace("parallel = 1\n", "")
    assert any("sets no parallel" in m for m in check(no_parallel))


def test_the_local_provider_may_only_list_presets():
    cfg = edited(**{"custom_providers": [{"name": "llama-router", "model": "big", "base_url": SHIM,
                                          "models": {"big": {}, "coder": {}}}]})
    [msg] = check(config=cfg)
    assert "'coder'" in msg


def test_every_base_url_must_be_the_shim():
    """Pointed at llama.cpp directly everything still works, and the effort dial quietly
    becomes the preset's server-wide default with Laya never asked."""
    router = "http://127.0.0.1:8088/v1"
    [msg] = check(config=edited(**{"model.base_url": router, "delegation.base_url": router,
                                   "custom_providers": [{"name": "llama-router", "model": "big",
                                                         "models": {"big": {}}, "base_url": router}]}))
    assert "does not point at the effort shim" in msg and "8090" in msg
    # A child that bypasses the shim while the parent goes through it is the subtler bug.
    [msg] = check(config=edited(**{"delegation.base_url": router}))
    assert "the same URL" in msg and "delegation.base_url" in msg


def test_mixed_kv_cache_types_under_flash_attention_are_refused():
    mixed = PRESETS.replace("cache-type-v = q4_0", "cache-type-v = q8_0")
    [msg] = check(mixed)
    assert "q4_0" in msg and "q8_0" in msg
    assert check(mixed.replace("flash-attn = on", "flash-attn = off")) == []


@pytest.mark.parametrize("line", ["n-gpu-layers = 99", "cpu-moe = true", "n-cpu-moe = 36", "ngl = 99"])
def test_hand_placed_layers_would_switch_fit_off(line):
    in_defaults = PRESETS.replace("[*]\n", f"[*]\n{line}\n")
    [msg] = check(in_defaults)
    assert "--fit" in msg and "[*]" in msg
    in_preset = PRESETS.replace("[big]\n", f"[big]\n{line}\n")
    [msg] = check(in_preset)
    assert "[big]" in msg
    assert check(in_preset.replace("[big]\n", "[big]\nfit = off\n")) == []


def test_approvals_off_disables_the_escalation_gate():
    [msg] = check(config=edited(**{"approvals": {"mode": "off"}}))
    assert "auto-approves every Claude Code run" in msg
    # Absent is fine: Hermes defaults to manual.
    assert check() == []


REMOTE = {"delegation.model": "claude-sonnet-5", "delegation.provider": "anthropic",
          "delegation.base_url": None}


def _remote(**extra):
    """CONFIG with delegation pointed at a remote worker, base_url dropped."""
    cfg = edited(**{**REMOTE, **extra})
    cfg["delegation"].pop("base_url")
    cfg["fallback_providers"] = [{"model": "big", "provider": "llama-router", "base_url": SHIM}]
    return cfg


def test_a_remote_worker_is_not_held_to_the_local_slot_rules():
    """A child on an API is not a slot on the router, so preset and `parallel` stop binding.

    The old rules read delegation.model as a preset name and demanded it match the
    preset's slot count. Pointing the worker at Anthropic would have failed both, which is
    the suite blocking a deliberate architecture rather than catching a mistake.
    """
    assert check(config=_remote(**{"delegation.max_concurrent_children": 2})) == []


def test_a_remote_worker_without_a_fallback_chain_is_reported():
    """A usage limit is the remote worker's normal failure, and it has to land somewhere.

    With fallback_providers empty, a child that hits Anthropic's limit dies instead of
    resolving to the local model — and from the orchestrator's side that looks exactly
    like a child that merely failed its check.
    """
    cfg = _remote()
    cfg["fallback_providers"] = []
    [msg] = check(config=cfg)
    assert "fallback_providers" in msg and "limit" in msg


def test_a_preset_name_on_a_remote_provider_is_reported():
    """`orchestrator` means something to llama.cpp and nothing to Anthropic."""
    [msg] = check(config=_remote(**{"delegation.model": "big"}))
    assert "a llama preset" in msg


def test_a_remote_worker_pointed_at_the_local_shim_is_reported():
    """A base_url left behind sends Claude's requests to the effort shim, which answers."""
    cfg = _remote()
    cfg["delegation"]["base_url"] = SHIM
    [msg] = check(config=cfg)
    assert "would go to the local shim" in msg


def test_the_local_delegation_rules_still_hold():
    """The remote branch must not have loosened the local one."""
    [msg] = check(config=edited(**{"delegation.max_concurrent_children": 3}))
    assert "parallel = 1" in msg


def test_a_required_plugin_missing_from_enabled_is_reported():
    # Emptying the list also unselects the memory provider, which is its own rule.
    msgs = [m for m in check(config=edited(**{"plugins": {"enabled": []}}))
            if "none of its tools are registered" in m]
    # One sentence per plugin, so the fix is unambiguous when several are missing.
    assert len(msgs) == len(stack.REQUIRED_PLUGINS)
    assert any("trismegistos/graft is not in plugins.enabled" in m for m in msgs)
    assert any("trismegistos/escalate is not in plugins.enabled" in m for m in msgs)
    assert any("trismegistos/gate is not in plugins.enabled" in m for m in msgs)
    assert any("trismegistos/announce is not in plugins.enabled" in m for m in msgs)
    # Dropping just one is still caught.
    [one] = check(config=edited(**{"plugins": {"enabled":
                                   ["mnemosyne", "trismegistos/announce", "trismegistos/graft",
                                    "trismegistos/gate"]}}))
    assert "trismegistos/escalate" in one


def test_a_top_level_plugin_is_not_mistaken_for_a_namespace(tmp_path):
    """The installed tree is mixed: `hermes plugins install` writes a plugin at the top.

    $HERMES_HOME/plugins/ holds mnemosyne as a plugin directly beside the trismegistos/
    and web/ namespace links. Descending into it would report its own subdirectories as
    plugins that cannot load -- a failure on `make check` with nothing wrong.
    """
    root = tmp_path / "plugins"
    (root / "mnemosyne" / "src").mkdir(parents=True)
    (root / "mnemosyne" / "plugin.yaml").write_text("name: mnemosyne\n")
    (root / "trismegistos" / "graft").mkdir(parents=True)
    (root / "trismegistos" / "graft" / "plugin.yaml").write_text("name: graft\n")

    assert stack.local_plugins(root) == {"mnemosyne": True, "trismegistos/graft": True}


def test_an_empty_top_level_directory_is_an_orphan_not_a_namespace(tmp_path):
    """A half-deleted top-level plugin leaves exactly this: a directory and nothing in it.

    It is the probe's shape one level up, where a catalog install lives. Reading it as an
    empty namespace would report nothing at all, which is how the first one went unnoticed.
    """
    root = tmp_path / "plugins"
    (root / "mnemosyne" / "__pycache__").mkdir(parents=True)

    assert stack.local_plugins(root) == {"mnemosyne": False}


def test_a_plugin_directory_without_a_manifest_is_reported():
    """Discovery is iterdir(), so a leftover directory is offered to the loader as a plugin.

    Deleting a plugin's modules and leaving its __pycache__ behind is the shape this
    catches: nothing on either side of the old rule looked at what is actually on disk.
    """
    local = {"trismegistos/graft": True, "trismegistos/escalate": True,
             "trismegistos/gate": True, "trismegistos/announce": True,
             "trismegistos/probe": False}
    [msg] = check(local=local)
    assert "trismegistos/probe" in msg
    assert "plugin.yaml" in msg


def test_an_enabled_plugin_in_our_own_namespace_must_be_on_disk():
    """The mirror of the required-plugins rule, which only ever looked one way.

    Scoped to this repo's own namespace: `web/` is shared with the plugins Hermes
    bundles, so an enabled `web/tavily` is not this repo's to account for.
    """
    local = {"trismegistos/graft": True, "trismegistos/escalate": True,
             "trismegistos/gate": True, "trismegistos/announce": True}
    enabled = ["mnemosyne", "trismegistos/announce", "trismegistos/escalate",
               "trismegistos/gate", "trismegistos/graft", "trismegistos/probe"]
    [msg] = check(config=edited(**{"plugins": {"enabled": enabled}}), local=local)
    assert "trismegistos/probe" in msg
    assert "plugins.enabled" in msg


def test_an_enabled_plugin_outside_our_namespace_is_not_our_business():
    """Hermes bundles web/tavily and installs mnemosyne into the home; neither is here."""
    local = {"trismegistos/graft": True, "trismegistos/escalate": True,
             "trismegistos/gate": True, "trismegistos/announce": True}
    enabled = ["mnemosyne", "trismegistos/announce", "trismegistos/escalate",
               "trismegistos/gate", "trismegistos/graft", "web/tavily"]
    assert check(config=edited(**{"plugins": {"enabled": enabled}}), local=local) == []


def test_the_disk_rules_are_skipped_when_the_caller_has_no_plugins_dir():
    """check.py runs against the install, where the namespaces may be links or absent."""
    assert check(local=None) == []


def test_delegate_must_stay_auto_loaded():
    [msg] = check(config=edited(**{"skills": {"auto_load": ["verify"]}}))
    # It is the only account of how work is handed to a child or escalated.
    assert "auto_load does not contain `delegate`" in msg


def test_coding_context_must_be_focus():
    [msg] = check(config=edited(**{"agent": {"coding_context": "full"}}))
    # Both plugins register into `coding` because focus collapses the list to it.
    assert "not 'focus'" in msg


def test_the_escalation_settings_must_be_consistent():
    # Absent settings are not an error: the caller may not have them.
    assert stack.problems(stack.parse(PRESETS), CONFIG, 8090, None) == []

    [msg] = check(escalate={**ESCALATE, "workdir_roots": []})
    assert "every workdir is refused" in msg

    [msg] = check(escalate={**ESCALATE, "background_max_turns": 999})
    assert "clamped below itself on every hand-off" in msg


def test_the_repo_s_own_escalate_defaults_are_consistent():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "escalate_settings", ROOT / "plugins" / "trismegistos" / "escalate" / "settings.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert check(escalate=mod.DEFAULTS) == []


def test_keys_the_router_did_not_echo_were_ignored():
    presets = stack.parse(PRESETS)
    file_keys = stack.effective(presets, "big")
    echoed = "[big]\nflash-attn = on\nload-mode = mmap\nmodel = /models/big.gguf\nctx-size = 131072\n" \
             "cache-type-k = q4_0\ncache-type-v = q4_0\nparallel = 1\n"
    assert stack.ignored_keys(file_keys, echoed) == []
    assert stack.ignored_keys({**file_keys, "cache-typ-k": "q4_0"}, echoed) == ["cache-typ-k"]


def test_the_venv_sync_re_applies_plugin_dependencies():
    """`uv sync` prunes the plugin deps Hermes records as pm members, not in uv.lock.

    Without the repair step a bump returns a venv that is correct for Hermes and
    silently missing every plugin dependency, which surfaces only as a plugin that
    fails to load.
    """
    script = (ROOT / "scripts" / "hermes-install.sh").read_text()
    assert "uv sync" in script
    assert "pm repair" in script, "hermes-install.sh must re-apply plugin deps after uv sync"
    assert script.index("uv sync") < script.index("pm repair"), \
        "the repair has to run AFTER the sync that pruned the deps"


def test_every_path_to_the_installer_passes_the_profile_home():
    """`hermes pm repair` records dependency state per home.

    A recipe that reaches hermes-install.sh without HERMES_HOME would repair against
    the default ~/.hermes and leave this profile's plugins broken, so both the stamp
    rule and `bump` (which calls the installer twice, including the rollback) must
    pass it.
    """
    makefile = (ROOT / "Makefile").read_text()
    for line in makefile.splitlines():
        if "hermes-install.sh" in line or "hermes-bump.sh" in line:
            if not line.startswith("\t"):
                continue  # a comment or the .PHONY/prereq list, not a recipe
            assert "HERMES_HOME=" in line, f"recipe reaches the installer without HERMES_HOME: {line.strip()}"


def projects_root() -> str:
    """The Makefile owns the projects root; read it rather than hardcode a copy."""
    makefile = (ROOT / "Makefile").read_text()
    return re.search(r"^PROJECTS\s*\?= (\S+)$", makefile, re.M).group(1)


def test_the_projects_root_agrees_everywhere_it_is_written_down():
    """One tree, three files, and two of them cannot read the Makefile.

    The two plugins refuse any workdir outside this root, and the docker_volumes block
    config.yaml keeps as the way back to `backend: docker` has to mount the same tree at
    the same path. A disagreement means a plugin refuses the very tree a flip back would
    mount, or a flipped-back agent starts in a directory the container cannot see.
    """
    root = projects_root()
    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    for plugin in ("graft", "escalate"):
        settings = (ROOT / "plugins" / "trismegistos" / plugin / "settings.py").read_text()
        assert f'"workdir_roots": ["{root}"]' in settings, f"{plugin} workdir_roots != {root}"
    mounts = config["terminal"].get("docker_volumes")
    if mounts is None:          # the block was dropped, not merely made inert
        return
    assert f"{root}:{root}" in mounts, f"{root} is not bind-mounted at the same path: {mounts}"


def test_the_wrapper_clamps_the_launch_directory_under_a_container_backend():
    """Where a session starts has to follow whichever backend is live.

    Under `backend: docker` only the projects tree is bind-mounted, so a launch from
    outside it hands the container a path it does not have: measured, the agent lands in
    `/root` and nothing says so (decision 0005). The clamp rewrites such a launch to the
    root instead. It was correctly dropped while the terminal ran on the host, where it
    was the thing stopping a session from seeing the checkout it was launched from -- so
    this test is conditional on the backend rather than absolute.

    `pwd -P` holds either way: a shell keeps the spelling you typed, and only the physical
    path is mounted.
    """
    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    backend = str(config["terminal"].get("backend") or "local").strip().lower()
    template = (ROOT / "bin" / "trismegistos.in").read_text()
    makefile = (ROOT / "Makefile").read_text()
    assert "pwd -P" in template, "the wrapper must resolve $PWD, not pass the typed spelling"

    if backend == "local":
        assert "@PROJECTS@" not in template, (
            "on the host backend the clamp is the bug: a session launched outside the tree "
            "could not see the checkout it came from")
        return
    assert 'case "$workdir" in' in template, "a container backend needs the clamp"
    assert "@PROJECTS@" in template, "the clamp needs the projects root substituted in"
    assert "s|@PROJECTS@|$(PROJECTS)|g" in makefile, (
        "an unsubstituted @PROJECTS@ would reach the shell as a literal")


def test_every_enabled_platform_plugin_has_its_sdk_extra():
    """An enabled platform whose SDK is not in PM_EXTRAS is a gateway that silently
    carries one fewer platform.

    The adapters do try to install their own SDK (Telegram's
    check_telegram_requirements calls pm.ensure_import("telegram")), and
    security.allow_lazy_installs is off, so that path is closed here: the platform just
    reports unavailable. The Makefile is the only place that can fix it, and config.yaml
    cannot read the Makefile, so the two are pinned together here.
    """
    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    enabled = set(config["plugins"]["enabled"])
    makefile = (ROOT / "Makefile").read_text()
    extras = re.search(r"^PM_EXTRAS\s*\?= (.*)$", makefile, re.M).group(1).split()
    # plugin key -> the pyproject extra whose anchor import the adapter needs.
    sdk_extras = {"platforms/telegram": "telegram", "platforms/discord": "discord",
                  "platforms/slack": "slack", "platforms/matrix": "matrix",
                  "platforms/feishu": "feishu", "platforms/teams": "teams"}
    for key, extra in sorted(sdk_extras.items()):
        if key in enabled:
            assert extra in extras, (
                f"{key} is enabled but PM_EXTRAS has no `{extra}`: with lazy installs off "
                f"the adapter cannot load. PM_EXTRAS is {extras}")
    # ...and the mirror: both lists naming one plugin is a contradiction Hermes resolves
    # silently, so the config would not say what it looks like it says.
    assert not (enabled & set(config["plugins"]["disabled"])), (
        "a plugin is in both plugins.enabled and plugins.disabled")


def test_the_receiver_values_in_prose_match_the_enum():
    """Three files name this enum and only one of them can be run.

    `record_outcome`'s receiver values live in the escalate plugin, but the two places that
    actually get them in front of the model are prose: the coding_instructions rule and the
    verify gate. A value invented there is a tool call the plugin rejects, and nothing in a
    test suite would notice -- this test exists because a draft of the verify step said
    `delegated` for what the code calls `claude`.
    """
    src = (ROOT / "plugins" / "trismegistos" / "escalate" / "outcomes.py").read_text()
    receivers = set(re.search(r"^RECEIVERS = \((.*?)\)$", src, re.M).group(1).replace('"', "").split(", "))
    assert receivers, "could not read RECEIVERS out of the plugin"

    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    [rule] = [r for r in config["agent"]["coding_instructions"] if "record_outcome(" in r]
    prose = {"the coding_instructions rule": rule,
             "the verify gate": (ROOT / "skills" / "verify" / "SKILL.md").read_text()}
    for where, text in prose.items():
        named = set(re.search(r"receiver=<([^>]+)>", text).group(1).split("|"))
        assert named <= receivers, f"{where} names receivers the plugin would reject: {sorted(named - receivers)}"
        assert named == receivers, (
            f"{where} omits {sorted(receivers - named)}: a receiver the model is never told "
            "about is a column of the ledger that never gets written")


def test_the_plugin_checks_report_what_was_registered():
    """Both plugin lines must read `tools_registered`, never the expectation beside them.

    REQUIRED_PLUGINS is the set a plugin MUST register; it is not the set it DID. The
    check printed the constant back and derived the coding-toolset membership test from it
    too, so a tool outside the constant was not merely unlisted -- it went unchecked.
    `record_outcome` shipped on 2026-12-02 and reached 2026-12-14 having never once been
    tested for toolset membership, which is the single trap that check exists for.
    """
    check = (ROOT / "scripts" / "check.py").read_text()
    assert "ok(f\"{key}: loaded, tools {sorted(registered)}\")" in check, (
        "the tools line must print what the plugin registered, not REQUIRED_PLUGINS")
    assert "registered_by_plugin" in check, (
        "the coding-toolset test must be derived from the registered tools, not the constant")
    # Code only. The name survives in this block's own explanatory comment, and a bare
    # substring test would read that as the defect -- the same trap the electron-libraries
    # test above documents.
    toolset_block = check.split('get_toolset("coding")', 1)[1].split("def ", 1)[0]
    code = "\n".join(ln for ln in toolset_block.splitlines() if not ln.lstrip().startswith("#"))
    assert "REQUIRED_PLUGINS" not in code, (
        "deriving `wanted` from REQUIRED_PLUGINS leaves every tool outside it unchecked")


def test_platform_liveness_is_read_from_the_gateway_not_from_env():
    """Whether a gateway platform is live is the gateway's verdict, not .env's.

    The first version of this rule asked the profile's .env for the platform's enable
    credential and called a connected Telegram bot "ready and waiting". Hermes resolves
    credentials through `get_secret`, which reads more than that file, so the token the
    gateway was holding was invisible to the check. The authority is the `platforms` map
    the gateway writes into gateway_state.json; the .env probe may only ever be the
    fallback for when no gateway is running, and must say so rather than pose as a
    verdict.
    """
    check = (ROOT / "scripts" / "check.py").read_text()
    assert "gateway_state.json" in check, (
        "check.py must read the gateway's own platform state, not infer liveness from .env")
    assert "needs_attention" in check, "a connected-but-degraded platform must not read as ok"
    # A recorded pid outliving its process is the trap: without a liveness test, a dead
    # gateway's last good state reports as current.
    assert "/proc/" in check, "the recorded pid must be tested for liveness (stale state file)"


def test_the_terminal_backend_and_its_checkers_agree():
    """`backend: local` moves the checkers from the image to the host.

    ruff/pyright/gitleaks are the only tools that can say a change is WRONG, and the
    sandbox image was the only thing installing them. Under the host backend `make
    check` has to look on the host instead, or it reports a readiness the agent cannot
    use (decision 0004).
    """
    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    backend = str(config["terminal"].get("backend") or "local").strip().lower()
    check = (ROOT / "scripts" / "check.py").read_text()
    assert "def _terminal_backend(" in check, "check.py must read the configured backend"
    if backend == "local":
        assert "_host_checkers()" in check, (
            "terminal.backend is local, so check.py must probe the host for SANDBOX_CHECKERS")


def test_the_sandbox_is_built_on_the_base_the_makefile_builds():
    """Two files name the base image; a disagreement builds the toolbox on a stale layer.

    `sandbox/Dockerfile` carries the tag as an ARG default so the file is buildable on
    its own, and the Makefile passes the same tag as a --build-arg. If they drift, a
    plain `docker build sandbox/` silently uses whatever the default names -- which may
    be an image nothing maintains.
    """
    makefile = (ROOT / "Makefile").read_text()
    dockerfile = (ROOT / "sandbox" / "Dockerfile").read_text()
    base = re.search(r"^SANDBOX_BASE\s+:= (\S+)$", makefile, re.M).group(1)
    default = re.search(r"^ARG BASE_IMAGE=(\S+)$", dockerfile, re.M).group(1)
    assert default == base, f"sandbox/Dockerfile defaults to {default}, the Makefile builds {base}"
    assert "--build-arg BASE_IMAGE=$(SANDBOX_BASE)" in makefile, (
        "the sandbox build must pass the base tag, not rely on the ARG default")
    assert re.search(r"^FROM \$\{BASE_IMAGE\}$", dockerfile, re.M), (
        "sandbox/Dockerfile must build FROM the base, not from a distro image")


def test_the_nixpkgs_pin_is_a_file_the_build_reads_and_the_stamp_carries():
    """The pin is the whole point of the base image: the same shell.nix must resolve to
    the same packages inside the sandbox as in the operator's own direnv.

    A revision that reached the build but not the stamp name would be worse than no pin:
    the file would say one thing and the built image hold another, with `make` reporting
    nothing to do.
    """
    rev = (ROOT / "sandbox" / "nixpkgs.rev").read_text().strip()
    assert re.fullmatch(r"[0-9a-f]{40}", rev), f"not a full git revision: {rev!r}"
    makefile = (ROOT / "Makefile").read_text()
    assert "NIXPKGS_REV   := $(shell cat sandbox/nixpkgs.rev)" in makefile
    assert "--build-arg NIXPKGS_REV=$(NIXPKGS_REV)" in makefile
    assert "$(STATE)/nixbase-$(NIXPKGS_REV).stamp" in makefile, (
        "the base stamp must carry the revision, or a bumped pin rebuilds nothing")
    base = (ROOT / "sandbox" / "base.Dockerfile").read_text()
    assert "ARG NIXPKGS_REV" in base and "${NIXPKGS_REV}" in base


def test_the_sandbox_sweep_does_not_delete_the_base_stamp():
    """Both stamps live in $(STATE) and the toolbox target sweeps its own by glob.

    `sandbox*.stamp` matched the base stamp too, which would have rebuilt ~500 MB of nix
    on every checker bump -- the cost the separate layer exists to avoid.
    """
    makefile = (ROOT / "Makefile").read_text()
    sweeps = re.findall(r"rm -f \$\(STATE\)/(\S+)\.stamp", makefile)
    assert "sandbox-[0-9]*" in sweeps, "the toolbox sweep must not match nixbase-*"
    assert "nixbase-*" in sweeps
    assert "sandbox*" not in sweeps


def test_check_probes_the_setup_tools_where_the_agent_runs():
    """`setup` is a rule skill the agent is expected to follow in the sandbox: shell.nix,
    .envrc, make. Nothing enforced that the sandbox could run any of it."""
    check_py = (ROOT / "scripts" / "check.py").read_text()
    assert 'SANDBOX_SETUP_TOOLS = ("nix", "direnv")' in check_py
    assert "_sandbox_setup_tools(image)" in check_py, (
        "check.py must probe the image, not just define the tuple")
    assert "--user" in check_py and "1000:1000" in check_py, (
        "the probe must run as the uid every agent command runs as "
        "(docker_run_as_host_user), or it proves nothing about writability")
    assert "bash -lc" in check_py, (
        "the probe must ask a login shell too: /etc/profile assigns PATH outright, so "
        "`sh -c` can find both binaries in an image where `bash -lc` finds neither")


def test_check_times_the_path_around_the_model(self=None):
    """The gate that would have caught a logit_bias shape costing 4.5 s a turn.

    Every other check stayed green through it: the ban was sent, the count was right, the
    answers were correct, and the only visible symptom was that every turn took four
    seconds longer than it had to. The number that separates "the model is slow" from
    "the path around the model is slow" is wall minus the server's own
    prompt_ms + predicted_ms, and nothing measured it.
    """
    check_py = (ROOT / "scripts" / "check.py").read_text()
    assert "_check_shim_overhead(base)" in check_py, "check.py must time the shim, not only probe it"
    assert "predicted_ms" in check_py and "prompt_ms" in check_py, (
        "the overhead is a subtraction against the server's own timings, not a raw wall clock")
    assert "TRISMEGISTOS_SHIM_OVERHEAD_S" in check_py, (
        "the threshold must be overridable, so the gate can be proven to fail")
    # Twice, because the first request after a restart pays Laya's cold build and that is
    # per process rather than per turn.
    assert check_py.count("_shim_overhead(base)") >= 2


def test_check_reports_the_model_facing_tool_count_and_asserts_on_the_other_one():
    """Two layers, and `make check` needs both for different jobs.

    `_select_tool_names` is the REQUESTED set; `get_tool_definitions` is what a request
    carries, and they differed by three for as long as `browser` and `computer_use` stayed
    enabled while being unusable. Reporting the larger number is what let that hide. But the
    assertions cannot move to the smaller one: a bare probe process registers this repo's
    plugin tools into the toolsets and does not get them into the definitions, so asserting
    there emptied buddy's session and failed five checks. Hence two keys, and this test
    exists because renaming one of them is what broke it.
    """
    check_py = (ROOT / "scripts" / "check.py").read_text()
    assert '"tools": sorted(_select_tool_names(' in check_py, (
        "`tools` must stay the requested set: every assertion here and in the named-profile "
        "checks reads it")
    assert 'resolved["handed"]' in check_py, "the model-facing count must have its own key"
    assert "get_tool_definitions" in check_py, "the count must come from the definitions layer"


def test_the_desktop_target_hands_electron_its_libraries():
    """electron-builder packages a prebuilt, generic-FHS Electron.

    On NixOS it finds none of its GTK/NSS/X11 libraries and dies on libnspr4.so, and
    ANGLE then dlopens libEGL.so.1, which no linker check can predict. shell.nix owns
    both paths; the target must refuse rather than launch without them, the way
    effort-run refuses without the wheel libs.
    """
    nix = (ROOT / "shell.nix").read_text()
    for var in ("TRISMEGISTOS_ELECTRON_LIBS", "TRISMEGISTOS_ELECTRON_SCHEMAS"):
        assert f"export {var}=" in nix, f"shell.nix must define {var}"
    # The package list only — a name that survives in a neighbouring comment is not in
    # the library path, and an earlier version of this test passed on exactly that.
    body = nix.split("TRISMEGISTOS_ELECTRON_LIBS", 1)[1].split("])}", 1)[0]
    listed = {tok for line in body.splitlines() if not line.lstrip().startswith("#")
              for tok in re.findall(r"[A-Za-z][\w.-]*", line)}
    for pkg in ("libglvnd", "libgbm", "nspr", "nss", "gtk3", "libdrm", "libxkbcommon"):
        assert pkg in listed, f"{pkg} missing from the electron library set: {sorted(listed)}"

    # The wrapper carries it, not `make desktop`: `trismegistos desktop` is what anyone
    # actually types, and the desktop entry Hermes installs calls a bare hermes too.
    template = (ROOT / "bin" / "trismegistos.in").read_text()
    assert '[ "${1:-}" = "desktop" ]' in template, \
        "the wrapper must set the library path for the desktop subcommand"
    assert "@ELECTRON_LIBS@" in template and "@ELECTRON_SCHEMAS@" in template
    assert "export LD_LIBRARY_PATH=" in template and "export GSETTINGS_SCHEMA_DIR=" in template
    assert "exit 2" in template, "refuse when generated without the paths, do not launch"
    # Scoped to that subcommand: a TUI session spawns docker, python and graft.
    guarded = template.split('= "desktop" ]', 1)[1].split("\nfi\n", 1)[0]
    assert "LD_LIBRARY_PATH" in guarded, "the export must sit inside the desktop guard"
    # Without a backend root Desktop offers to install a SECOND, unpinned Hermes into
    # the profile home, outside hermes.rev and `make bump`.
    assert "HERMES_DESKTOP_HERMES_ROOT" in guarded, \
        "Desktop must be pointed at the pinned checkout, or it offers to bootstrap its own"

    makefile = (ROOT / "Makefile").read_text()
    for placeholder in ("@ELECTRON_LIBS@", "@ELECTRON_SCHEMAS@"):
        assert f"s|{placeholder}|" in makefile, f"the wrapper rule must substitute {placeholder}"


def test_the_menu_entry_launches_through_the_wrapper():
    """A launcher launch has to reach the wrapper, and the file has to survive Hermes.

    `hermes desktop` rewrites the two entries it owns on every launch — its app id
    (com.nousresearch.hermes.desktop) and the hermes.desktop alias kept for old taskbar
    pins — so any Exec edited into those is gone by the next start, and both point at a
    bare hermes that gets neither the Electron libraries nor this profile. Ours is a third
    file name, and it has to stay a third file name.
    """
    template = (ROOT / "menu" / "trismegistos.desktop.in").read_text()
    body = [ln for ln in template.splitlines() if not ln.lstrip().startswith("#")]
    keys = dict(ln.split("=", 1) for ln in body if "=" in ln)

    assert keys.get("Exec") == "@WRAPPER@ desktop", \
        "Exec must go through the wrapper: a bare hermes gets no libraries and no HERMES_HOME"
    # A launcher silently ignores an entry missing any of these, which looks exactly like
    # the menu item not existing at all.
    assert body[0] == "[Desktop Entry]", "the group header must be the first non-comment line"
    for key in ("Type", "Name", "Icon", "Terminal", "Categories"):
        assert keys.get(key), f"{key}= is required for the entry to show up and launch"
    assert keys["Type"] == "Application"

    makefile = (ROOT / "Makefile").read_text()
    for placeholder in re.findall(r"@[A-Z_]+@", template):
        assert f"s|{placeholder}|" in makefile, f"the menu rule must substitute {placeholder}"

    # The installed file name, and the two Hermes claims it must not collide with.
    menu = re.search(r"^MENU\s+:= .*/(\S+)$", makefile, re.M)
    assert menu, "the Makefile must name the installed entry in MENU"
    assert menu.group(1) not in ("com.nousresearch.hermes.desktop", "hermes.desktop"), \
        "that name is rewritten by `hermes desktop` on every launch"

    # Installed with everything else, and removed again — a stale Exec in the launcher
    # outlives `make uninstall` otherwise, pointing at a wrapper that is gone.
    assert re.search(r"^install:.*\bmenu\b", makefile, re.M), "`install` must build the menu entry"
    assert re.search(r"^\trm -f .*\$\(MENU\)", makefile, re.M), "`uninstall` must remove it"
    assert re.search(r"^\.PHONY:(?:.*\\\n)*.*\bmenu\b", makefile, re.M), "`menu` must be .PHONY"


DESKTOP_ONLY_EXPORTS = {
    # The library set and schema dir a prebuilt Electron needs on NixOS, and the pinned
    # backend the app must not go looking for itself. Nothing else may differ.
    "LD_LIBRARY_PATH", "GSETTINGS_SCHEMA_DIR", "HERMES_DESKTOP_HERMES_ROOT",
}


def test_the_desktop_inherits_every_export_the_tui_gets():
    """The desktop is a renderer over the same backend, so its environment must not differ.

    `trismegistos` and `trismegistos desktop` are one wrapper: the exports sit in a shared
    prologue and the `desktop` branch adds only what a prebuilt Electron needs. One export
    moved into that branch (or added after it) would give the two surfaces different
    environments -- and the way that surfaces is an escalation or a tool that works in the
    TUI and not in the app, found by a person rather than by this suite.
    """
    wrapper = (ROOT / "bin" / "trismegistos.in").read_text().splitlines()
    branch = next(i for i, line in enumerate(wrapper) if 'if [ "${1:-}" = "desktop" ]' in line)
    closing = next(i for i, line in enumerate(wrapper[branch:], branch) if line == "fi") 

    def exported(lines):
        return {line.strip().removeprefix("export ").split("=", 1)[0].strip()
                for line in lines if line.strip().startswith("export ")}

    shared, desktop_only, after = (exported(wrapper[:branch]),
                                   exported(wrapper[branch:closing]),
                                   exported(wrapper[closing + 1:]))
    assert desktop_only <= DESKTOP_ONLY_EXPORTS, "the desktop branch exports something the TUI never gets"
    assert after == set(), "an export after the desktop branch is reached by neither surface reliably"
    # The two things every surface needs, named rather than implied: without them the
    # backend is a different Hermes and the profile's keys never reach a child process.
    assert {"HERMES_HOME", "PATH"} <= shared
    assert any(line.strip() == ". \"$HERMES_HOME/.env\"" for line in wrapper[:branch]), \
        "the profile's .env is sourced in the shared prologue, not per surface"
    # One exec, outside every branch: both surfaces run the same pinned binary.
    execs = [line for line in wrapper if line.startswith("exec ")]
    assert len(execs) == 1 and "hermes" in execs[0]


def skill_index() -> set:
    """The names in the README's skill index table: every skill, in one flat list."""
    readme = (ROOT / "README.md").read_text()
    section = readme[readme.index("### Skill index"):readme.index("## Troubleshooting")]
    names = set()
    for row in re.findall(r"^\| `([^|]+?)` \|", section, re.M):
        names.update(n.strip(" `") for n in row.split("`, `"))
    return names


def test_the_readme_skill_index_matches_the_skills_on_disk():
    """The index is the only place a skill is advertised, and nothing else checks it.

    It drifted both ways at once: `routing-mode` outlived its deletion by a commit, and a
    skill added without a row is one nobody is told about. Discovery is per-directory, so
    the top-level directories under skills/ are the list.
    """
    on_disk = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    listed = skill_index()
    assert sorted(listed - on_disk) == [], "listed in the README, not in skills/"
    assert sorted(on_disk - listed) == [], "in skills/, missing a README row"


def skill_categories() -> dict:
    """Every skill named by a category table in `skills/README.md`, name -> categories."""
    readme = (ROOT / "skills" / "README.md").read_text()
    bounds = ["## Rule skills", "## Procedures", "## Orchestrators", "## One home per concern"]
    cuts = [readme.index(b) for b in bounds]
    found = {}
    for heading, start, stop in zip(bounds, cuts, cuts[1:]):
        for name in re.findall(r"^\| `([a-z0-9-]+)` \|", readme[start:stop], re.M):
            found.setdefault(name, []).append(heading.removeprefix("## "))
    return found


def skill_tags() -> dict:
    """The category tag each skill declares: name -> tag. Hermes reads metadata.hermes.*."""
    tags = {}
    for skill_md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        front = yaml.safe_load(skill_md.read_text().split("---")[1]) or {}
        hermes = ((front.get("metadata") or {}).get("hermes") or {})
        declared = [t for t in (hermes.get("tags") or []) if t in CATEGORY_TAGS]
        tags[skill_md.parent.name] = declared[0] if len(declared) == 1 else None
    return tags


CATEGORY_TAGS = {"rule": "Rule skills", "procedure": "Procedures", "orchestrator": "Orchestrators"}


DESCRIPTION_CAP = 160
BODY_CAP = 6144


def test_method_indexes_every_rule_skill():
    """`method` is pinned in every session and routes to the rules; a rule missing from its
    index is a rule the agent only finds by luck.

    The act-to-rule table is the whole reason the other twelve rules are NOT auto_loaded:
    16k tokens of standing rules would be an eighth of the window on every turn.
    """
    index = (ROOT / "skills" / "method" / "SKILL.md").read_text()
    missing = sorted(name for name, tag in skill_tags().items()
                     if tag == "rule" and name != "method" and f"`{name}`" not in index)
    assert missing == [], "rule skills absent from method's index"


def test_no_description_outgrows_its_cap():
    """A description is context load paid on EVERY turn, whether or not the skill fires.

    Thirty-odd of them were 6.0 KB before this cap; the cure is tighter wording, never a
    dropped trigger branch, so a skill that genuinely needs more branches than 160 bytes
    can hold is a conversation and not a silent edit.
    """
    too_long = {}
    for skill_md in sorted((ROOT / "skills").glob("*/SKILL.md")):
        front = yaml.safe_load(skill_md.read_text().split("---")[1]) or {}
        size = len(str(front.get("description") or ""))
        if size > DESCRIPTION_CAP:
            too_long[skill_md.parent.name] = size
    assert too_long == {}, f"descriptions over {DESCRIPTION_CAP} bytes"


def test_no_skill_body_outgrows_its_cap():
    """A SKILL.md is paid in full on every load, and a `ship` run loads a dozen of them.

    The cure is disclosure, not deletion: a section too long for the body moves into a
    reference file beside the skill, behind a pointer that says when to follow it, so it
    costs nothing until that branch runs. Reference files carry no cap for the same reason.
    """
    too_long = {p.parent.name: p.stat().st_size
                for p in sorted((ROOT / "skills").glob("*/SKILL.md"))
                if p.stat().st_size > BODY_CAP}
    assert too_long == {}, f"SKILL.md over {BODY_CAP} bytes"


def test_every_pointer_in_a_skill_resolves():
    """Disclosure only works if the pointer finds its file.

    Moving a section out and mistyping its link turns a rule into a rule nobody can reach,
    which is worse than the long body it replaced.
    """
    broken = []
    for md in sorted((ROOT / "skills").rglob("*.md")):
        if any(part in (".curated", "autonomous-ai-agents") for part in md.parts):
            continue
        for target in re.findall(r"\]\((?!https?://|mailto:)([^)#]+)", md.read_text()):
            # Siblings only, and nothing from a template or an example: a path with a
            # directory in it, or a placeholder name, is illustrating a layout rather than
            # pointing at a file (`state/overview.md`, `./NN-slug.md`).
            if not target.endswith(".md") or "/" in target:
                continue
            if re.search(r"(^|[-/])(slug|NN|\d{4}-title)", target):
                continue
            if not (md.parent / target).exists():
                broken.append(f"{md.relative_to(ROOT)} -> {target}")
    assert broken == [], "pointers with no file behind them"


def test_every_skill_declares_the_category_its_table_claims():
    """The tag is the category's one home: the gate hook reads it, this test holds it honest.

    `skills/README.md` is what a human reads and `metadata.hermes.tags` is what the harness
    reads, so a skill whose tag and table disagree would gate (or not gate) against what the
    documentation promises.
    """
    tags, found = skill_tags(), skill_categories()
    missing = sorted(n for n, t in tags.items() if t is None)
    assert missing == [], "no single category tag in metadata.hermes.tags"
    mismatched = {n: (t, found.get(n)) for n, t in tags.items()
                  if found.get(n) != [CATEGORY_TAGS[t]]}
    assert mismatched == {}, "tag disagrees with the category table in skills/README.md"


def test_every_skill_sits_in_exactly_one_category():
    """`skills/README.md` is the category map, and a skill with no category has no shape.

    The three shapes decide what may be written into a skill (a rule holds no steps, a
    procedure no cross-run state, an orchestrator no rules), so an uncategorised skill is
    one nobody checked against its neighbours. Same per-directory list as the index above.
    """
    on_disk = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    found = skill_categories()
    assert sorted(set(found) - on_disk) == [], "categorised in skills/README.md, not in skills/"
    assert sorted(on_disk - set(found)) == [], "in skills/, missing from a category table"
    assert {n: c for n, c in found.items() if len(c) > 1} == {}, "named by two categories"


def test_a_selected_memory_provider_that_is_not_enabled_is_reported():
    """`memory.provider` replaces the built-in store, so an unloaded one means no memory."""
    enabled = ["trismegistos/announce", "trismegistos/escalate", "trismegistos/gate",
               "trismegistos/graft"]
    [msg] = check(config=edited(**{"plugins": {"enabled": enabled}}))
    assert "memory.provider is 'mnemosyne'" in msg and "plugins.enabled does not name it" in msg


def test_a_home_that_may_install_catalog_defaults_is_reported():
    """That write detaches config.yaml from this repo: it enabled four plugins once."""
    [msg] = check(config=edited(**{"security": {"redact_secrets": True}}))
    assert "allow_lazy_installs is not off" in msg
    assert "detaches the profile" in msg


def test_lazy_installs_left_on_explicitly_is_reported_too():
    """`false` is the only accepted value: a truthy one is the behaviour, not a typo."""
    [msg] = check(config=edited(**{"security": {"allow_lazy_installs": True}}))
    assert "allow_lazy_installs is not off" in msg


# ── The profile topology (decision 0006) ────────────────────────────────────
# Four profiles, two boards. These rules exist because the confidentiality restriction
# rests on configuration rather than on code that can refuse: nothing at runtime knows
# which model is about to receive a tool's output, so the guarantee is only as good as
# these files agreeing with each other.

MAKEFILE = (ROOT / "Makefile").read_text()
WRAPPER_TEMPLATE = (ROOT / "bin" / "trismegistos.in").read_text()
PROFILE_TEMPLATE = (ROOT / "bin" / "profile.in").read_text()


def _make_var(name: str) -> list[str]:
    """A `:=` list variable out of the Makefile, so a test reads the live value."""
    match = re.search(rf"^{re.escape(name)}\s*:?=\s*(.*)$", MAKEFILE, re.M)
    assert match, f"{name} is not set in the Makefile"
    return match.group(1).split()


def _profile_config(profile_id: str) -> dict:
    return yaml.safe_load((ROOT / "profiles" / profile_id / "config.yaml").read_text())


def test_the_private_namespace_reaches_the_orchestrator_and_the_robot():
    """The exclusion that WAS the whole confidentiality restriction, and is now its opposite.

    Plugin discovery scans `<home>/plugins`, so a namespace in PLUGIN_NS is one every session
    in that home can see. `private` was kept out of it for as long as the rule was "mail and
    the calendar must not be discoverable from a profile that talks to a remote model". On
    2026-12-17 that rule retired: a lookup through a card cost a dispatcher tick and a cold
    session, and the fear it was answering turned out to be about WRITING, not reading. The
    orchestrator carries all three plugins now, and what replaced the exclusion is narrower --
    `read_only` for the one plugin that can write, and local `auxiliary` in the profile that
    reads this data (both asserted elsewhere in this file).

    `PRIVATE_NS` stays as a name: `make profiles` still links `private/*` per named profile,
    which is how the robot gets its read-only set and nothing else.
    """
    assert "private" in _make_var("PRIVATE_NS"), "the namespace name is still needed per profile"
    # PLUGIN_NS is computed, so what is asserted is the SHAPE of the expression: a plain
    # wildcard over plugins/*/ with nothing filtered out of it. `_make_var` reads the Makefile
    # as text and cannot expand `$(patsubst …)`.
    expression = " ".join(_make_var("PLUGIN_NS"))
    assert "wildcard" in expression and "plugins/*/" in expression
    assert "filter-out" not in expression, (
        "plugins/private is excluded from the default home again: mail_search, "
        "calendar_agenda and diurnus_* would reach no ordinary session")
    assert (ROOT / "plugins" / "private").is_dir()


@pytest.mark.parametrize("profile_id", ["buddy", "claudius"])
def test_a_local_only_profile_cannot_spawn_a_child(profile_id):
    """A child inherits the parent's toolsets, and DELEGATE_BLOCKED_TOOLS in
    agent/subagents/toolsets.py is a hardcoded frozenset rather than a config key -- so
    mail_show cannot be withheld from a child by configuration. No children is the only
    answer that holds."""
    assert "delegation" in (_profile_config(profile_id)["agent"]["disabled_toolsets"] or [])


@pytest.mark.parametrize("profile_id", ["buddy", "claudius"])
def test_a_local_only_profile_runs_every_auxiliary_task_on_the_main_model(profile_id):
    """The two leaks a tool restriction cannot reach. `compression` ships the whole
    conversation and `title_generation` a few hundred tokens of it, both unprompted. In
    the default profile both are pinned to OpenRouter to keep side jobs off the GPU's one
    slot; in these profiles that pin would be the restriction defeated by a performance
    tweak."""
    auxiliary = _profile_config(profile_id)["auxiliary"]
    for task in ("compression", "title_generation"):
        assert auxiliary[task]["provider"] == "auto", f"{profile_id}: {task} must inherit"
        assert not auxiliary[task]["model"], f"{profile_id}: {task} must not pin a model"


@pytest.mark.parametrize("profile_id", ["buddy", "claudius"])
def test_a_local_only_profile_names_exactly_its_own_plugin(profile_id):
    """mail gets private/mail and calendar gets private/agenda -- one each, never both.
    Linking the namespace wholesale would put both manifests in both profiles, which is
    the easy mistake and reads identically in `make profiles` output."""
    expected = _make_var(f"PROFILE_PLUGIN_{profile_id}")
    assert _profile_config(profile_id)["plugins"]["enabled"] == expected


def test_the_local_only_profiles_are_the_ones_whose_wrapper_drops_credentials():
    """An ABSENT key is not no key: Hermes falls back to the process environment, so a
    profile launched from a shell that exports ANTHROPIC_API_KEY authenticates fine. The
    wrapper's `unset` is what makes it true at the point it is read -- and it must be
    inside the block `make profiles` keeps only for local-only profiles."""
    block = PROFILE_TEMPLATE.split("@LOCAL_ONLY_BEGIN@")[1].split("@LOCAL_ONLY_END@")[0]
    for key in ("ANTHROPIC_API_KEY", "OPENROUTER_API_KEY"):
        assert key in block, f"{key} is not unset in the local-only block"
    assert "unset" in block
    # And the Makefile must strip them from the profile's own .env as well: the wrapper
    # covers a launch through it, the .env covers every other way in.
    assert "profile-strip-credentials" in MAKEFILE
    # Two named profiles carry no remote credential: the robot (it hears whatever is said at
    # the desk) and the claudius worker (the subscription pays for its runs, and an API key in
    # its env would quietly meter them instead). Neither carries skills: buddy has no `skills`
    # toolset to surface them with, and the worker reads one card.
    assert set(_make_var("LOCAL_ONLY_IDS")) == {"buddy", "claudius"}
    # And the hand-picked skill set is gone with the profiles that carried it: the orchestrator
    # reads the operator's data now and carries the whole skills/ tree, so there is no subset
    # to curate and no `profile-skills` target to curate it with.
    assert "PRIVATE_SKILL_IDS" not in MAKEFILE and "profile-skills" not in MAKEFILE


def test_no_profile_is_named_after_a_binary_it_would_shadow():
    """A profile id is also a launcher in $BIN_DIR, and $BIN_DIR comes first on PATH.

    `profiles/claude/` existed for four hours on 2026-12-17 and in that time `command -v
    claude` answered with a Hermes launcher -- for the shell, for `$(CLAUDE_DIR)` baked into
    the gateway's drop-in, and for `runner.resolve_bin`, which resolves the escalation rung
    with `shutil.which("claude")`. The rung would have escalated to Hermes. Hence `claudius`.
    """
    shadowed = {"claude", "hermes", "docker", "graft", "git", "python", "trismegistos"}
    clash = set(_make_var("PROFILE_IDS")) & shadowed
    assert not clash, f"{clash}: a profile of that name hides the binary on PATH"
    # The gateway's PATH is built from the real binary's directory, not from whatever
    # `command -v` happens to answer -- the launchers are filtered out by their own marker.
    assert "grep -q 'Generated by `make profiles`'" in MAKEFILE


def test_every_declared_profile_has_a_config_in_this_repo():
    for profile_id in _make_var("PROFILE_IDS"):
        assert (ROOT / "profiles" / profile_id / "config.yaml").is_file(), profile_id
    # ...and nothing in profiles/ is left unwired, which is the direction that rots: a
    # config added here and not declared is a profile `make profiles` never installs.
    on_disk = {p.name for p in (ROOT / "profiles").iterdir() if p.is_dir()}
    assert on_disk == set(_make_var("PROFILE_IDS"))


def test_turning_delegation_off_leaves_the_orchestrator_a_way_to_hand_work_over():
    """With `delegate_task` gone, the kanban tools are the only handoff -- and
    `agent.coding_context: focus` collapses the toolset to `coding` plus MCP servers
    (agent/coding_context.py, _posture_toolsets), which does not include them. So the two
    settings are one decision: disabling the toolset without pinning the replacement
    leaves a profile that cannot delegate and cannot queue either.
    """
    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    delegation_off = "delegation" in (config["agent"].get("disabled_toolsets") or [])
    pin = re.search(r"^export HERMES_TUI_TOOLSETS=(\S+)$", WRAPPER_TEMPLATE, re.M)
    if not delegation_off:
        return  # delegation is back on; the pin is then optional rather than required
    assert pin, "delegate_task is off and no toolset pin gives the orchestrator kanban"
    pinned = pin.group(1).split(",")
    assert "kanban" in pinned, "no handoff: kanban is not in the pinned toolsets"
    # `coding` has to be named again rather than added to: an explicit pin is what STOPS
    # the focus collapse, so a pin of just `kanban` would lose terminal() and the rest.
    assert "coding" in pinned, "the pin replaces the focus collapse; coding must be in it"


def test_the_local_profiles_talk_to_the_low_effort_shim_not_the_judge():
    """Reading an agenda is not a reasoning problem, and the dial only exists in a shim:
    Qwen3.8 reads reasoning_effort out of chat_template_kwargs and Hermes has no
    main-model request override to put it there (only delegation.request_overrides).

    Pointing these profiles straight at llama.cpp is the tempting fix and the wrong one --
    with no reasoning_effort at all the template defaults to XHIGH, which its own error
    message states: "Supported types are xhigh (default), medium, and low."
    """
    low_port = re.search(r"^EFFORT_LOW_PORT \?= (\d+)$", MAKEFILE, re.M)
    assert low_port, "EFFORT_LOW_PORT is not set in the Makefile"
    expected = f"http://127.0.0.1:{low_port.group(1)}/v1"
    judge_port = effort_port()
    for profile_id in ("claudius",):
        config = _profile_config(profile_id)
        assert config["model"]["base_url"] == expected, profile_id
        assert str(judge_port) not in config["model"]["base_url"], \
            f"{profile_id} is on the Laya shim; it should be on the fixed-low one"
        for provider in config["custom_providers"]:
            assert provider["base_url"] == expected, f"{profile_id}: {provider['name']}"


def test_the_fixed_shim_unit_pins_its_level_and_never_explores():
    """One template, one unit per FIXED_SHIMS entry. Two shims rather than one with a
    per-request rule, because a wrong mapping inside a single shim would route a profile to
    the DEFAULT policy silently -- and the template's default when nothing names a level is
    `xhigh`, the most expensive rather than the least."""
    unit = (ROOT / "systemd" / "trismegistos-effort-fixed.service.in").read_text()
    assert "Environment=EFFORT=@EFFORT@" in unit
    # An explored turn runs REAL work at the non-greedy effort, for an experiment that only
    # exists to tune a threshold for CODE work. These turns are not in that sample.
    assert "Environment=EFFORT_EXPLORE=" not in unit
    # It must not depend on the ~5.6 GB torch venv: a fixed effort never builds the judge.
    assert "EFFORT_VENV" not in unit and "WHEEL_LIBS" not in unit

    shims = {entry.split(":")[0]: entry.split(":") for entry in _make_var("FIXED_SHIMS")}
    assert set(shims) == {"low", "none"}
    # UNITS is DERIVED from FIXED_SHIMS by $(foreach ...) rather than listed, which is the
    # invariant worth pinning: a shim added to one list cannot then be missing from the
    # other. Reading the expanded value would mean running make, and the live unit is
    # already probed by `make check`.
    assert "$(foreach s,$(FIXED_SHIMS),trismegistos-effort-" in MAKEFILE
    assert "FIXED_UNITS" in MAKEFILE and "$(FIXED_UNITS)" in MAKEFILE
    # Distinct ports, or one shim silently never starts.
    ports = [spec[2] for spec in shims.values()]
    assert len(set(ports)) == len(ports), f"two shims on one port: {ports}"


def test_the_private_extract_root_is_mounted_into_the_local_profiles_only():
    """The mechanism behind the reference rule, and the only part of it that does not
    depend on anybody following a rule: Hermes' file tools follow the terminal backend, so
    `read_file` resolves inside the container exactly as terminal() does. A profile without
    the mount cannot read the path even knowing it exactly.

    It must NOT be the scratch root from decision 0002 -- that lives inside
    /srv/data/projects, which heavy mounts read-write, so an extract there would read as a
    precaution and be plain text to Claude.
    """
    root = re.search(r"^PRIVATE_ROOT\s+\?=\s*(\S+)$", MAKEFILE, re.M)
    assert root, "PRIVATE_ROOT is not set in the Makefile"
    leaf = root.group(1).rsplit("/", 1)[-1]
    assert leaf and "scratch" not in root.group(1)

    def mounts(config):
        return " ".join((config.get("terminal") or {}).get("docker_volumes") or [])

    # INVERTED on 2026-12-17, and the inversion is the whole point. The extract root existed
    # so mail and calendar extracts were readable by the local profiles and not by heavy. Those
    # profiles are gone and the orchestrator reads that data itself now, so it is the one that
    # produces extracts -- and it is the one that needs the root.
    assert f"/{leaf}:" in mounts(yaml.safe_load((ROOT / "profile" / "config.yaml").read_text()))
    # The profile that must still not reach it, for exactly the original reason: it is Claude.
    assert f"/{leaf}:" not in mounts(_profile_config("heavy"))


def test_the_journal_is_reachable_through_one_profile_and_no_shell():
    """"Only diurnus has access" is two claims, and the file one is the harder half.

    The tools are easy: `private/diurnus` is linked into one home, so nothing else can
    discover them. The bytes are not: every other profile mounts `/srv/data/projects`, and the
    journal lives inside it -- so without a mask it is one `cat` away from a session that has
    no diurnus tool at all, heavy (which is Claude, read-write) included. An empty read-only
    directory over the path is the enforcement; docker honours a mount over a subpath of
    another mount whatever the order.

    diurnus itself is the mirror image: it mounts no part of the projects tree, because its
    plugin runs host-side in the gateway. A mount there would be the one place the mask could
    not help.
    """
    # `?=` rather than `:=`, like PRIVATE_ROOT: these are overridable per host, so they are
    # read with their own pattern (`_make_var` only knows the `:=` list form).
    def _optional_var(name):
        match = re.search(rf"^{name}\s+\?=\s*(\S+)$", MAKEFILE, re.M)
        assert match, f"{name} is not set in the Makefile"
        return match.group(1).replace("$(PROJECTS)", "/srv/data/projects")

    journal = _optional_var("JOURNAL_ROOT")
    empty = _optional_var("EMPTY_ROOT")
    assert journal.endswith("diurnus-data") and empty.endswith("empty")

    def mounts(config):
        return [str(m) for m in (config.get("terminal") or {}).get("docker_volumes") or []]

    def targets(config):
        return [m.split(":")[1] for m in mounts(config) if m.count(":") >= 1]

    # Every profile that mounts the tree masks the journal out of it...
    for profile_id in ("heavy", "buddy", "claudius"):
        config = _profile_config(profile_id)
        if any(journal.startswith(t.rstrip("/") + "/") for t in targets(config)):
            assert journal in targets(config), f"{profile_id}: the journal is not masked"
    # ...including the orchestrator, which is the one somebody would reach for by hand.
    default = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    assert journal in targets(default), "the default profile does not mask the journal"
    # ...and that now includes the orchestrator, which carries the journal's TOOLS. The two
    # halves are one statement: the plugin runs host-side in the gateway and is the only way
    # in, so no container -- not even the one whose session may write -- sees the files.
    assert journal in targets(default), "the orchestrator does not mask the journal"


def test_the_journal_profile_reaches_git_through_the_gateways_agent_socket():
    """The pull needs a key, and a `--user` unit inherits no agent socket.

    This is the failure the deleted `buddy-diurnus.service` demonstrated for weeks: without
    `SSH_AUTH_SOCK` every `git pull` answered "Could not read from remote repository", the
    export fell back to the local checkout, and the only evidence was a line in a journal
    nobody reads. The unit that replaced it is the gateway, so the drop-in carries the same
    line -- and `make check` asserts the socket is actually there, because a path to an agent
    that never started reads exactly like a correct configuration.
    """
    assert "SSH_AUTH_SOCK=%t/gnupg/S.gpg-agent.ssh" in MAKEFILE, \
        "make enable-gateway does not give the gateway the ssh agent"
    # The cost, stated where the rule is: that socket is the operator's own key, so while it
    # is set the gateway can push anywhere that key reaches. Written down in known-limits.
    limits = (ROOT / "docs" / "state" / "known-limits.md").read_text()
    assert "SSH_AUTH_SOCK" in limits, "the key's reach is not recorded as a known limit"


def test_the_handling_rule_reaches_the_profile_that_reads_the_data():
    """`private-data` used to be hand-picked into three profiles that no longer exist.

    The profile that reads mail, the calendar and the journal is now the orchestrator, and it
    carries the WHOLE skills tree -- so the rule arrives by default and the hand-picking
    machinery went away with the profiles. What has to be true instead is that the skill still
    exists and that the system prompt points at it: a rule nobody is told to read is a rule
    nobody reads.
    """
    assert (ROOT / "skills" / "private-data" / "SKILL.md").is_file()
    soul = (ROOT / "profile" / "SOUL.md").read_text()
    assert "private-data" in soul, "the orchestrator is not told where the handling rule is"
    # And the one path that still leaves the machine is named there, because it is the only
    # one left: a card for heavy or claudius.
    assert "heavy" in soul or "claudius" in soul


def test_the_orchestrator_states_how_it_handles_the_operators_data():
    """SOUL.md, not `agent.coding_instructions`, and the distinction is load-bearing.

    Operator instructions are emitted by RuntimeMode.system_prompt_parts, which opens with
    `if not self.is_coding: return [], [], []` -- so under any non-coding posture they would
    silently not appear. SOUL.md is identity slot #1 and loads unconditionally.

    This rule used to be parametrised over three profiles that existed to read mail, the
    calendar and the journal. They are gone; the orchestrator reads that data itself, so it
    is the one that has to carry the rules -- including the one that changed with them: the
    content stays on this machine, and the only way out is a card for heavy or claudius.
    """
    soul = (ROOT / "profile" / "SOUL.md").read_text()
    assert "private-data" in soul, "the system prompt does not point at the handling rule"
    for tool in ("mail_search", "diurnus_note"):
        assert tool in soul, f"the system prompt does not mention {tool}"


def test_the_named_profiles_carry_their_purpose_where_it_is_always_read():
    """The negative half of the rule above: a profile must NOT rely on
    `agent.coding_instructions`, which is posture-gated and would vanish for a worker."""
    for profile_id in ("buddy", "claudius"):
        agent_cfg = _profile_config(profile_id).get("agent") or {}
        assert not agent_cfg.get("coding_instructions"), (
            f"{profile_id} puts standing rules in coding_instructions, which "
            "system_prompt_parts drops whenever the coding posture is inactive")


@pytest.mark.parametrize("profile_id", ["heavy", "buddy", "claudius"])
def test_a_named_profile_names_the_toolsets_its_session_gets(profile_id):
    """Learned from the mail profile coming up with no mail tools at all.

    `tui_gateway/agent_factory._load_enabled_toolsets` resolves in three steps: an explicit
    HERMES_TUI_TOOLSETS pin, else the coding posture, else "the configured CLI toolsets".
    Step two returns something only under `coding_context: focus` (`focus_toolsets` --
    "else None"), and these profiles are on `auto` so a dispatched worker keeps its kanban
    tools. So resolution falls through to step three, and step three with no
    `platform_toolsets` key is `_platform_default_toolset("cli")` = `hermes-cli`: a surface
    carrying `terminal` and `file` but neither `coding` nor any plugin tool.

    That is why this is not covered by the plugin checks. The plugin had loaded and
    registered both tools the whole time; they were simply not in the session.
    """
    config = _profile_config(profile_id)
    cli = ((config.get("platform_toolsets") or {}).get("cli")) or []
    assert "coding" in cli, (
        f"{profile_id}: platform_toolsets.cli does not name `coding`, so a session falls "
        "back to hermes-cli and the profile's own tools disappear")
    # A dispatched worker that cannot call kanban_comment/kanban_complete cannot report, and
    # the card hangs in progress until the heartbeat gives up on it. Only a card RECEIVER
    # needs it: buddy holds its capabilities and answers from them, so a `kanban` toolset
    # there is prefill for tools it cannot use -- which this rule demanded for exactly one day.
    if profile_id in ("heavy", "claudius"):
        assert "kanban" in cli, f"{profile_id}: no kanban toolset, so it cannot report"
    else:
        assert "kanban" not in cli, f"{profile_id}: carries kanban and receives no cards"
    # And the fallback must not be relied on through the posture instead: `auto` is chosen
    # deliberately, so the posture cannot be what supplies the toolset.
    assert (config.get("agent") or {}).get("coding_context") == "auto", (
        f"{profile_id}: coding_context changed; re-check whether platform_toolsets.cli is "
        "still the thing supplying the session's toolsets")


# Toolsets that can put data somewhere the operator did not choose. Named individually
# because `coding` is a COMPOSITE: platform_toolsets.cli names [coding, kanban] and that
# expands to fourteen toolsets, browser and web among them. `agent.disabled_toolsets`
# strips a name even out of a composite, which is the only lever that reaches inside.
EGRESS_TOOLSETS = ("browser", "web", "connections", "code_execution", "vision")


@pytest.mark.parametrize("profile_id", ["buddy", "claudius"])
def test_a_local_only_profile_has_no_way_to_carry_the_data_out_itself(profile_id):
    """Having no remote credential keeps a remote MODEL out; this keeps the AGENT from
    taking the data somewhere. They are different holes and the second one was real: the
    calendar profile went looking for Google Calendar through `manage_connections` and a
    browser instead of calling `calendar_agenda`, because it had both.

    `vision` and `code_execution` are on the list for a second reason -- both run on a
    remote provider, so they are the same leak as an auxiliary pin under another name.
    """
    disabled = _profile_config(profile_id)["agent"]["disabled_toolsets"] or []
    missing = [name for name in EGRESS_TOOLSETS if name not in disabled]
    assert missing == [], f"{profile_id}: {missing} not disabled, so the agent can reach out"


@pytest.mark.parametrize("profile_id", ["buddy", "claudius"])
def test_a_local_only_profile_runs_an_air_gapped_container(profile_id):
    """`curl` from terminal() is an egress path that no credential check and no disabled
    toolset would catch. It costs nothing to close: the plugins run HOST-side, so notmuch
    and gcalcli are unaffected, and the container exists here only to write an extract to a
    mounted path. Verified through Hermes' own backend: NO-DNS and EGRESS=000.
    """
    terminal = _profile_config(profile_id)["terminal"]
    assert terminal["docker_network"] is False, f"{profile_id}: the container has a network"
    # And host networking must never be reintroduced through the back door: docker_extra_args
    # is appended last and is NOT content-filtered by Hermes.
    assert "--network=host" not in " ".join(terminal.get("docker_extra_args") or [])


def test_the_claudius_worker_is_told_what_it_is_not():
    """The worker's SOUL has to rule out the two things a model in its position invents: doing
    the work itself, and starting a run whose approval it cannot find. Its toolsets make both
    impossible, and saying so is what stops a turn being spent discovering that."""
    soul = (ROOT / "profiles" / "claudius" / "SOUL.md").read_text()
    assert "You do not do the work" in soul
    assert "token" in soul, "nothing tells the worker that a card without one is unauthorised"


def test_buddy_talks_to_the_no_think_shim_and_carries_almost_no_tools():
    """Latency is this profile's whole specification, and the bigger lever is not thinking.

    buddy's own repo measured tool schemas at 10,918 of 14,882 prompt tokens -- 73% --
    with each toolset costing about a second of silence on a prompt-cache miss. So the
    toolset list is the first thing to keep short; `enable_thinking: false` is the second,
    worth 155 chars of reasoning and 52 completion tokens against 0 and 13.

    Measured end to end on this host with the same prompt: 6.01s through the Laya shim
    against 2.42s through this one.
    """
    config = _profile_config("buddy")
    none_port = re.search(r"^EFFORT_NONE_PORT \?= (\d+)$", MAKEFILE, re.M)
    assert none_port, "EFFORT_NONE_PORT is not set in the Makefile"
    assert config["model"]["base_url"] == f"http://127.0.0.1:{none_port.group(1)}/v1"
    # Not the Laya shim and not the `low` one: both would still think.
    assert str(effort_port()) not in config["model"]["base_url"]

    # Its real sessions arrive on its own platform; `cli` is a person testing it by hand.
    # Both are listed and both stay short -- a custom platform name is a first-class key
    # (tools/toolsets.py:977), and left unset it resolves to the synthetic `hermes-buddy`
    # composite, which for a plugin registering no tools is core tools and little else.
    toolsets = config["platform_toolsets"]
    assert set(toolsets) == {"cli", "local", "buddy"}
    for surface, names in toolsets.items():
        assert len(names) <= 3, f"buddy/{surface} grew to {names}; say what it bought in prefill"
        # No `kanban`, and this rule has now been written three ways in one day: forbidden
        # (the profile held its capabilities), required (they were taken away and it had to
        # ask by card), forbidden again (they came back read-only, so there is nothing left
        # to ask for). The last shape is the cheapest: a card fewer between a question and
        # its answer, and one toolset fewer of prefill on a profile whose budget is latency.
        assert "kanban" not in names, surface
        # `coding` IS required too, which this rule also used to forbid. It is the toolset
        # the stackchan body tools register into, so without it the profile has a robot and
        # no way to move it -- the exact failure the mail profile shipped with.
        assert "coding" in names, surface


@pytest.mark.parametrize("profile_id", ["heavy", "buddy", "claudius"])
def test_a_named_profile_cannot_be_detached_by_hermes_seeding_its_plugins(profile_id):
    """Hermes installs every catalog entry marked `default: true` into a fresh home and
    records the set in config.yaml -- and that write replaces a symlink into this repo with
    a regular copy, detaching the profile silently. Measured on `buddy`, which came up with
    hermes-mobile-app-connector, qqbot and weixin enabled and a 4191-byte file where a link
    had been.

    `fetch_policy()` is consulted before anything is fetched *or* recorded, so the one
    switch stops the rewrite as well as the install. The default profile has carried it
    since the same thing happened there; these four needed it too.
    """
    security = _profile_config(profile_id).get("security") or {}
    assert security.get("allow_lazy_installs") is False, (
        f"{profile_id}: Hermes may seed its plugin selection and detach config.yaml")


def test_buddy_holds_its_capabilities_and_cannot_write_with_them():
    """What the robot may touch, and the one thing it may not.

    It carries mail, the calendar and the journal itself -- no card, no dispatcher tick, no
    cold worker between a spoken question and its answer. Two of those three cannot write
    anything at all: the subcommand is a literal in each plugin and no path reaches
    `notmuch tag` or `gcalcli add`. The third can, so `make profiles` writes `read_only: true`
    into this profile's own diurnus.yaml and the plugin then registers its readers only.

    That switch is the whole safety argument for giving a no-think profile these tools, so it
    is asserted here (the Makefile writes it) and in `make check` (the session does not have
    the writer).
    """
    enabled = _profile_config("buddy")["plugins"]["enabled"]
    assert set(enabled) == set(_make_var("PROFILE_PLUGIN_buddy")), (
        "the profile's plugins.enabled and the Makefile's link list disagree")
    assert set(enabled) == {"private/agenda", "private/diurnus", "private/mail",
                            "private/stackchan"}
    # The switch, written where the links are made. Without it the robot gets diurnus_note.
    assert "read_only: true" in MAKEFILE and "diurnus.yaml" in MAKEFILE


def test_the_stackchan_plugin_is_a_platform_that_speaks_deterministically():
    """The override that makes voice work, pinned because its absence is SILENT.

    There is no adapter capability check anywhere in the auto-TTS gates: the base class
    synthesises the reply and then falls through to `_send_media_fallback_notice`, which posts
    TEXT. An adapter without `send_voice` pays for the synthesis and the robot stays quiet.
    """
    manifest = (ROOT / "plugins" / "private" / "stackchan" / "plugin.yaml").read_text()
    assert "kind: platform" in manifest
    source = (ROOT / "plugins" / "private" / "stackchan" / "adapter.py").read_text()
    assert "async def send_voice" in source, "no send_voice override: a silent robot"
    # And the text that reaches the speaker goes through the sanitiser, not raw.
    assert "def prepare_tts_text" in source
    assert "speech_text.for_speech" in source
    # The audio-cache helper is a MODULE function and the async variant belongs in a
    # coroutine; `self.cache_audio_from_bytes` raises AttributeError and drops every clip.
    assert "await cache_audio_from_bytes_async" in source
    # Comments stripped before the negative check: the file explains the wrong call by NAME,
    # and a raw substring search finds the warning and calls it the bug. The same trap caught
    # the plugin-tool rule earlier; prose is not code.
    code = "\n".join(line.split("#", 1)[0] for line in source.splitlines())
    assert "self.cache_audio_from_bytes" not in code


@pytest.mark.parametrize("profile_id", ["heavy", "buddy", "claudius"])
def test_a_named_profile_declares_the_desktop_surface_too(profile_id):
    """`local` is the desktop and the TUI, and it is NOT `cli`.

    A session opened in the app is `agent:<profile>:local:dm:...`. With no `local` key it
    resolves to the synthetic `hermes-local` composite, which for a profile whose plugins
    register into `coding` is ZERO tools -- measured on calendar: 28 on cli, 0 on local,
    which is why a desktop session went hunting for .ics files on disk. The default profile
    escapes it only because `coding_context: focus` answers before platform_toolsets is
    consulted, and these profiles are deliberately on `auto`.

    Both surfaces get the SAME list: a tool the profile needs from a keyboard is a tool it
    needs from the app, and two lists would drift.
    """
    toolsets = _profile_config(profile_id)["platform_toolsets"]
    assert "local" in toolsets, f"{profile_id}: a desktop session would get zero tools"
    assert toolsets["local"] == toolsets["cli"], f"{profile_id}: the two surfaces disagree"


@pytest.mark.parametrize("profile_id", ["heavy", "buddy", "claudius"])
def test_every_profile_listens_in_polish_on_the_same_model(profile_id):
    """Hermes' own default is `en`, and a profile with no `stt:` block of its own silently
    gets it. mail, calendar and heavy shipped that way: three of five profiles listening in
    English while the default profile and buddy listened in Polish, with nothing reporting it
    -- a Polish sentence transcribed as English comes back as plausible nonsense, not an error.

    The model name has to match across all of them too: the local whisper model is a
    process-global singleton keyed by NAME (transcriber.py:344) and one multiplexed gateway
    serves every profile, so two names evict and reload each other on every alternation.
    """
    default = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    stt = _profile_config(profile_id).get("stt") or {}
    assert stt.get("language") == "pl", f"{profile_id} listens in {stt.get('language')!r}"
    assert stt.get("provider") == "local"
    assert (stt.get("local") or {}).get("model") == default["stt"]["local"]["model"]


def test_buddy_hears_on_the_same_whisper_model_as_the_default_profile():
    """The local whisper model is a process-global singleton keyed by MODEL NAME
    (transcriber.py:344) and one multiplexed gateway serves every profile, so two profiles
    naming different models evict and reload each other on every alternation.

    `device` is deliberately NOT pinned: ctranslate2 in the environment that holds
    faster-whisper reports 0 CUDA devices, so `auto` already resolves to CPU int8. Pinning it
    would imply a GPU problem this host does not have.
    """
    default = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    buddy = _profile_config("buddy")
    assert buddy["stt"]["local"]["model"] == default["stt"]["local"]["model"]
    assert buddy["stt"]["provider"] == "local" and buddy["stt"]["language"] == "pl"
    # Auto-TTS must be on, and scoped: `all` would also speak replies to anything typed at
    # this profile from a keyboard, which nobody asked to hear.
    assert buddy["voice"]["auto_tts"] is True
    assert buddy["voice"]["auto_tts_mode"] == "voice_only"


def test_the_robot_platform_is_started_and_not_merely_registered():
    """Two different things, and the gap between them is silent.

    `plugins.enabled` loads the plugin and the plugin calls `register_platform`; the gateway
    then builds an adapter only for a platform whose config enables it --
    `connected = [p for p, c in self.platforms.items() if c.enabled and ...]`
    (gateway/config.py:782). Miss this and the plugin loads cleanly, every tool resolves, and
    no socket is ever opened for the device. Nothing in the logs says so.
    """
    platforms = ((_profile_config("buddy").get("gateway") or {}).get("platforms") or {})
    assert (platforms.get("buddy") or {}).get("enabled") is True, (
        "the buddy platform is registered but never started: no listener for the robot")


@pytest.mark.parametrize("profile_id", ["heavy", "buddy", "claudius"])
def test_every_profile_speaks_with_the_same_local_voice(profile_id):
    """Two defaults closed in one rule.

    Hermes' default TTS provider is `edge` -- Microsoft's CLOUD voice -- and a profile with
    no `tts:` block of its own silently gets it. For the local-only profiles that is the same
    class of hole as the egress toolsets: a default that sends audio off this machine,
    waiting for somebody to switch one thing on.

    And one voice, not five: piper keeps loaded voices in a process-wide LRU of three keyed
    by voice file (synthesis/local.py:27-50), and one multiplexed gateway serves every
    profile -- so a shared voice is one entry however many profiles speak. It also means a
    reply sounds the same whoever answered, which matters when the operator cannot see which
    profile is talking.
    """
    default = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    tts = _profile_config(profile_id).get("tts") or {}
    assert tts.get("provider") == "piper", (
        f"{profile_id}: tts.provider is {tts.get('provider')!r}; an absent block means `edge`, "
        "which is a cloud service")
    assert (tts.get("piper") or {}).get("voice") == default["tts"]["piper"]["voice"]
    # And ONE directory for the file itself. Without `voices_dir` the path is
    # <HERMES_HOME>/cache/piper-voices, which is PER PROFILE -- a named profile then starts
    # with an empty directory and tries to fetch 63 MB on its first spoken reply. That is
    # what the desktop's "Piper voice download failed for pl_PL-darkman-medium" was.
    assert (tts.get("piper") or {}).get("voices_dir") == \
        default["tts"]["piper"]["voices_dir"], f"{profile_id} would fetch its own copy"


def test_a_shipped_avatar_is_linked_rather_than_left_in_the_repo():
    """The desktop roster reads `<home>/assets/avatar.<png|jpg|webp>`
    (gateway/session_group_controls.py, _has_avatar). Shipping the file is only half of it:
    without the link step it sits in the repo and the roster keeps painting a generated blob.

    The DEFAULT profile's home is the home ROOT, not `profiles/default`, so its link is made
    by `profile-links` and not by the `profiles` target. Getting that wrong is silent.
    """
    shipped = [p for p in (ROOT / "profile").glob("avatar.*")]
    if not shipped:
        pytest.skip("no avatar shipped for the default profile")
    assert shipped[0].suffix.lstrip(".") in ("png", "jpg", "webp")
    assert "$(HERMES_HOME)/assets" in MAKEFILE, "nothing links the default profile's avatar"
    # And the named profiles get the same treatment from the `profiles` recipe.
    assert '"$$home/assets"' in MAKEFILE


def test_reloading_hermes_installs_every_profile():
    """`default-profile` links only the DEFAULT profile, whose home is the home ROOT.

    A reload that skipped the named ones would still carry content edits -- those arrive
    through symlinks that already exist -- but would miss any NEW file: an avatar, a
    SOUL.md, another plugin link. The gap is invisible, because nothing fails; the roster
    just keeps painting a generated blob and the profile keeps its old shape.

    And `profiles` has to tolerate a profile that does not exist, or a machine without the
    named ones could not reload at all.
    """
    assert re.search(r"^reload-hermes: .*\bprofiles\b", MAKEFILE, re.M), \
        "make reload-hermes does not install the named profiles"
    recipe = MAKEFILE[MAKEFILE.index("\nprofiles: "):]
    # Up to the next target, whatever it is: `profile-skills` used to follow `profiles` and
    # was deleted with the hand-picked skill sets, so the slice cannot be keyed to its name.
    recipe = recipe[:recipe.index("\n\n", recipe.index("\n\t"))]
    assert "continue;" in recipe and "exit 1" not in recipe.split("is not created yet")[0][-200:], \
        "a missing profile must be skipped, not fatal -- reset depends on this target"


def test_install_leaves_a_machine_that_runs():
    """`make install` has to be the whole first run, not the first third of it.

    It used to end with "next: make enable-model && make check" -- three more commands
    before anything worked, and no way to know that from the name. The rebuild that
    emptied this machine is what showed it: install finished, and the stack was still
    down with no voice file, no profiles and no gateway.
    """
    recipe = MAKEFILE[MAKEFILE.index("\ninstall:"):]
    recipe = recipe[:recipe.index("\n\n")]
    for needed in ("voices", "profiles", "enable-model", "enable-gateway"):
        assert needed in recipe, f"make install does not reach {needed}"


def test_every_public_target_says_whether_it_changes_anything():
    """A name is not enough: `make profiles` reads like it prints something and in fact
    rewrites five profiles and four wrappers. The help is grouped by EFFECT for that
    reason, and the groups have to stay non-empty or the grouping is decoration."""
    help_text = "\n".join(l for l in MAKEFILE.splitlines() if l.startswith("#|"))
    for heading in ("These CHANGE the machine", "These only LOOK, and change nothing"):
        assert heading in help_text, heading
    changes = help_text.split("These CHANGE the machine")[1].split("These only LOOK")[0]
    looks = help_text.split("These only LOOK")[1].split("These start something")[0]
    assert "make uninstall" in changes and "make profiles" in changes
    assert "make check" in looks and "make test" in looks
    # `doctor` is the one to reach for first, so it must be above both groups.
    assert help_text.index("make doctor") < help_text.index("These CHANGE the machine")


def test_status_and_logs_cover_everything_this_stack_runs():
    """Four units, three shims and the gateway — and the gateway is the one that gets
    left out, because this repo does not name its unit: Hermes writes it with a hash of
    HERMES_HOME in the name, so it has to be found by glob rather than listed.

    The shims matter for the same reason the profiles do: mail and calendar talk to the
    fixed-low one and buddy to the no-think one, so a dead 8091 leaves two profiles with
    no model while 8090 answers and `status` says everything is fine.
    """
    status = MAKEFILE[MAKEFILE.index("\nstatus:"):]
    status = status[:status.index("\n\n")]
    assert "hermes-gateway-*.service" in status, "status does not look at the gateway"
    assert "NRestarts" in status, (
        "status reads is-active only; a gateway in a restart loop reads `active` throughout")
    assert "$(FIXED_SHIMS)" in status, "status probes one shim and calls it the dial"

    logs = MAKEFILE[MAKEFILE.index("\nlogs:"):]
    logs = logs[:logs.index("\n\n")]
    assert "$(UNITS)" in logs and "hermes-gateway-*.service" in logs, (
        "logs misses a unit this stack runs")


def test_the_gateway_service_gets_the_wrappers_environment():
    """A service does not inherit a login shell, and this repo's wrapper IS the environment.

    `bin/trismegistos.in` puts graft on PATH and names defuddle. Moving the gateway to a
    systemd unit lost both, and the first symptom was Hermes refusing every terminal call
    with "Docker CLI not found" -- the unit's baked PATH is the generic FHS one, and docker
    is in /run/current-system/sw/bin here. The service was active, enabled and serving
    telegram throughout.

    A drop-in rather than `systemctl edit`, so it is written from this repo and survives
    `hermes gateway install` rewriting the unit underneath it.

    The wrapper also sources the profile's `.env`, and the drop-in deliberately does NOT:
    Hermes refuses to verify a unit whose `EnvironmentFiles` is non-empty, so that line made
    `hermes gateway ensure` stop the gateway and then refuse to start it
    (`service_identity_unverified`). `gateway/run.py` loads `$HERMES_HOME/.env` itself at
    import and again per turn, which is how telegram still connects without it.
    See docs/makefile-notes.md#gateway-env.
    """
    recipe = MAKEFILE[MAKEFILE.index("\ngateway-env:"):]
    recipe = recipe[:recipe.index("\n\n")]
    # `$$unit.d`, because the unit name already carries `.service`; a literal
    # ".service.d" never appears in the recipe even though the directory is exactly that.
    assert "$$unit.d" in recipe, "the environment is not written as a drop-in"
    assert "$(SYSTEM_BINS)" in recipe, "nothing puts docker's directory on the PATH"
    assert "$(GRAFT_DIR)" in recipe, "graft is missing from the service PATH"
    assert "EnvironmentFile" not in recipe, \
        "an EnvironmentFile= line makes `hermes gateway ensure` refuse the unit, which leaves " \
        "`make reload-hermes` with the gateway stopped and unstartable"
    # PATH is composed, not appended: systemd cannot append, so the baked value has to be
    # read back out of the unit and put behind ours.
    assert "Environment=PATH=" in recipe and "$$base" in recipe
    assert re.search(r"^SYSTEM_BINS\s+\?=.*command -v docker", MAKEFILE, re.M), \
        "SYSTEM_BINS should be discovered, not hardcoded to one distribution's layout"
