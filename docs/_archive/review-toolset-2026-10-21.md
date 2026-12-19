> **Archived 2026-12-12** from the repo root, per [`docs/issues/adopt-docs-layout.md`](../issues/adopt-docs-layout.md).
> This was the 2026-10-21 stack audit. Its recommendations have since been actioned:
> `routing-mode` and the `probe` plugin are gone, `security` / `threats` / `perf` now
> exist, and `.issues/` became `docs/issues/`. The old skill and plugin names below
> are kept as history, not live paths.

# Toolset review: trismegistos agent stack

**Date:** 2026-10-21
**Scope:** SOUL.md, skills/, plugins/, MCP connections, profile config — assessed against
the goals: maximum efficiency in project realisation, strict coding discipline,
strict human-facing reporting.

## 1. Current state

### SOUL.md
Strong and goal-oriented as written. Two failure modes named (claiming without checking,
scope drift), standards list (evidence, read-before-write, smallest diff, one change kind
at a time), communication rules (proportional, no pleasantries, say the uncomfortable
thing), limits section (delegate vs escalate, single slot, no self-approval).
No changes proposed. It is the part of the stack that is doing its job.

### Skills (28)
The pipeline is complete and better than the standard community offerings:

| stage | skill(s) | assessment |
|---|---|---|
| plan | `ship`, `grilling`, `to-spec`, `to-tickets`, `triage`, `wayfinder` | complete; gates + rulings are stricter than any surveyed pack (superpowers, cc-engineering-skills, SDD kits) |
| refine | `domain-modeling`, `codebase-design`, `grill-with-docs` | complete |
| code | `tdd`, `implement`, `refactor`, `diagnosing-bugs`, `delegate` | complete; red-before-green + seams + anti-patterns is the strictest formulation found in the field |
| review | `code-review` | two-axis (Standards/Spec) with Fowler smell baseline — good. Note: it says "parallel sub-agents" but this stack has one slot; children serialize. Cosmetic: reword to "in sequence". |
| verify | `verify` | auto-loaded, good |
| report | `to-report`, `to-agent`, `to-questionnaire`, `wait-what` | complete and unusually strict (inverted pyramid, one ask, honest status) |
| support | `research`, `resolving-merge-conflicts`, `prototype`, `improve-codebase-architecture`, `writing-for-agents`, `hermes-agent` | fine |

**Stale / dead:**
1. `skills/routing-mode/` — README marks it stale: "the routing tools it drives no
   longer exist". Invoking it does nothing. **Delete.**
2. `plugins/trismegistos/probe/` — THROWAWAY by its own label; the question it existed
   to answer (does the approval gate reach a human from a plugin tool) is answered by
   the escalation plugin being built and implemented. **Delete plugin + config line**,
   after confirming the answer is recorded in `.issues/escalation/spec.md`.
3. README "Known limits" still says "`skills/delegate` still describes rungs that no
   longer exist" — the current `delegate` SKILL.md is up to date (single child slot,
   escalation proposal). **Fix the line.**

### Plugins
- `graft` — code-graph wiring per project. Keep; it is the house answer to
  context7-of-your-own-repo.
- `escalate` — the only path to Claude Code, gate-protected, fails closed. Keep.
- `web/defuddle` — pinned extract backend + `web_research`. Keep.
- `web/tavily`, `web/firecrawl`, `web/ddgs` — keyless search/extract rescue ring. Keep.
- `probe` — see above.

### MCP connections
**The agent itself has no MCP servers connected** (no mcp.json in the profile; the
browser plugin is disabled). The only MCP in the system is `graft`, and it is wired
into *target projects* for Claude Code, not into this agent. That is a deliberate
lean setup: the agent works through its own tools (terminal in the sandbox, search
files, web research). Nothing is missing from the core coding loop because of it.

### Config
Already maximally tuned for a local model: `tool_use_enforcement`, `verify_on_stop`,
`stall_guards`, checkpoints, single child slot, effort shim, `auto_load` held to two
skills (verify, delegate) for context economy. No changes proposed.

## 2. Gap analysis — what the surveyed field has that this stack does not

