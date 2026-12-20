---
title: A profile per role, and two boards
type: decision
status: accepted
updated: 2026-12-17
tags: [profiles, kanban, delegation, privacy, mail, calendar]
---

# 0006 A profile per role, and two boards

Four Hermes profiles, one per role: `default` is the local orchestrator, `heavy` is Claude,
`mail` reads the notmuch store and `calendar` reads the agenda. They coordinate through the
kanban, on **two** boards: `default` carries code work, `personal` carries mail and
calendar. `delegate_task` is off in the orchestrator; a card is the handoff now.

## Context

Two requirements arrived together and turned out to have one answer.

**The restriction.** Mail and the calendar must be read and analysed only by the local
orchestrator, never by a model behind the Claude API or OpenRouter. Nothing at runtime can
enforce that: a tool handler cannot see which model is about to receive its output, and
Hermes has no per-provider restriction for a tool. Four leak paths were enumerated before
any code was written:

- **A. A child calls the tool.** Children inherit the parent's toolsets, and
  `DELEGATE_BLOCKED_TOOLS` (`agent/subagents/toolsets.py`) is a hardcoded `frozenset`, not
  a config key. Registering the tools into a separate toolset does not help either: under
  `agent.coding_context: focus` the toolset collapses to `coding`, so a tool outside it
  disappears for the orchestrator too.
- **B. The orchestrator pastes a mail into a ticket and a child reads the ticket.** Not
  closable in code. Nothing can tell a summary of a mail from a mail.
- **C. Compaction ships the whole conversation** to whatever `auxiliary.compression` names.
- **D. `title_generation`** sends a few hundred tokens of it, unprompted, to the same.

**The topology.** Separately, the roles wanted splitting: the local 27B should triage and
verify, Claude should do the expensive work, and mail and calendar extraction are different
jobs again. The question was how they talk to each other.

The second question answered the first. Hermes' kanban is described in its own source as
"the cross-profile coordination primitive" and is shared across profiles *by design* —
`kanban_home()` resolves from the shared root, not the active profile, because "resolving
through the active profile's HERMES_HOME would fork the board per profile and break the
dispatcher/worker handoff". A card's assignee **is** a profile name, and the dispatcher
inside the gateway spawns the worker with that profile's `HERMES_HOME`. So a profile is
already a unit of both identity and isolation, which is what the restriction needed.

## Decision

| Profile | Model | Board | Plugins | Delegation |
|---|---|---|---|---|
| `default` | local orchestrator (llama.cpp + shim) | `default` | escalate, gate, graft, web, mnemosyne | **off** |
| `heavy` | `claude-sonnet-5` (Anthropic) | `default` | none | on |
| `mail` | local orchestrator | `personal` | `private/mail` | **off** |
| `calendar` | local orchestrator | `personal` | `private/agenda` | **off** |
| `buddy` | local orchestrator, **no-think** | none (see the sixth amendment) | stackchan + the three, read-only | **off** |
| `claude` | local orchestrator (a leash on `claude -p`) | `default` | `trismegistos/escalate` | **off** |

> **`mail`, `calendar` and `diurnus` are gone** as profiles, and the restriction this table
> was built to enforce is withdrawn: see the sixth amendment. Their plugins are carried by the
> two entrypoints directly.


**The restriction is enforced by four facts about the install**, in descending order of how
hard they are to undo:

1. **The plugin namespace `private` is linked into one named profile each and into no
   other.** Plugin discovery scans `<home>/plugins`, and each profile *is* a `HERMES_HOME`
   with its own `plugins/`. Measured: `default` and `heavy` list `mnemosyne trismegistos/*
   web/*`; `mail` lists `private/{mail}`; `calendar` lists `private/{agenda}`. This is
   stronger than `plugins.enabled`, which only disables a manifest that is there. It closes
   **A** for every profile that has credentials.
2. **No remote credential in the local-only profiles.** This needed fixing rather than
   assuming: `hermes profile create mail --no-skills` **copied** `OPENROUTER_API_KEY` and
   `ANTHROPIC_API_KEY` out of the parent home — 73 and 106 bytes, measured — so the profile
   was born with exactly what it must not have. `--no-credentials` does prevent it, but only
   for a profile created after somebody remembered the flag, so `make profiles` empties the
   keys and `make check` fails if they return. They are emptied and not deleted on purpose:
   an *absent* key falls back to the process environment.
