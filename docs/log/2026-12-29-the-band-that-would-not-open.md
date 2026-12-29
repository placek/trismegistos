---
type: log
status: done
updated: 2026-12-29
---

# 2026-12-29 — the band that would not open

`make quality` could not rank one configuration against another: 100% on the easy tier and
87% on the hard one, with a single discriminating task. Five new tasks were written to sit in
the band `hard-isoweek` occupies — a precise specification whose edge cases cannot be guessed,
implemented from scratch, no imports.

## The tasks, and the audit that came first this time

`hard-romanparse` (a strict parser that must reject `IIII`, `VV`, `IC`, `IXI`, `MCMC`, `VX`),
`hard-addmonths` (clamping to month end across leap years), `hard-wildcard` (`*` and `?` with
the backtracking edges), `hard-intervals` (subtracting half-open sets where `[0,1)` and
`[1,2)` do not overlap), `hard-csvline` (RFC 4180 quoting, including `'"a"",""b"'`).

Each carries a **reference solution**, and `--self-test` runs every hidden test against it.
All five passed before the model saw them. That matters because a wrong test makes the model
look wrong, which is the failure this campaign repeated four times before it started auditing
instruments ahead of results rather than after them.

## The result: they did not discriminate

| task | result | times |
|---|---|---|
| hard-romanparse | **2/3** | 210 s, 308 s (ValueError), 286 s |
| hard-addmonths | 3/3 | 28-51 s |
| hard-wildcard | 3/3 | 14-20 s |
| hard-intervals | 3/3 | 48-57 s |
| hard-csvline | 3/3 | 19-66 s |
| **band tier** | **14/15 (93%)** | |

The pre-registered rule said a tier landing above 80% means the tasks did not discriminate,
and to say so rather than invent stranger ones. **93% is above it**, and worse than the 87%
this was meant to improve on.

Three attempts at task design now read 100%, 87%, 93%. The one real failure here is a false
rejection by an otherwise correct strict parser, after 308 seconds of reasoning.

## What that settles

**`make quality` is a regression gate, not a ranking instrument.** Across all three tiers it
is 51/54 — 94% — and that is the baseline a future configuration would have to break
grossly to be noticed. It answers "does the model still write code that runs", repeatably,
with a control that fails and tests proven against references. It does not answer "is this
quant better than that one", and no amount of task invention is going to make it, because the
model is simply good at this class of work.

**The instrument for ranking configurations already exists**: `make perplexity`, which settled
D5 and D8 this week on differences of 0.0236 and 0.0000 respectively. That is the right tool
for a quant or a KV type, and this one is the right tool for a regression.

So the task-writing stops here, on the rule that was written before the run rather than on
fatigue.

## A smaller lesson

The run was piped through `tail -24` and the three `hard-romanparse` run lines were cut off
the top — the one failure's reason was missing from what I read first. The report JSON had it
(`ValueError`, 308.5 s), which is the only reason this entry can name it. A harness that
writes its own record outlives the pipe somebody wrapped it in.
