---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — cutting the tools that cannot answer

Phase B's decision, taken on the finding that three of the most expensive tool schemas
describe capability this box does not have
([which-tools-can-actually-run-here.md](../findings/which-tools-can-actually-run-here.md)).

## What changed

`profile/config.yaml` — `agent.disabled_toolsets` gains `browser` and `computer_use`
beside the `delegation` that was already there.

## Does `disabled_toolsets` cut one tool?

**No — it takes toolset names only.** `tools/toolsets.py: _apply_toolset_selection`
validates each entry as a toolset and prints `⚠️ Unknown toolset` for anything else, so a
tool name there does nothing at all, silently as far as a running agent is concerned.

It happens to be the right granularity here, which is luck rather than design:
`computer_use` is a one-tool toolset, and `browser` carries only browser tools
(`browser_exec`, `browser_vault`, plus `browser_cdp` and `browser_dialog`, which the
schema layer already rewrites out of this profile). Two notes for the next time:

- A name starting `hermes-` or carrying a `posture` is **not** fully subtracted: only its
  non-core delta is, so disabling `hermes-cli` would not have removed these.
- The subtraction is applied **last**, after every composite has been expanded, so `coding`
  and `hermes-cli` re-listing the browser tools cannot put them back (upstream #17309).

## The effect, measured

| | before | after |
|---|---|---|
| tools in the definitions a request carries | 42 | **39** |
| tool schema | 16,651 tokens | **14,033 tokens** |
| schema share of what this repo adds to a prompt | 81% | 78% |

**−2,618 tokens, 15.7% of the block.** Note that the three cost 1,655 + 953 + 601 = 3,209
when each is measured alone: a per-tool number includes a share of the template's framing,
so the sum of the parts overstates what removing them buys. The paired measurement of the
whole block — render with the real definitions, render without them, subtract — is the
honest figure, and it is 591 tokens smaller than the arithmetic.

Guardrail: exactly those three left the definitions and nothing appeared, on all four
surfaces. `make check` → `all checks passed`, `web_research` still in the session,
`make test` → 521 passed.

## What was learned

**The guardrail caught my own instrument first.** The first diff said `web_research` had
been lost and three unrelated tools had appeared — measured through
`_select_tool_names`, which is the *requested* set before availability filtering, not the
set a request carries. Re-run at the layer the decision is about
(`tools.schemas.get_tool_definitions`, the definitions that go on the wire) it was exactly
the three and nothing else. The rule that caught it is the one about the instrument
containing the layer you are deciding about, and it caught it in the measurement that
exists to catch things.

**`make check` counts the requested set too.** It reports "default/cli: 42 tools" where the
model is now given 39, because `_session_tools` reads the same pre-filter layer. What it
proves is still true — this repo's own tools reach the session — but the number beside it
is not the model-facing one.

## What is owed

- `profile/config.yaml` takes effect for the **next** session, so the gateway has to be
  restarted for the saving to reach a live turn.
- `manage_connections` (1,153 tokens) is untouched: it works, and whether the connector
  road is one this stack wants is a policy call rather than a repair.
- The CA-bundle failure behind `web_search`'s primary backend, which has nothing to do with
  prompt cost and is still unexplained.