3. **`agent.disabled_toolsets: [delegation]`** in all three local profiles. This is the
   setting that actually removes `delegate_task`, and it is worth naming because the
   obvious-looking key does something else: `delegation.orchestrator_enabled: false` means
   "every child is a leaf, whatever `max_spawn_depth` says". Measured through Hermes' own
   selector: 23 tools → 22, and `delegate_task` is the one that leaves.
4. **Every `auxiliary` task on the main model** (`provider: auto`, no `model`), which in
   those profiles is local. This closes **C** and **D**, and it is the one the default
   profile gets wrong for a good reason: there, `title_generation` and `compression` are
   pinned to OpenRouter to keep side jobs off the GPU's single slot.

**The boards are separate SQLite files**, not merely separate queues: `default` at
`<root>/kanban.db`, `personal` at `<root>/kanban/boards/personal/kanban.db`. A dispatched
worker resolves its board through the pin the dispatcher injects and "physically cannot see
other boards".

**`delegate_task` is off in the orchestrator and cards replace it.** With the toolset gone
the orchestrator would have had no handoff at all, because `focus` collapses the toolset to
`coding` plus MCP servers and the kanban tools are in neither — so the wrapper pins
`HERMES_TUI_TOOLSETS=coding,kanban`. An explicit pin is also what *stops* the collapse,
which is why `coding` has to be named again rather than added to.

## What this does not close

**Leak path B, and it is the one left.** A human — or the orchestrator — can copy an
extracted summary onto the `default` board, where the heavy worker reads it. The board split
stops ambient reading; it cannot stop deliberate copying, because no code can distinguish a
summary of a mail from a mail.

Related and narrower: **nothing prevents a card on `personal` being assigned to `heavy`.**
The dispatcher claims by assignee and there is no per-board assignee restriction;
`kanban.dispatch_profiles` is a per-home claim allowlist and is not board-aware. If that ever
stops being a theoretical worry, the escalation is `HERMES_KANBAN_HOME`: pointing the local
profiles at a different kanban root puts their board in a tree the work dispatcher never
enumerates. The cost is a second dispatcher, which is why it is not the starting position.

## Alternatives considered

- **One profile for mail and calendar together.** Fewer moving parts, and it was the plan
  until the roles were split. Rejected because the two plugins then live in one profile and
  a calendar question loads the mail tools; one plugin per profile is the narrower default.
- **A `pre_tool_call` hook that blocks the tools for remote models.** The hook contract
  supports blocking, but the hook cannot see which model is about to receive the result —
  it fires on the call, not on the completion. It would have been a guarantee in name.
- **Keeping `delegate_task` beside the cards** (the recommendation at the time). It keeps the
  escalation ledger's `turn_key` join working and makes the handoff synchronous. The
  operator chose cards-only; the ledger cost is recorded below and ticketed.
- **A date/time MCP server**, asked for alongside these plugins. Dropped as redundant:
  Hermes' own system prompt already tells the agent to answer "what time is it?" by running
  `date`. The real fault was that the container ran UTC while the host ran CET, fixed with
  `TZ: Europe/Warsaw` and verified against the host clock.

## Consequences

- **The escalation ledger measures a path no longer taken.** Tickets 01–03 built an
  instrument that joins an outcome row to a turn through `turn_key`; a card has no turn.
  Nothing breaks and nothing new accumulates. `docs/issues/kanban/01` is the rewire, and
  until it lands the ledger is instrumentation for history.
- **Four profiles mean four sessions.** The handoff is asynchronous by construction: write
  a card, a worker runs on the dispatcher's tick (60s default), the answer arrives as a
  comment. That is the cost the operator accepted in exchange for the roles being separate.
- **The gateway is now load-bearing for work, not just for Telegram.** The dispatcher runs
  inside it (`kanban.dispatch_in_gateway`, default true). With no gateway, cards sit in
  `ready` forever — and the orchestrator has no `delegate_task` to fall back on.
