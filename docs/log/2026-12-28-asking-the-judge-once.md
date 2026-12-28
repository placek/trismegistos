---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — asking the judge once, and the threshold that cannot be set yet

Phase E was meant to calibrate `HARD_THRESHOLD` from the journal. It cannot be, and the
attempt found something else instead.

## What the journal actually holds

4,647 lines carrying `P(hard)` since 2026-10-01. Two formats — the older
`effort=medium (P(hard)=0.452 < 0.5)` and the current one with `turn=<key>` — and the
second makes the real unit visible: **4,423 of those lines are 399 distinct turns**, about
**11 requests per turn**, because every tool-call round trip carries the same last user
message.

Over those 399 turns: 125 medium, 274 xhigh, P(hard) from 0.300 to 0.677, median 0.560.

```
  0.30-0.35    1
  0.35-0.40    8  ###
  0.40-0.45   26  ###########
  0.45-0.50   90  #######################################
  0.50-0.55   69  ##############################
  0.55-0.60   71  ##############################
  0.60-0.65  115  ##################################################
  0.65-0.70   19  ########
```

**There is no split to read off.** The values are smeared across the middle third with a
mild lean towards 0.60-0.65 and no valley anywhere — which is what upstream says to expect
("over-confident as shipped, the calibration does not transfer"). At the current 0.5, 68.7%
of turns get xhigh; at 0.55, 51.4%; at 0.60, 33.6%.

So the threshold stays at 0.5, and **not because 0.5 was validated** — because nothing here
can validate any value. The outcome ledger is empty (`make report`: "No outcome rows
recorded yet"), so there is no label saying whether a turn needed what it got, and the
shim's log carries a hash of the turn rather than its text, so the 399 turns cannot be
labelled after the fact from the log alone.

## What fell out of it

**The judge was being asked once per request, not once per turn.** The same verdict, ~11
times, at 0.146 s a time. Measured on one turn asked six times, outside generation:

| | first request | repeats (median) |
|---|---|---|
| auto shim, judge per request | 0.299 s | **0.192 s** |
| fixed shim, no judge at all | 0.077 s | 0.046 s |
| **auto shim, verdict cached** | 0.341 s | **0.044 s** |

Cached, the repeats land *on* the no-judge floor. Across a turn of 11 requests that is
about **1.4 s less per turn**, and `make check`'s own probe fell from 0.16 s to 0.04 s as a
side effect, because its two requests are the same turn.

The verdict is cached, never the flip: `explore()` still runs per request and still derives
from the turn key, so exploration is untouched. A turn with no key is not cached — every
keyless request would otherwise collide on the empty string. The cache is bounded at 64
turns, and the log line is unchanged because `scripts/report.py` matches its prefix.

## What was learned

**The unit of a measurement is a finding in its own right.** Counting log lines said 4,647;
the number that means anything is 399, and the ratio between them was the whole discovery.
A per-request cost looks small and is paid eleven times.

**A threshold nobody can validate should not be moved.** The honest output of phase E is a
distribution, a reason it cannot settle the question, and the two things that would: an
outcome ledger with rows in it, or a labelled sample of turns.

## What is owed

- Labels. Either `record_outcome` starts being called on checkable work, or a sample of
  turns gets labelled by hand — which needs the turn text, and the only place that still
  holds it is the operator's own session store.
- `make check` counts the pre-filter tool set, and `make report` has nothing to report;
  both are instruments reporting on an empty room.
