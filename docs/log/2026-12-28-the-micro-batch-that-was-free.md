---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — the micro-batch that was free, and a threshold written too precisely

The last unclaimed speed lever. Prefill was measured at 12.0 s for 16.7k tokens when the
prompt cost was first taken; this asks whether a bigger micro-batch moves it.

## The rig

`timings.prompt_ms` for a ~16.6k-token prompt, three fixed slices of this repo's prose, a
**different slice per run** — a repeated identical prompt reports `prompt_n=4` and measures
the cache rather than the GPU. The slices are a fixed length in *characters*, so their token
counts differ (16,667 / 16,611 / 17,787) and the comparable figure is **ms per token**, not
raw milliseconds. Every arm grinds the same three slices, so the comparison is paired.

| arm | ms/token, median | VRAM used |
|---|---|---|
| default (512) | 0.660 | 15,151 MiB |
| **1024 (adopted)** | **0.605** | **15,143 MiB** |
| 2048 | 0.577 | 15,275 MiB |
| default, re-measured last | 0.692 | 15,151 MiB |

2048 < 1024 < 512 on **all three slices against both baselines** — a monotone, consistently
signed result rather than a coin landing one way.

## The threshold was written more precisely than the instrument can read

Pre-registered: adopt a larger micro-batch at **≥10%** of the median prefill and ≥1 GiB of
VRAM free. Then the drift control — the default arm re-measured last — came back at 0.692
against the first baseline's 0.660. **The baseline moved 4.8% during the sweep**, so 2048's
gain is 12.6% against the first measurement and 16.6% against the last, and 1024's is 9.8%
or 14.4% depending on which one it is compared to. A 10% line cannot be resolved better than
about ±5 points by this rig, which the rule did not anticipate.

## What is unambiguous, and the ruling

The VRAM. 1024 uses 8 MiB *less* than the default, which is nothing; 2048 uses 124 MiB more.
So **1024 buys roughly a tenth of the prefill for no memory at all**, and 2048 buys perhaps
four points more for 124 MiB — on a card with about 1.15 GB free whose non-KV footprint is
already known to grow ~526 MiB under sustained use. By that measured figure the ≥1 GiB rule
fails for *every* arm including the current one, which is the clearest sign the rule should
have been written about the delta rather than the absolute.

**1024 is adopted**, on the half of the evidence that is not ambiguous: it is free. 2048 is
left on the table, and the preset says why rather than leaving the next person to re-measure
it.

`make check`: every preset key accepted — which is also what proves `ubatch-size` is a key
this build takes — slot context 131072, VRAM 1,490 MiB free, all checks passed.

## What was learned

**A threshold can be too precise for its instrument.** Pre-registering ≥10% was right in
spirit and unreadable in practice, because nothing had measured this rig's drift first. The
n-max sweep found a 3.5 tok/s drift on an unchanged configuration five days ago and the
lesson did not transfer: the control belongs in the design, not in the postscript.

**When the headline number is ambiguous, rule on the one that is not.** Both VRAM figures
are solid and they decide the question between 1024 and 2048 without needing the percentage
resolved at all.