- **`hermes profile create` is not a safe way to add a profile here.** It copies credentials
  and writes a wrapper pointing at a *second* Hermes install (`.hermes/bin/hermes`, beside
  the pinned venv). `make profiles` overwrites both; recreating a profile without re-running
  it silently restores both faults.
- **`plugins/private` must stay out of `PLUGIN_NS`.** It is a wildcard over `plugins/*/`, so
  a new namespace is linked into the default profile automatically. That default is right
  for every namespace except this one, and the exclusion is the restriction.
- **The mail and calendar plugins are read-only by construction, not by checking.** The
  subcommand is a literal in the source; no code path reaches `notmuch tag`, `notmuch new`,
  or `gcalcli add`. Managing the calendar — which the operator asked about — would be a
  write tool behind the human gate, with its own decision record.

## Amendment, same day: the dial, the extract root, and what a local profile is told

Three gaps the operator named after the topology landed. All three are refinements of the
decision above rather than a new one, and each needed a premise checked before building.

**A second shim, not a rule inside the one shim.** The local profiles run at a fixed `low`:
reading an agenda is not a reasoning problem, and asking Laya per turn spends a
421M-parameter classifier call on a question whose answer never changes. The obvious
implementation — point them at llama.cpp and skip the shim — is the dangerous one: with no
`reasoning_effort` at all the chat template defaults to **xhigh**, which its own error
message states ("Supported types are xhigh (default), medium, and low"). And the dial can
only live in a shim, because Hermes has no main-model request override to put the field
there (only `delegation.request_overrides`).

One shim *could* distinguish, by the model name — `custom_providers` is per-profile config
and the name is in every request body. It was rejected on failure mode, not on effort: it
needs a rename step (llama.cpp answers `model 'orchestrator-low' not found`, measured) and
a relaxation of `scripts/stack.py`'s rule that every model a local provider lists is a real
preset, and a wrong mapping would route the operator's mail to the default policy
**silently**. Two units fail loudly instead, and cost nothing: a fixed-effort shim builds
no judge, so it runs on the system python with no torch venv — verified, `effort=low
turn=... (fixed) greedy=low explored=false` on bare `python3`.

**A private extract root, mounted into the local profiles only.** The reference mechanism
needs somewhere an extract can live that heavy cannot read, and this is enforced rather
than promised: Hermes' file tools follow the terminal backend (`_get_file_ops(task_id)`,
and `env_uses_host_filesystem` is strict `is True`), so `read_file` resolves inside the
container exactly as `terminal()` does. A profile without the mount cannot read the path
even knowing it exactly.

It is deliberately **not** decision 0002's scratch root. That one lives at
`/srv/data/projects/.scratch/<session>/`, inside the tree heavy mounts read-write — a temp
file there would read as a precaution and be plain text to Claude. That trap is the reason
this is written down.

**A stated purpose, in SOUL.md rather than `coding_instructions`.** The local profiles now
carry a system prompt saying what they are for, that they cannot write, how to query, and
where the handling rule lives. The file choice is load-bearing:
`RuntimeMode.system_prompt_parts` opens with `if not self.is_coding: return [], [], []`, so
`agent.coding_instructions` is emitted **only** while the coding posture is active — and a
dispatched worker is not an interactive coding session, so standing rules put there would
silently not appear. SOUL.md is identity slot #1 and loads unconditionally from the
profile's own home (`safe_worker_enabled()` would suppress it, but that binds only in
`agent/managed_worker.py`, which is the Managed Agents path, not the dispatcher).

Alongside it, a hand-picked skill set — `private-data`, `scratch`, `verify` — replacing the
`autonomous-ai-agents` that `hermes profile create` seeds even under `--no-skills`. This
needed a stale comment corrected: the Makefile said skill discovery "will not descend into a
symlink INSIDE a skills root", which was true of an older rglob implementation.
`agent/skill_utils.iter_skill_index_files` walks with `os.walk(followlinks=True)` and prunes
link loops explicitly; measured, a root of symlinks plus one real directory discovered all
three. That is what makes a subset possible without duplicating the skills.

