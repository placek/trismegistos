"""The settings that must agree between llama/presets.ini and profile/config.yaml.

None of these mismatches fails where it is made. Hermes rejects a model whose context it
believes too small; a delegate_task child queues for a slot that does not exist; a hand-set
layer count makes llama.cpp's --fit step aside, and the model no longer fits in VRAM; mixed
K/V cache types push flash attention onto the CPU. So they are checked before anything runs:
`make test` on the repo's own files (tests/test_stack.py), `make check` on the installed ones.

Plain Python on purpose: the tests import it without Hermes, check.py inside Hermes' venv.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

# hermes-agent's MINIMUM_CONTEXT_LENGTH: a smaller model context is refused.
HERMES_MIN_CONTEXT = 64000
# Any of these, in a preset or in [*], makes --fit step aside and use them as given. Every
# spelling the router accepts: long and short option names and their environment variables.
PLACEMENT = {
    "n-gpu-layers", "gpu-layers", "ngl", "LLAMA_ARG_N_GPU_LAYERS",
    "cpu-moe", "cmoe", "LLAMA_ARG_CPU_MOE",
    "n-cpu-moe", "ncmoe", "LLAMA_ARG_N_CPU_MOE",
    "override-tensor", "ot",
    "tensor-split", "ts", "LLAMA_ARG_TENSOR_SPLIT",
}
# agent/tool_executor.py's _DEFAULT_CONCURRENT_TOOL_TIMEOUT_S. A plugin tool cannot join
# the deadline-exempt frozenset, so anything it launches must die before this.
HERMES_TOOL_DEADLINE_S = 420
# Local plugins that must be enabled for the stack to work as documented.
REQUIRED_PLUGINS = ("trismegistos/graft", "trismegistos/escalate", "trismegistos/gate",
                    "trismegistos/announce")
# This repo's own plugin namespace. Nothing outside it ships under this name, so an
# enabled `trismegistos/*` that is not on disk here is always a mistake -- unlike `web/`,
# which this repo shares with the providers Hermes bundles.
OWN_NAMESPACE = "trismegistos"
# Preset-only keys: the router consumes them and does not echo them back as options.
PRESET_ONLY = {"load-on-startup"}
DEFAULTS_SECTION = "*"

Presets = Dict[str, Dict[str, str]]


def parse(ini: str) -> Presets:
    """Sections of a llama.cpp presets file, as the router reads it: `;` and `#` start comments."""
    out: Presets = {}
    current = DEFAULTS_SECTION
    for raw in ini.splitlines():
        line = raw.split(";", 1)[0].split("#", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            out.setdefault(current, {})
        elif "=" in line:
            key, value = (s.strip() for s in line.split("=", 1))
            out.setdefault(current, {})[key] = value
    return out


def models(presets: Presets) -> List[str]:
    return [name for name in presets if name != DEFAULTS_SECTION]


def effective(presets: Presets, name: str) -> Dict[str, str]:
    """A preset's options with [*] underneath, as the router applies them."""
    return {**presets.get(DEFAULTS_SECTION, {}), **presets.get(name, {})}


def local_plugins(plugins_dir) -> Dict[str, bool]:
    """Every plugin directory under *plugins_dir*, against whether it can load.

    Loadable means it has a plugin.yaml. Discovery is `iterdir()`
    (plugins/plugin_loader.py), so every directory here is offered to the loader whether
    or not anything is left inside it -- which is why the half-deleted plugin is worth a
    rule of its own rather than a glance at the config.

    Both layouts the stack has: this repo's plugins/ is strictly `<namespace>/<name>`,
    while $HERMES_HOME/plugins/ is mixed -- `hermes plugins install` writes a plugin
    straight into it (mnemosyne) beside the namespace links. A directory carrying its own
    plugin.yaml is therefore read as a plugin and not descended into.
    """
    root = Path(plugins_dir)
    out: Dict[str, bool] = {}
    if not root.is_dir():
        return out

    def dirs(parent):
        return sorted(p for p in parent.iterdir() if p.is_dir() and p.name != "__pycache__")

    for entry in dirs(root):
        if (entry / "plugin.yaml").is_file():
            out[entry.name] = True
            continue
        children = dirs(entry)
        if not children:
            # Neither a plugin nor a namespace holding one: the same leftover directory,
            # at the level a catalog install writes to.
            out[entry.name] = False
            continue
        for plugin in children:
            out[f"{entry.name}/{plugin.name}"] = (plugin / "plugin.yaml").is_file()
    return out


