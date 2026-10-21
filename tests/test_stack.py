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
    "plugins": {"enabled": ["trismegistos/graft", "trismegistos/escalate"]},
    "skills": {"auto_load": ["verify", "delegate"]},
    "agent": {"coding_context": "focus"},
}


ESCALATE = {"workdir_roots": ["/srv/data/projects"], "max_turns": 15, "max_turns_ceiling": 40,
            "judge_url": "http://127.0.0.1:8090/judge", "timeout_s": 380}


def check(presets=PRESETS, config=CONFIG, port=8090, escalate=None):
    return stack.problems(stack.parse(presets), config, port,
                          ESCALATE if escalate is None else escalate)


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
    assert stack.problems(presets, config, effort_port()) == []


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


def test_a_required_plugin_missing_from_enabled_is_reported():
    msgs = check(config=edited(**{"plugins": {"enabled": []}}))
    # One sentence per plugin, so the fix is unambiguous when several are missing.
    assert len(msgs) == len(stack.REQUIRED_PLUGINS)
    assert any("trismegistos/graft is not in plugins.enabled" in m for m in msgs)
    assert any("trismegistos/escalate is not in plugins.enabled" in m for m in msgs)
    # Dropping just one is still caught.
    [one] = check(config=edited(**{"plugins": {"enabled": ["trismegistos/graft"]}}))
    assert "trismegistos/escalate" in one


def test_delegate_must_stay_auto_loaded():
    [msg] = check(config=edited(**{"skills": {"auto_load": ["verify"]}}))
    # It is the only account of how work is handed to a child or escalated.
    assert "auto_load does not contain `delegate`" in msg


def test_coding_context_must_be_focus():
    [msg] = check(config=edited(**{"agent": {"coding_context": "full"}}))
    # Both plugins register into `coding` because focus collapses the list to it.
    assert "not 'focus'" in msg


def test_the_escalation_settings_must_agree_with_the_shim():
    # Absent settings are not an error: the caller may not have them.
    assert stack.problems(stack.parse(PRESETS), CONFIG, 8090, None) == []

    [msg] = check(escalate={**ESCALATE, "workdir_roots": []})
    assert "every workdir is refused" in msg

    [msg] = check(escalate={**ESCALATE, "max_turns": 99})
    assert "clamped below itself" in msg

    # Drifted off the shim's port: it would judge with a different Laya, or a dead port.
    [msg] = check(escalate={**ESCALATE, "judge_url": "http://127.0.0.1:8088/judge"})
    assert "not the effort shim on port 8090" in msg

    # Past Hermes' deadline the subprocess is abandoned, not killed.
    [msg] = check(escalate={**ESCALATE, "timeout_s": 1800})
    assert "abandoned rather than" in msg and "420" in msg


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
    """One tree, four files, and three of them cannot read the Makefile.

    The wrapper hands this path to the container as TERMINAL_CWD, config.yaml is what
    actually bind-mounts it, and the two plugins refuse any workdir outside it. A
    disagreement means the agent starts in a directory the container cannot see, or a
    plugin refuses the very tree the sandbox mounts.
    """
    root = projects_root()
    config = yaml.safe_load((ROOT / "profile" / "config.yaml").read_text())
    mounts = config["terminal"]["docker_volumes"]
    assert f"{root}:{root}" in mounts, f"{root} is not bind-mounted at the same path: {mounts}"
    for plugin in ("graft", "escalate"):
        settings = (ROOT / "plugins" / "trismegistos" / plugin / "settings.py").read_text()
        assert f'"workdir_roots": ["{root}"]' in settings, f"{plugin} workdir_roots != {root}"


def test_the_wrapper_falls_back_to_the_projects_root():
    """A launch outside the tree must not hand the container a path it cannot see.

    $PWD keeps the spelling you typed, so ~/Projects/foo would reach the container as
    a path that is not mounted and it would start in /root. The template resolves the
    physical path and clamps anything outside the tree to the root itself.
    """
    template = (ROOT / "bin" / "trismegistos.in").read_text()
    assert "pwd -P" in template, "the wrapper must resolve $PWD before testing it"
    assert "@PROJECTS@" in template, "the wrapper needs the projects root substituted in"
    assert 'export TERMINAL_CWD="$workdir"' in template
    makefile = (ROOT / "Makefile").read_text()
    assert "s|@PROJECTS@|$(PROJECTS)|g" in makefile, "the wrapper rule must substitute @PROJECTS@"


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