**`private-data` cites `security` rather than restating it**, because `skills/README.md`'s
own rule is that a rule skill is the single home of one concern. The classes and the
redaction rule stay in `security`; `private-data` adds only what that table does not spell
out — the correspondence graph, whereabouts in real time, and that a credential found in a
mail is reported as present and never as a value, not even truncated.

### What the amendment does not change

Leak path B is still open and `default` is still not a safe place to put a body. Its
`title_generation` and `compression` are pinned to OpenRouter so side jobs stay off
llama.cpp's single slot, which means mail content reaching a `default` session leaves the
machine the first time that conversation compacts, with nothing in the transcript to show
it. Those pins have a real reason and are not being removed. The answer is that content
does not go there — which is why the reference mechanism is a mechanism and the rest is a
skill both profiles are now required to read.

## Second amendment: the agent could carry the data out itself

The first amendment closed the paths a remote MODEL could take. It left the paths the
AGENT could take, and that is a different hole: the calendar profile went looking for
Google Calendar through `manage_connections` and a browser instead of calling
`calendar_agenda`, because it had both.

The cause is that **`coding` is a composite**. `platform_toolsets.cli: [coding, kanban]`
expands to fourteen toolsets — `browser`, `web`, `connections`, `code_execution` and
`vision` among them — so a profile whose entire purpose is that data stays on the machine
was handed a browser, web search, and an OAuth connector. No credential check catches this,
because none of it needs a model provider.

Two closures, both measured:

- **`agent.disabled_toolsets` names each egress toolset.** A name there is stripped "even
  out of composite", which is the only lever that reaches inside the expansion. 37 tools →
  28: `browser_cdp`, `browser_exec`, `browser_vault`, `manage_connections`, `web_search`,
  `web_extract` and `vision_analyze` gone; `calendar_agenda`, `terminal`, `read_file` and
  the kanban tools kept. `vision` and `code_execution` are on the list twice over — both run
  on a remote provider, so they are an auxiliary pin wearing a different name.
- **`terminal.docker_network: false`.** `curl` from `terminal()` is an egress path that
  neither of the above would catch. It costs nothing, because the plugins run host-side:
  notmuch and gcalcli are unaffected, and the container exists here only to write an
  extract to a mounted path. Verified through Hermes' own backend, not a hand-rolled
  `docker run`: writing to the private root returns `exit_code: 0`, and the network probe
  returns `NO-DNS` / `EGRESS=000`.

And the half that is not a mechanism: both system prompts now say there is no browser, no
web search, no connections manager and no network, so a profile whose one tool errors
reports the error rather than inventing a route around it. The tools being absent is what
makes that true; saying it is what stops the model wasting a turn discovering it.

**What this says about the earlier checks.** `make check` proved the plugin registered its
tools and proved no remote credential existed. Neither question is "what can this session
reach", and that gap is what both amendments were. The rule set now asks it directly, in a
subprocess with `HERMES_HOME` pointed at the profile — and the first version of THAT rule
was itself wrong, modelling an absent `platform_toolsets.cli` as "unrestricted" when Hermes
models it as `hermes-cli`; it passed with 66 tools while a real session had none of them.
Each of these was found by mutating the check and watching it fail, which is the only
evidence a green check is worth anything.

## Third amendment: buddy, and what it taught about latency

A fifth profile, for talking out loud: short spoken answers, no thinking, three toolsets.
It exists because `placek/buddy` already runs a Hermes of its own, pinned at **0.19.0** from
PyPI, and that repo had worked out two things this one had not.

**`low` is not the floor.** buddy's `llm-proxy` measured what the template does with each
key, and this host reproduced it: `reasoning_effort: low` leaves 155 characters of
reasoning and 52 completion tokens, `enable_thinking: false` leaves 0 and 13. Both reach
the model through `chat_template_kwargs`, so the shim is where the choice belongs — it
gained `EFFORT=none`, which injects `enable_thinking: false` instead of a level and is
deliberately not in `LEVELS` (it is a different key, and the Laya judge has no opinion
about it). End to end on the same prompt: **6.01s through the Laya shim, 2.42s through
this one.**

