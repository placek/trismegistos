---
title: Which of the expensive tools can actually run on this box
type: finding
status: confirmed
updated: 2026-12-28
tags: [tools, prompt-cost, sandbox, measurement]
---

# Which of the expensive tools can actually run on this box

`make prompt-cost` put 16,651 tokens of tool schema in front of every turn, 81% of what
this repo adds to a prompt, and named a suspicion: that several of the most expensive tools
may not work here at all. A suspicion is not a finding, so each was called once, read-only,
through Hermes' own dispatcher (`tools.calls.handle_function_call`, pre-tool-call hook
skipped so no approval prompt hangs). What follows is what each tool said about itself.

| tool | tokens | verdict |
|---|---|---|
| `computer_use` | 1,655 | **dead** |
| `browser_exec` | 953 | **dead** |
| `browser_vault` | 601 | **live, orphaned** |
| `manage_connections` | 1,153 | **live** |
| `web_extract` | 474 | **live** |
| `vision_analyze` | 417 | credential present, not called |
| `web_search` | 392 | **live through a fallback** |

## Dead, and they say why

Both name the same missing runtime, and it is one this repo excludes on purpose —
`make runtime` installs with `--without cua-driver --without chromium`:

> `computer_use backend unavailable: Bot Desktop needs Xvnc, xfwm4, xfce4-panel, xfdesktop,
> xfsettingsd, dbus-run-session, xauth, xdpyinfo, xprop inside the terminal backend's
> sandbox. The configured image does not have them`

> `The local browser could not be started: The browser cannot run here`

Together 2,608 tokens of schema for two tools that cannot answer.

## Live, orphaned

`browser_vault` answers `{"success": true, "items": []}` — the call works. Its purpose does
not: saving a login needs a login page, which needs the browser that cannot start. It is
601 tokens describing an action that has nowhere to happen.

## Live, and the suspicion was wrong

- **`web_extract` works**: fetched `example.com` and returned its title and content.
- **`web_search` works, and the CA-bundle suspicion was wrong.** On 2026-12-28 its primary
  backend failed with `invalid peer certificate: UnknownIssuer` against mojeek and yahoo,
  and a "one-shot keyless rescue" answered instead. That was written up here as a broken
  trust store in the Hermes venv's HTTP client, with a warning that everything using that
  client shares it. **Tested and refuted the same day**: `ddgs` called directly in that
  venv returns results both with `SSL_CERT_FILE` set as the operator's shell has it and
  with it unset — two arms, one variable, both fine. `ddgs` rotates between search
  backends, and the two that failed were upstream hosts rather than anything local. No
  local defect, nothing to fix, and the fallback did exactly what it is for.
- **`manage_connections` works**, and returns the hosted-connector roster: gmail,
  googlecalendar, notion, googlesheets, all `enabled: true, connected: false`. So the tool
  is not broken; what it offers is the road this stack deliberately did not take — mail
  through notmuch and the calendar through gcalcli, locally, which is the whole point of
  decision 0006. Dropping it is a policy call, not a repair.
- **`vision_analyze` was not called.** `ANTHROPIC_API_KEY` is in the profile's `.env`, so it
  has what it needs; a call costs money and proving the credential exists is enough for a
  prompt-cost decision.

## What this is worth

2,608 tokens are provably dead (`computer_use`, `browser_exec`) and 601 more are orphaned
(`browser_vault`): **3,209 tokens, 19% of the schema block**, for capability this box does
not have. `manage_connections` is another 1,153 if the operator decides the connector path
is one he never wants — a decision about what the agent is for, not about whether it works.

## What this does not settle

Whether removing them is free. A tool absent from a session is a tool the model cannot
reach for and also cannot be told about; `web_search` is in the same toolset as tools that
do work, and the toolset is the unit Hermes resolves. The mechanism for dropping one tool
rather than a whole toolset is `agent.disabled_toolsets` plus `platform_toolsets`, and
neither was tested here.