def _int(value) -> Optional[int]:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _off(value: Optional[str]) -> bool:
    return str(value).strip().lower() in ("off", "false", "0", "no", "disabled")


def problems(presets: Presets, config: dict, effort_port: Optional[int] = None,
             escalate: Optional[dict] = None,
             local: Optional[Dict[str, bool]] = None) -> List[str]:
    """Every disagreement found, as sentences that say what to change. Empty when consistent.

    *escalate* is the escalation plugin's merged settings, when the caller has them. It
    lives in its own file ($HERMES_HOME/escalate.yaml), so the rules that involve it are
    cross-file ones: a port that has drifted from the shim Hermes actually talks to, or a
    blast radius that has been emptied.

    *local* is `local_plugins()` over the plugins tree the caller can see, when it can see
    one. The rules that need it compare the config against what is actually on disk; given
    None they are skipped rather than guessed at.
    """
    found: List[str] = []
    names = set(models(presets))
    model = config.get("model") or {}
    delegation = config.get("delegation") or {}

    orchestrator = model.get("default")
    if orchestrator not in names:
        found.append(f"model.default is {orchestrator!r}, which is not a preset in llama/presets.ini")
    else:
        want = _int(effective(presets, orchestrator).get("ctx-size"))
        have = _int(model.get("context_length"))
        if want is None:
            found.append(f"the {orchestrator} preset sets no ctx-size; model.context_length has nothing to match")
        elif have != want:
            found.append(f"model.context_length is {model.get('context_length')} but the {orchestrator} "
                         f"preset's ctx-size is {want}: they must match")
        if have is not None and have < HERMES_MIN_CONTEXT:
            found.append(f"model.context_length {have} is below Hermes' minimum of {HERMES_MIN_CONTEXT}")

    # Delegation has two shapes, and the rules differ because the constraints do. Local:
    # children share the router's slots, so the model must be a preset and the child count
    # must equal that preset's `parallel`. Remote: a child is an API call, so slots stop
    # binding -- and a limit becomes the failure that has to land somewhere.
    child = delegation.get("model")
    local_providers = {model.get("provider")} | {
        p.get("name") for p in (config.get("custom_providers") or [])}
    local_providers.discard(None)
    if (delegation.get("provider") or model.get("provider")) in local_providers:
        if child not in names:
            found.append(f"delegation.model is {child!r}, which is not a preset in llama/presets.ini")
        else:
            slots = _int(effective(presets, child).get("parallel"))
            wanted = _int(delegation.get("max_concurrent_children"))
            if slots is None:
                found.append(f"the {child} preset sets no parallel; llama.cpp's automatic slot count would "
                             "split its context")
            elif wanted != slots:
                found.append(f"delegation.max_concurrent_children is "
                             f"{delegation.get('max_concurrent_children')} but the {child} preset has "
                             f"parallel = {slots}: they must match")
    else:
        if not child:
            found.append("delegation names a remote provider but no delegation.model, so a child has "
                         "nothing to run on")
        elif child in names:
            found.append(f"delegation.model is {child!r}, a llama preset, while delegation.provider is "
                         f"{delegation.get('provider')!r}: a preset name means nothing to a remote provider")
        if not (config.get("fallback_providers") or []):
            found.append("delegation runs on a remote provider with fallback_providers empty: a usage "
                         "limit would kill the child with nowhere to resolve to")

    for provider in config.get("custom_providers") or []:
        if provider.get("name") != model.get("provider"):
            continue
        listed = set((provider.get("models") or {}).keys()) | {provider.get("model")}
        for name in sorted(n for n in listed if n and n not in names):
            found.append(f"the {provider['name']} provider lists model {name!r}, which is not a preset")

    # Hermes must talk to the effort shim, not to llama.cpp. Pointed straight at the
    # router everything still works -- and the reasoning effort silently becomes whatever
    # the preset's server-wide default is, with Laya never asked. Nothing else notices.
    urls = {"model.base_url": model.get("base_url")}
    if (delegation.get("provider") or model.get("provider")) in local_providers:
        urls["delegation.base_url"] = delegation.get("base_url")
    elif delegation.get("base_url"):
        found.append(f"delegation.provider is {delegation.get('provider')!r} but delegation.base_url is "
                     f"{delegation.get('base_url')!r}: a remote worker's requests would go to the local "
                     "shim instead")
    for provider in config.get("custom_providers") or []:
        if provider.get("name") == model.get("provider"):
            urls[f"the {provider['name']} provider's base_url"] = provider.get("base_url")
    distinct = {u for u in urls.values() if u}
    if len(distinct) > 1:
        found.append("these must be the same URL, or some turns bypass the effort shim: "
                     + ", ".join(f"{k} = {v}" for k, v in sorted(urls.items())))
    elif effort_port is not None and distinct:
        url = distinct.pop()
        if f":{effort_port}" not in url:
            found.append(f"{url} does not point at the effort shim on port {effort_port}: the reasoning "
                         "effort would be the preset's server-wide default and Laya would never be asked")

    # The escalation gate rests on approvals being on. approvals.mode: off makes
    # request_tool_approval auto-approve every run (tools/approval.py), so Claude Code
    # would spend quota with nobody asked -- which is the whole point of the tool. An
    # absent block is fine: Hermes defaults to manual.
    approvals = config.get("approvals") or {}
    if str(approvals.get("mode") or "").strip().lower() == "off":
        found.append("approvals.mode is off, so the escalation gate auto-approves every Claude Code "
                     "run without asking: escalate exists to put that decision to a human")

    # A plugin on disk but absent from plugins.enabled loads nothing and says nothing.
    enabled = set((config.get("plugins") or {}).get("enabled") or [])
    for plugin in REQUIRED_PLUGINS:
        if plugin not in enabled:
            found.append(f"{plugin} is not in plugins.enabled, so none of its tools are registered")

    # ...and the mirror of it, which the rule above never checked. Deleting a plugin's
    # modules leaves two separate traces: a directory the loader is still offered, and a
    # name in plugins.enabled that now resolves to nothing. Neither fails loudly.
    if local is not None:
        for plugin in sorted(name for name, loadable in local.items() if not loadable):
            found.append(f"plugins/{plugin}/ has no plugin.yaml, so it is not a plugin and cannot "
                         "load; discovery still offers the directory to the loader. Delete it, or "
                         "finish it")
        for plugin in sorted(p for p in enabled
                             if p.split("/")[0] == OWN_NAMESPACE and p not in local):
            found.append(f"plugins.enabled names {plugin}, which this repo does not ship: nothing "
                         f"under plugins/{OWN_NAMESPACE}/ provides it, so the entry registers no "
                         "tools. Remove the line, or restore the plugin")

    # Memory. `memory.provider` is `kind: exclusive`: it REPLACES the built-in store
    # rather than adding to it, so a provider that does not load leaves the agent with no
    # memory at all -- and Hermes starts fine either way, recalling nothing. The tree
    # lives in the Hermes home, not in this repo, so `uninstall PURGE=1` deletes it and
    # only `make install`'s `memory` step puts it back. Whether that tree is actually
    # there is check.py's to answer: *local* is the repo's plugins/ for one caller and the
    # home's for the other, and a provider installed into the home is absent from the
    # first by design.
    provider = str((config.get("memory") or {}).get("provider") or "").strip()
    if provider and provider not in enabled:
        found.append(f"memory.provider is {provider!r} but plugins.enabled does not name it, so the "
                     "provider it selects never loads and the agent runs with no memory at all")

    # Hermes installs every catalog entry marked `default: true` into a fresh home, enables
    # it, and records the set by writing `_default_plugins_installed` into config.yaml
    # (hermes_cli/default_plugins.py). Here config.yaml is a symlink into this repo, so
    # that write replaces the link with a copy and the profile detaches. On the first boot
    # after a purge it enabled google, hermes-mobile-app-connector, qqbot and weixin from
    # the network before anyone looked. `fetch_policy()` is read before anything is
    # fetched or recorded, so off stops both.
    security = config.get("security") or {}
    if security.get("allow_lazy_installs") is not False:
        found.append("security.allow_lazy_installs is not off, so Hermes may install catalog "
                     "default plugins into the home and rewrite config.yaml to record them, "
                     "which detaches the profile from this repo")

    # config.yaml's own comment calls this load-bearing: a recall miss on `delegate` means
    # big work done inline, and it is now also the only description of how to reach
    # Claude Code. Nothing else enforces it.
    if "delegate" not in set((config.get("skills") or {}).get("auto_load") or []):
        found.append("skills.auto_load does not contain `delegate`: it is the only account of how "
                     "work is handed to a child or escalated, and a recall miss means neither happens")

    # Both plugins register into the `coding` toolset specifically because focus collapses
    # the tool list to it. On any other value that reasoning is wrong and the comments lie.
    context = str(((config.get("agent") or {}).get("coding_context")) or "")
    if context != "focus":
        found.append(f"agent.coding_context is {context!r}, not 'focus': the plugins register into "
                     "the `coding` toolset on the assumption that focus collapses the list to it")

    if escalate is not None:
        # An empty roots list makes check_dir refuse every workdir, so escalation simply
        # never works -- and the failure surfaces as a confusing refusal rather than a
        # misconfiguration.
        if not (escalate.get("workdir_roots") or []):
            found.append("escalate.workdir_roots is empty, so every workdir is refused and "
                         "escalation can never run")
        turns, ceiling = _int(escalate.get("max_turns")), _int(escalate.get("max_turns_ceiling"))
        if turns is not None and ceiling is not None and turns > ceiling:
            found.append(f"escalate.max_turns is {turns} but max_turns_ceiling is {ceiling}: the "
                         "default would be clamped below itself on every run")
        # The plugin must ask the same shim Hermes talks to. Drifted, it would be judging
        # with one Laya while the effort dial uses another -- or asking a dead port.
        judge_url = str(escalate.get("judge_url") or "")
        if effort_port is not None and judge_url and f":{effort_port}" not in judge_url:
            found.append(f"escalate.judge_url is {judge_url}, which is not the effort shim on port "
                         f"{effort_port}: the escalation judge must be the Laya the shim has loaded")
        # A run that outlives Hermes' tool deadline is abandoned, not killed: it keeps
        # editing the checkout while the model is told it timed out and told to retry.
        timeout = _int(escalate.get("timeout_s"))
        if timeout is not None and timeout >= HERMES_TOOL_DEADLINE_S:
            found.append(f"escalate.timeout_s is {timeout}, at or past Hermes' {HERMES_TOOL_DEADLINE_S}s "
                         "tool deadline: past it the claude subprocess is abandoned rather than "
                         "killed, so it keeps editing the checkout as an orphan")
        # The backgrounded door is not under that deadline -- nothing waits on it -- so the
        # rule here is the opposite one: it must be longer than the blocking door, or
        # `claude_task` buys nothing over `escalate` and the hand-off is capped at six
        # minutes by a setting nobody would think to look at.
        background = _int(escalate.get("background_timeout_s"))
        if background is not None and timeout is not None and background <= timeout:
            found.append(f"escalate.background_timeout_s is {background}, not longer than "
                         f"timeout_s ({timeout}): a backgrounded hand-off exists to outlive the "
                         "blocking call's ceiling, so this makes claude_task pointless")
        bg_turns = _int(escalate.get("background_max_turns"))
        bg_ceiling = _int(escalate.get("background_max_turns_ceiling"))
        if bg_turns is not None and bg_ceiling is not None and bg_turns > bg_ceiling:
            found.append(f"escalate.background_max_turns is {bg_turns} but "
                         f"background_max_turns_ceiling is {bg_ceiling}: the default would be "
                         "clamped below itself on every hand-off")

    for name in sorted(names):
        opts = effective(presets, name)
        if not _off(opts.get("flash-attn", "on")):
            k, v = opts.get("cache-type-k", "f16"), opts.get("cache-type-v", "f16")
            if k != v:
                found.append(f"the {name} preset mixes cache-type-k = {k} with cache-type-v = {v}: the official "
                             "CUDA image has flash-attention kernels only for matching types")

    for name in sorted({orchestrator, child} & names):
        opts = effective(presets, name)
        if _off(opts.get("fit", "on")):
            continue
        for section in (DEFAULTS_SECTION, name):
            hand_set = sorted(PLACEMENT & presets.get(section, {}).keys())
            if hand_set:
                found.append(f"{', '.join(hand_set)} in [{section}] makes --fit step aside for {name}: drop it, "
                             "or set fit = off and place the layers by hand")

    return found


def ignored_keys(file_keys: Dict[str, str], echoed_ini: str) -> List[str]:
    """Keys the file sets that the router's echo of the preset lacks: it ignored them (a typo, an
    option this llama.cpp build does not have), or they were written under an alias."""
    echoed = set()
    for section in parse(echoed_ini).values():
        echoed |= section.keys()
    return sorted(k for k in file_keys if k not in echoed and k not in PRESET_ONLY)