**Tool schemas are the bigger lever, and it is not close.** buddy measured them with the
model's own tokeniser on a captured request: 10,918 of 14,882 prompt tokens were tool
schemas — 73%, against 3,550 for the personality and all the scaffolding — and each toolset
costs about a second of silence whenever the prompt cache has been evicted. They dropped
five toolsets on that basis for roughly 7.3s a turn. So this profile carries three
(`terminal`, `memory`, `clarify`) and resolves to four tools, where the extraction profiles
resolve to 28. No `kanban` and no `coding`: it talks to somebody standing in front of it,
it has no cards, and `coding` is a composite that would drag the browser back in.

**Its personality is buddy's file, not a copy of it.** `profiles/buddy/SOUL.md` is a link to
`placek/buddy/hermes/SOUL.md`, declared as a host path in the Makefile beside the others. A
copy would be a second Polish voice to keep in step and the two would diverge on the first
correction. The caveat is written where the link is: that file describes a body — a display,
two servos, a speaker — which is true when this profile serves the robot through buddy's
bridge and false in a bare TUI session.

### The detach, which this is the third profile to hit

`buddy` came up with `hermes-mobile-app-connector`, `qqbot` and `weixin` in
`plugins.enabled` and a 4191-byte regular file where a symlink into this repo had been.
Hermes installs every catalog entry marked `default: true` into a fresh home and records the
set in `config.yaml`; that write replaces the link and the profile silently detaches, after
which every rule in `make check` is reading a stale snapshot.

The repo already had the fix — `security.allow_lazy_installs: false`, because
`fetch_policy()` is consulted before anything is fetched *or* recorded — and had written
the whole story down under the default profile's `security:` block, where it cost an
afternoon the first time. The named profiles simply never got it. They have it now, and
`make check` fails on a detached config rather than quietly trusting one.

### On whether Hermes should own the voice

buddy's README says no, and gives a reason worth taking seriously: *"hermes can transcribe
and speak through its own toolsets, but then every reply would depend on the model
remembering to call a tool — and a robot that sometimes forgets to open its mouth is
broken."*

**That premise is stale at the version this repo pins.** `gateway/platforms/base_auto_tts.py`
is "post-handler auto-TTS synthesis… runs after the message handler returned" — deterministic
code on the reply path, not a tool the model elects to call. On 0.19.0 the objection held; it
does not describe `32db22f`.

What it does *not* settle is the bridge. buddy's bridge is not a TTS wrapper: it owns the
command queue the ESP32 polls, the guarantee that a reply is heard, and the face and neck
driven by where the robot is in a conversation. Auto-TTS replaces the synthesis step and
none of the rest. So the honest position is narrow: the reason buddy gives for keeping
speech out of Hermes no longer applies, and the reason for keeping the *bridge* does.

## Fourth amendment: buddy gets ears, a mouth, and the capabilities

The profile from the third amendment could talk but could not hear, and knew nothing. This
closes both, and corrects a rule here that is now false.

**The restriction was never "one plugin per profile".** The table above and the first
amendment read that way, and the `make check` rule enforced it literally. The rule it was
protecting is narrower: *the private plugins must not be DISCOVERABLE from a profile that has
remote credentials.* That still holds exactly as before — `private` stays out of `PLUGIN_NS`,
and `default` and `heavy` see none of it. What does not follow is one each: `buddy` now carries
`private/mail`, `private/agenda`, `private/diurnus` and `private/stackchan`, and is no less
isolated for it. It has no credentials, no egress toolsets, an air-gapped container and no
delegation, which is the whole of the argument.

It carries them because **there is no synchronous cross-profile call in Hermes.** The operator
asked for "informowanie o mailach — użycie profilu mail", and that cannot be built as written:
`_derive_owner_profile_home` derives a delegated child's home from the PARENT's session, so
`delegate_task` cannot target another profile, and the kanban route costs a 60-second dispatcher
tick plus a cold worker session. For a voice turn answering in about two seconds, neither is a
mechanism.

### Hermes owns the voice loop now, and buddy's objection to that is stale

