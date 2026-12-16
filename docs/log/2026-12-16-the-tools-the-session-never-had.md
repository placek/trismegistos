---
type: log
status: done
updated: 2026-12-16
---

# 2026-12-16 — the tools the session never had

Found by reading what the agent itself said in a live session: *"the path to Claude Code is
closed in this environment (no `claude_task`, `escalate` or CLI)"* — hours after both were
merged, installed and reported as present.

## What happened

The report was right and the earlier verification was wrong. `make check` asserts that this
repo's plugin tools are **in the `coding` toolset**; what matters is whether a session is
**given** that toolset, and the default profile declared no `platform_toolsets` at all. The
measurements and the Hermes mechanism behind them:
[../findings/toolsets-reach-a-session.md](../findings/toolsets-reach-a-session.md).

Short version: `coding` arrived only through the `focus` posture, which needs an
interactive surface **and** a code-workspace cwd. A TUI started in this repo had the tools;
the same agent on Telegram never did, and the desktop surfaces resolved to zero tools.

Not a regression from the hand-off: `escalate` had the same hole for as long as it has
existed, which is why its spec's "walk the path once on alpha" was still outstanding.

## What changed

- `profile/config.yaml` declares `platform_toolsets` for `cli`, `telegram`, `local` and
  `desktop`: the sixteen sets the default composite already gave, plus `coding`. All four
  surfaces now resolve to 35 tools including this repo's seven.
- `scripts/check.py` gained `check_default_session`, which asks the session rather than the
  registry on every declared surface. The private profiles have been asked this question
  since the mail profile came up with no mail tools; the default profile never was.

## Verified

`make check` exits 0 with `default/cli`, `default/telegram`, `default/local` and
`default/desktop` each reporting 35 tools including this repo's own; `make test` 297 passed,
1 skipped; `make reload-hermes` ready, so new sessions get it. The guard was checked
negatively too — against the pre-change config it reports `cli` missing all seven tools and
`local` at zero.

## Follow-ups

- A focused session has `claude_task` but no `web_research`; a Telegram one has both. That
  is Hermes' posture, and changing it means moving off `agent.coding_context: focus`.
- The escalation spec's live walk-through is still outstanding and now has a plausible
  reason why it never happened.

## Related

- [../findings/toolsets-reach-a-session.md](../findings/toolsets-reach-a-session.md)
- [../issues/handoff/spec.md](../issues/handoff/spec.md)
