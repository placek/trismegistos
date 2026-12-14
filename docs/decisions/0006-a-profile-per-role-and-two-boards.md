---
title: A profile per role, and two boards
type: decision
status: accepted
updated: 2026-12-14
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