`placek/buddy` states its reason in four places, the canonical one in `bridge/app.py:11`:
*"hermes can transcribe and speak through its own toolsets, but then every reply would depend on
the model choosing to call a tool — and a robot that sometimes forgets to open its mouth is
broken."*

True at **0.19.0**, which is what that repo pins, and not true here:

- **Inbound is deterministic.** Core registers no STT tool at all —
  `hermes_cli/tools_config.py:79` puts `stt` in `_CONFIG_ONLY_TOOLSETS` — and a
  `MessageType.VOICE` event is transcribed on the way in by
  `gateway/run_inbound_transcription.py:208`. There is nothing for a model to forget.
- **Outbound is post-handler code.** `gateway/platforms/base_auto_tts.py` runs *after the
  message handler returned*, gated on `voice.auto_tts` and `voice.auto_tts_mode`.

So `plugins/private/stackchan/` is transport and body only. What it still had to carry from the
bridge is the part that is not speech: one turn at a time, and a queue for a device that only
polls. `speech_text.py` came across too — not TTS logic, but nothing in Hermes knows that *this*
listener hears an asterisk as nothing and a leading dash as the word "myślnik".

**`send_voice` must be overridden, and its absence is silent.** No adapter capability check
exists in any auto-TTS gate: the base class synthesises and then falls through to
`_send_media_fallback_notice`, which posts text. An adapter without the override pays for the
synthesis and the robot says nothing. Pinned by a test for that reason.

### Two things measured rather than assumed

**The whisper model is shared, so the profiles must agree.** It is a process-global singleton
keyed by model name (`transcriber.py:344`) and one multiplexed gateway serves every profile, so
two profiles naming different models evict and reload each other on every alternation. buddy and
`default` both name `small`.

**The GPU pin this plan called for was not needed, and that was the plan's error.** It assumed
`device: auto` meant CUDA and that the gateway's few hundred MiB of VRAM was whisper. Neither is
true here: `ctranslate2` in the environment that actually holds faster-whisper reports **0 CUDA
devices**, so `auto` already resolves to CPU int8 — which the default profile's own comment had
recorded, measured at ~0.7 s for a 4.5 s clip, before this was looked at again. The VRAM belongs
to a session worker, and the gateway loads no CUDA libraries at all. No pin was added: it would
imply a problem this host does not have.

### What this does not fix

**diurnus is broken upstream and the notes capability is dead until it is repaired.** The
5-minute export timer fails (no SSH agent in the unit, and `2026-12-02.xit` does not parse — an
open task left in a past day), so `journal.json` is frozen with `today: 2026-10-28`. The plugin
reports it honestly rather than guessing: *"mają 15896 minut, a powinny mieć najwyżej 30"*. The
fix lives in `diurnus-data/tools/buddy/` and runs as the operator with his SSH key; nothing in
this repo can reach it.

**Two producers of notes is fine, and looks like a race.** While buddy's own Hermes is up, both
it and this profile append timestamped files to one queue, and the single `.path` unit drains
every file it finds oldest-first. Producers only ever add; the drainer takes all of them.

## Fifth amendment: the journal gets a profile, and the robot gives three back

A sixth profile, `diurnus`, and the first time this decision has taken a capability **away**
from a profile rather than adding one.

**The journal is its own role.** `diurnus-data` is a git repository of `[x]it` files that the
diurnus app syncs with a phone. Until now the agent read it through a JSON snapshot a host
timer exported every five minutes with the app's own parser — a design that was right for as
long as something maintained the exporter, and that had been dead for a month: `tools/buddy/`
in the journal's repo lost everything but `node_modules`, the unit exited 254 on every tick,
and the frozen snapshot answered every question with "moje dane są nieaktualne". The fourth
amendment recorded that breakage and said nothing in this repo could reach the fix. The fix
was to stop needing it: `private/diurnus` now reads the checkout directly, pulls before every
call, and writes entries into `BACKLOG.xit` — committed, pushed, and rolled back if the write
would leave the file unparseable. Full reasoning: [../issues/diurnus/spec.md](../issues/diurnus/spec.md).

