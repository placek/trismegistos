---
type: log
status: done
updated: 2026-12-25
---

# 2026-12-25 — the shape of a ban, and four and a half seconds a turn

Phase A left the CJK ban costing 4.4-4.8 s per request, inside llama.cpp, before a token
is generated, and superlinear in the number of entries. The plan from it was to narrow the
table. The measurement that was supposed to size the narrowing found the cause instead,
and no narrowing is needed.

## What was pre-registered

The decision was the **wire shape**, not the contents: llama.cpp accepts `logit_bias` as an
object (`{"<id>": -100}`, what the on-disk table is) or as a list of `[id, bias]` pairs.
67 µs per entry is far too slow for appending to a vector, so the suspect was the server
turning 65,932 string keys into its own table. Metric: wall minus the server's own
`prompt_ms + predicted_ms`, median of 3, against the router directly so the shim is out of
the path. Threshold, written first: **adopt the list form under 0.5 s**; between 0.5 and
4.4 s report the gain, keep the object, and go on to tier the table. Negative control: an
empty bias must land on the 0.05 s floor.

## The result, three of three, no overlap

| shape | entries | body | outside generation |
|---|---|---|---|
| object `{"<id>": -100}` | 65,932 | 1,026 KiB | **4.40-4.67 s** |
| list `[[id, -100], …]` | 65,932 | 1,026 KiB | **0.09-0.10 s** |
| empty | 0 | 0 KiB | 0.05-0.06 s |

Same ban, same count, the same 1,026 KiB on the wire. Generation itself was identical
across all three arms. **The shape alone is 48×**, and the control sat on the floor.

## What changed

`effort/server.py` builds the table once in the list shape (`bias_pairs()`) and sends that,
whatever shape the caller used; a caller's own entries are still kept and still win. The
map stays on disk, because a map is what is natural to generate and to diff.

Measured on the production path after restarting the three units, against Phase A's figures
for the same requests:

| shim | before | after |
|---|---|---|
| auto (the orchestrator) | 4.77 s | **0.22 s** |
| fixed low (mail, calendar) | 4.64 s | **0.11 s** |
| no-think (the robot) | 4.63 s | **0.08 s** |

`make check` still reports the ban at 65,932 tokens, so nothing was traded for the speed.

## What was learned

**A format choice with no visible failure mode is exactly where seconds hide.** Both shapes
are correct, both are documented, both ban the same tokens; one of them costs 4.5 s a turn
and nothing in the stack would ever have said so. The check that proves the ban is sent
cannot see it, the tests that pin the merge logic asserted the slow shape as the expected
value, and no answer is wrong either way.

**The instrument that found it was one subtraction.** Wall minus the server's own
`prompt_ms + predicted_ms` separates "the model is slow" from "the path around the model is
slow", and it is the number that made the first diagnosis possible at all. It belongs in
`effort/bench.py` rather than in a scratch script, which is owed.

**The pre-registered threshold did its job.** 0.5 s was written down before the run, the
result was 0.09 s, and the ruling needed no argument. The narrowing plan that was ready to
go — tier the Unicode ranges, gate on `make cjk-check` — is cancelled, not deferred: there
is nothing left to buy.

## What is owed

- `outside generation` belongs in `effort/bench.py`, and `make effort-verify` should fail
  if it exceeds a threshold, so this cannot come back silently.
- After a restart the first request through the auto shim still pays Laya's cold
  `Router(preload=True)` build — 8.4 s here. It is now the largest single per-turn cost
  left on that path, and it is measured once rather than ruled on.
- `make cjk-check` has still never been run. The ban is proven to be *sent*, not to *work*.
