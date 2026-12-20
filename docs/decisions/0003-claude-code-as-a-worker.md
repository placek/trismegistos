---
title: Claude Code as a worker, driven by this repo's skills
type: decision
status: accepted
updated: 2026-12-11
tags: [skills, escalation, claude-code, harness]
---

# 0003 Claude Code as a worker, driven by this repo's skills

Claude Code runs the work; Hermes stays the harness. The skills in `skills/` are written
once, in capability language, and each harness maps capabilities to its own tools through
one small adapter. A background run is approved once at launch and bounded by what its
tool allow-list permits, because no human is inside it to ask a second time. The outcome
row stays Hermes': the verdict belongs to whoever ran the acceptance check.

## Context

The stack was built with one local model doing almost everything and Claude Code as a
rung reached only after a failed acceptance check. Inverting that — Claude Code first for
anything non-trivial — raised a worry worth more than the inversion itself: the skills and
plugins in this repo are the work, and a worker that cannot read them is a worker that
does not follow the house method.

Six facts settled what was possible:

- **The subscription is usable programmatically, officially.** `claude setup-token` is
  documented as requiring a Claude subscription, and `--bare` states that under it "Anthropic
  auth is strictly `ANTHROPIC_API_KEY` or `apiKeyHelper` — OAuth and keychain are never
  read", which is what proves the normal path reads the subscription's OAuth. `escalate`
  already relies on this by stripping `ANTHROPIC_*`.
- **The skill format is the same.** Claude Code reads `SKILL.md` with `name`/`description`
  frontmatter and exposes each as `/skill-name`; a whole tree loads per session with
  `--plugin-dir` (repeatable, directory or `.zip`). This is why `graft init` writes
  `.claude/skills/graft/`.
- **Plugin tools reach it as MCP.** `--mcp-config` plus `--strict-mcp-config`; `graft` is
  already an MCP server, so the pattern exists in this repo.
- **The harness-specific vocabulary is one phrase.** Across the skill tree: `skill_view`
  42 times in 20 files, `escalate` 6 in 2, `delegate_task` 4 in 2, `playwright-cli` 3 in 1,
  and one mention each of `web_research`, `web_extract`, `graft_wire` and
  `${HERMES_SESSION_ID}`. `terminal()` and `skills_list` appear nowhere — the skills
  already say "the project's `check` target" rather than naming a tool.
- **A background run has nobody to ask.** `claude --bg` returns immediately and
  `claude agents` manages the run, so `--permission-mode manual` is useless inside it; the
  usable modes are non-interactive, bounded by `--allowedTools`.
- **The verdict exists only in the orchestrator.** `delegate` states that a receiver's
  "done" is a claim and that a stronger model does not make its claim evidence;
  `docs/issues/ledger/01-record-outcomes.md` records that the hard part of the ledger is
  who writes the row.

## Decision

1. **One skill tree in capability language, plus one adapter per harness.** A skill says
   "load the `tdd` skill" and names what a capability *is* — a child, a fetched page, a
   browser at the UI seam — rather than the tool that provides it. One small file per
   harness maps capability to tool (`delegate_task`, `web_research`, playwright-cli for
   Hermes; the equivalents for Claude Code) and is injected by that harness:
   `skills.auto_load` here, `--append-system-prompt-file` there.
2. **One yes per launch; everything else bounded by capability.** Hermes' approval gate
   fires once, at launch, naming the ticket and the workdir. Anything that would need a
   second yes — push, publish, installing a dependency, any effect outside the repo — is
   absent from `--allowedTools`, so the run cannot perform it rather than being trusted not
   to. This is what `escalate` already does by listing `git commit` and `git stash` while
   omitting `git push`.
3. **`record_outcome` stays Hermes-only.** It is not exposed to Claude Code over MCP. The
   orchestrator writes the row after running the acceptance check itself.

## Alternatives considered

- **A shim fronting `claude -p` as an OpenAI-compatible endpoint**, so `delegate_task`
  could run on Claude. Rejected: it stacks two agent loops, loses the tool-calling
  protocol, and turns every action into text. `--input-format stream-json` with
  `--session-id` / `--resume` gives a programmatic multi-turn channel without it.
- **A generated Claude Code variant of the skill tree** (a make target rewriting tool
  names). Rejected: the generated copy is a second home for the same rules, it needs a
  drift test, and the problem it solves is one phrase repeated 42 times.
- **Leaving the skills Hermes-flavoured** and letting Claude Code read around the
  references. Rejected: a skill that assumes its reader is Hermes is exactly why a worker
  would not follow the house method.
- **One yes per Hermes session** for background runs, as orchestrators get. Rejected: an
  orchestrator's yes is about the order of work; this one spends the user's quota and lets
  another process write to the tree.
- **A second gate inside the run.** Impossible as an approval — there is no human in a
  background run — so it becomes a capability question instead.
- **`record_outcome` over MCP as well.** Rejected, and not a close call: it would let the
  worker grade itself and destroy the only dataset that can calibrate the escalation
  threshold.

## Consequences

- Two tickets planned for the inversion mostly disappear. `claude --bg` plus
  `claude agents` is the non-blocking launch that `docs/issues/escalation/01` was going to
  build, and the shim is not needed at all.
- **The visibility ceiling is the price.** Hermes sees a receipt, not a trace:
  `--output-format json` yields `result`, `total_cost_usd`, `num_turns`, `session_id` and
  `subtype`, which is what `escalate`'s runner already parses. The richer channel exists
  (`--output-format stream-json`, `--include-partial-messages`,
  `--forward-subagent-text`, which forwards subagent text *and* thinking blocks), but
  Hermes exposes no plugin-facing way to push progress into the TUI or desktop UI —
  `tui_gateway/tool_progress.py` is driven from `cli.py`/`run_agent.py`, and the plugin
  hooks observe the *model* stream, not a tool's. So progress reaches the user as a log
  file read on demand, `claude agents --json` status, a hard `--max-budget-usd` ceiling,
  `-w/--worktree` isolation, and the diff — not as a live inner trace. Raw chains of
  thought are never returned by any Anthropic model.
- **Where watching matters more than cost, a metered model is the answer instead.** Run
  through OpenRouter (already wired in this profile for auxiliary tasks) and the model is
  Hermes' own: every tool call is a Hermes tool call, so the desktop renders it natively
  and the skills apply with no adapter — paid per token rather than flat. Which tier runs
  a given piece of work is a separate decision, not settled here.
- Every skill gains a reader it was not written for, so wording that assumed Hermes
  becomes a bug rather than a quirk.
- **(2026-12-20: the `escalate` tool was dropped after all**, as the failure-driven door; see the
  seventh amendment to [0006](0006-a-profile-per-role-and-two-boards.md). What follows about the
  subprocess, the stripped environment, the lockout and the log is carried by `claude_task` /
  `claude_card`.)
- `escalate` is revised rather than dropped: it still owns the subprocess, the stripped
  environment that keeps the run on the subscription, the limit lockout and the decision
  log — all of which a Claude-first stack needs more of, not less.