**"Only one profile may read it" needed a second mechanism.** The plugin link closes
discovery, exactly as it does for mail and the calendar. It does not close the FILES: every
profile mounts `/srv/data/projects` and the journal lives inside it, so until now `heavy` —
Claude, read-write — could `cat` somebody's whole day with no tool involved at all. Two
mounts answer it, and both are enforcement rather than convention:

- the `diurnus` profile mounts **no part** of the projects tree, so its own shell cannot read
  what its tools read (the plugin runs host-side in the gateway);
- every other profile, the orchestrator included, mounts an empty read-only directory **over**
  the journal's path. Docker honours a mount over a subpath of another mount whatever the
  order, and `make check` fails on a profile that mounts the tree without the mask.

The cost is the orchestrator losing shell access to that repository. Taken knowingly.

**The fourth amendment is reversed, and the reason is new.** It said buddy must carry mail,
agenda and diurnus itself, because there is no synchronous cross-profile call in Hermes and a
card costs a dispatcher tick plus a cold worker — "for a voice turn answering in about two
seconds, neither is a mechanism". That was true. What changed is that **the robot can now
speak outside a turn**: `POST /announce` on the stackchan platform, built for the announcement
plugin ([../issues/announce/spec.md](../issues/announce/spec.md)). An answer that arrives a
minute later finally has somewhere to go, so buddy keeps `private/stackchan` and nothing else,
gains the `kanban` toolset — the fourth on a profile whose whole specification is latency —
and asks by card. A watcher in the announce plugin reads the finished card's summary out loud.

A live microphone with a real shell in a room is the last place the mail store should be
readable from. That argument was available before; what was missing was a way to ask.

### What this does not change

Leak path B is still open, and the card made it shorter rather than longer: a `mail` worker
can put a summary in `kanban_complete`'s `summary`, where the robot reads it out in the room
and it sits in a comment on the `personal` board. Code cannot tell a summary of a mail from a
mail. What is new is only that buddy no longer reads the store itself.

And the mask is a mount, not a permission: anything running as the operator **outside** a
container — this repo's tooling, a shell, Claude Code on the host — reads the journal as an
ordinary directory. `make check` proves the mask; it cannot prove the filesystem.

## Sixth amendment: the restriction retires, and the boundary moves to the writer

**This amendment withdraws the central mechanism of the decision above.** Not a refinement:
the rule that mail and the calendar must not be *discoverable* from a profile with remote
credentials is gone, and the profiles that existed to enforce it (`mail`, `calendar`,
`diurnus`) are deleted. What replaced it is narrower, cheaper and — this is the point — aimed
at the thing the operator was actually afraid of.

### What the fear turned out to be

Asked what the three-profile topology was protecting against, the answer was not a remote
model reading a mail. It was **buddy writing something strange**: the robot runs with
`enable_thinking: false` so it can answer out loud in two seconds, and a model that does not
think was about to be handed a calendar and a journal.

One fact collapses that fear to a single place: **`mail` and `agenda` cannot write at all.**
This decision recorded it in its own first version — "read-only by construction, not by
checking: the subcommand is a literal in the source; no code path reaches `notmuch tag`,
`notmuch new`, or `gcalcli add`" — and it is still true. The only writer in the three is
`diurnus_note`, which appends one line to a backlog, commits and pushes.

So the boundary moved from *which profile may discover a tool* to *which profile may call the
one that writes*, and that is a switch rather than a topology: `read_only: true` in
`diurnus.yaml`, per profile, because each of these plugins already reads
`$HERMES_HOME/<name>.yaml` and a named profile's `HERMES_HOME` **is** its own home. Under it
the writer is not registered at all — not disabled, not guarded inside the handler. A tool
that is absent cannot be called by a model that misread its own instructions.

### What the old shape cost

A quick lookup was a kanban card: a dispatcher tick plus a cold Hermes session, fifteen to
thirty seconds for "podaj treść maila", against about two for a tool in the asking profile.
For one day (2026-12-17, morning to evening) the robot reached mail, the calendar and the
journal by writing a card and hearing the answer announced when it closed — which worked, and
was a remarkable amount of machinery for reading one line.

### The shape now