Surveyed: obra/superpowers (already the parent of the stage shape),
tjboudreaux/cc-engineering-skills, mariano-aguero/spec-driven-development-skill,
BMAD, Squelette, and the 2026 MCP shortlists (GitHub, Context7, Playwright,
Serena, Postgres, Sentry).

| gap | what it covers | worth adding? |
|---|---|---|
| **Security review** | threat model of a diff: injection, secrets in code/commits, authz, dependency risk. cc-engineering-skills has `eng-security-safety`; nothing here does | **Yes — skill only.** A `security-review` skill: a checklist run at ship's verify stage for any diff touching input handling, auth, filesystem, network, deps |
| **Performance** | measure before/after, budgets, no speculative optimisation. `diagnosing-bugs` covers perf *regressions* but not perf *work* | **Yes — skill only.** A `perf` skill: baseline first, budget stated, evidence in, no unmeasured tuning |
| **API/contract design** | interface contracts locked before implementation; SDD kits treat this as a first-class step; `to-spec` covers it loosely | **Borderline.** The spec stage already locks behaviour. A separate skill risks ceremony. **Propose: fold two rules into `to-spec`** (external interface = a contract with examples; breaking changes = a named decision) |
| **Observability** | logs/metrics/traces designed in, not bolted on | **No.** Project-specific; a skill would be generic filler for most tickets |
| **Serena MCP** (LSP semantic tools) | symbol-level retrieval/editing, 40+ languages | **No.** Graft already provides the code-graph layer (map/ask/callers/skeleton/grep). Two code-graph tools fighting over the same context is the exact failure the stack avoids |
| **Context7 MCP** (version-pinned library docs) | up-to-date API docs for third-party libraries | **Optional, needs a key.** Web research (defuddle+tavily+firecrawl) already covers "read the docs"; Context7 is better at *version-pinned* docs. Add only if you hit docs staleness in practice, and it costs an API key |
| **Playwright MCP** (browser check) | verifying UI work in a real browser | **Optional, project-dependent.** Only if you are doing browser-facing work in this stack. The browser plugin is deliberately disabled |
| **GitHub MCP** (PRs/issues) | PR/issue automation | **No.** The workflow is git-in-terminal + `.issues/` markdown, deliberately; the PR step in `ship` is one terminal call |
| **Postgres/Sentry MCP** | live data / incident triage | **No.** Per-project, not general; add per-project when a project needs it |

## 3. Proposed actions (accept / reject each)

| # | action | kind | why |
|---|---|---|---|
| A1 | Delete `skills/routing-mode/` | cleanup | dead tools, README already says so |
| A2 | Delete `plugins/trismegistos/probe/` + its `plugins.enabled` line | cleanup | throwaway; question answered by the escalation plugin |
| A3 | Fix README "Known limits": remove the stale `skills/delegate` claim | doc | the skill is current |
| A4 | New skill `security-review`: diff threat-model checklist, wired into `ship` stage 5 | **new capability** | the one strict-coding gap found |
| A5 | New skill `perf`: baseline→budget→measure, no unmeasured tuning, wired into `ship` as a stage-4 discipline when a ticket is perf-scoped | **new capability** | perf work currently has no home |
| A6 | Add two contract rules to `to-spec` (external interface as a contract with examples; breaking changes named) | tighten | closes the API-design gap without a new skill |
| A7 | Reword `code-review` "parallel sub-agents" → "in sequence (single slot)" | doc | prevents a future reader expecting fan-out that cannot happen |
| A8 | **Context7 MCP** | optional, needs key | only if docs staleness bites in practice |
| A9 | **Playwright MCP** | optional, needs node+browser | only for browser-facing projects |

Recommended: A1–A7 now (all cheap, all in-repo, verifiable with `make test` /
`make check-offline`). A8/A9 held until a concrete need appears — the house method
says do not add capability you have not been blocked by.

## 4. What is NOT recommended

- Serena MCP (duplicates graft), GitHub MCP (duplicates the git workflow),
  Postgres/Sentry (per-project, not general), spec-driven frameworks
  (BMAD/SDD kits — the `ship` pipeline is already the stricter version),
  cc-engineering-skills (duplicates tdd/verify; its unique skills are A4/A5),
  superpowers plugin (explicitly disabled: it ships competing process skills).