| | `trismegistos` (default) | `buddy` |
|---|---|---|
| mail, calendar | `mail_search`, `mail_show`, `calendar_agenda` | the same — neither can write |
| journal | reads **and writes** (`diurnus_note`) | reads only (`read_only: true`) |
| kanban | board `default`, receivers `heavy` and `claudius` | none, and no `kanban` toolset |

`heavy` keeps its role. `claudius` is new: a thin profile whose turn reads a card, calls
`claude_task`, watches the run, writes `RAPORT.md` into the card's workspace and closes the
card. A kanban worker is always a Hermes session (`_worker_argv` is hardcoded to
`hermes_cli.kanban_worker_client`), so `claude -p` can only ever be its subprocess.

### The price, paid where this decision said it must be

The orchestrator can now hold a mail body in its conversation, and compaction ships the whole
conversation to whatever `auxiliary` names. So:

- **`compression` is local** (`provider: auto`). A full-context compaction now runs on the same
  single llama.cpp slot as the turn, which is a real pause on a long session. The OpenRouter
  pins stay in the file as comments: what they measured still holds, the premise does not.
- **`title_generation` is off.** It is the only auxiliary task that fires unprompted, once per
  session, for a string nobody reads twice.
- **The private extract root inverts.** It was mounted into the local profiles and deliberately
  not into the orchestrator; now it is mounted into the orchestrator — which is the profile
  that produces extracts — and still nowhere near `heavy`.
- **`private` rejoins `PLUGIN_NS`**, so the namespace reaches the default home. That exclusion
  *was* the restriction; `make check`'s rule about it now asserts the opposite.

### What this does not change

**Leak path B is still open and is now the only one.** A brief or a card body for `heavy` or
`claudius` leaves the machine, and nothing can tell a summary of a mail from a mail. Both the
orchestrator's SOUL and `private-data` say it in as many words: a brief names a file and a
question, never a quoted mail.

**The approval gate still cannot reach a worker.** That is why `claude_card` takes the yes in
the session where a human is present and carries it as a one-time token bound to the brief's
digest and the workdir (`approval_token.py`). `claude_task` consumes it instead of asking, and
only when the environment says it is really running as a worker.

**Nothing enforces the assignee matrix.** With two receivers and no workers that write cards,
the rule is prose in `delegate` and in the worker's SOUL. `kanban.dispatch_profiles` is
deliberately unset: it is fail-closed, and a profile added later and forgotten there would
have cards that never run, with nothing in any log to say why.

## Seventh amendment: claudius first, heavy second, and the judge is gone (2026-12-20)

The ladder this decision lived beside no longer exists. The failure-driven `escalate` tool, its
Laya "how far past a child is it" judge, `escalation_mode` and `escalation_status` were
removed; the plugin stays because it carries the hand-off tools. Delegation is one rule:

- **A card, never a child.** `claude_card` for `claudius` (Claude Code on Paweł's
  subscription) **first**; `heavy_card` for `heavy` (Claude on the metered API) when
  `claudius` failed, is locked out, or the work is thinking over text. Each asks the user,
  once per card, on purpose: one is subscription hours, the other is money.
- **`heavy_card` is a plugin tool, not `kanban_create`.** The `kanban` toolset reaches only
  the TUI (the wrapper's `HERMES_TUI_TOOLSETS` pin); `focus` drops it on the Desktop and
  Telegram. A tool registered in `coding` reaches every surface, Desktop being the primary one.
- **One board.** `default`. The `personal` board went with `mail` and `calendar`; `buddy` has
  none. The table above is the record of the shape before this amendment: the `claude`
  profile in it is `claudius` now.
- **The receiver cuts the branch and commits.** The brief names the feature branch; the
  receiver cuts it from the base and commits atomically there; the orchestrator verifies.
- **Outcome ledger receivers:** `inline`, `claude` (claudius), `heavy`, and `child` kept
  for old rows only.
- **Not all of it stays local, and that is a stated trade.** `claudius` and `heavy` run on
  Anthropic, `heavy` and vision (`auxiliary.vision`, Claude Haiku) need `ANTHROPIC_API_KEY`.
  This follows from the subscriptions the operator currently holds; the stack is
  local-first, not local-only.
