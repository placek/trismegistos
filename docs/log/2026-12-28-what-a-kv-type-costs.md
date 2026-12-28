---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — what a KV type costs, measured at the context it matters at

D5, decided. The operator gave a window, the router came off the card, and
`llama perplexity` — which turned out to be in the pinned image all along, beside the
server binary — ran four arms.

## The arms, and why two of them are a control

Pre-registered before the router was stopped. A quantised KV cache loses precision as the
cache fills, so any cost grows with context and should be **invisible** at a short one —
which makes upstream's 512-token protocol a control rather than a measurement here.

| context | q4_0 | q8_0 | gap |
|---|---|---|---|
| 512 tokens (the control) | 8.9251 ± 0.239 | 8.9285 ± 0.239 | 0.0034 |
| **16,384 tokens (the decision)** | **5.4231 ± 0.059** | **5.3995 ± 0.059** | **0.0236** |

The control did what it was predicted to do: at 512 tokens the two KV types are 0.0034
apart, which is nothing, and that gap is this harness's noise floor on this corpus. At
16,384 tokens q8_0 is better by 0.0236 — 0.44%, about seven times the floor, and better in
**5 of 5 chunks**, so the sign is consistent rather than a coin landing one way. (The ±0.059
is the uncertainty of each absolute estimate; the two arms process the identical chunks in
the identical order, so the paired per-chunk comparison is the evidence, the way 8-of-8
pairs were for the logit_bias shape.)

Perplexity at 16k is far below the 512-token figure (5.42 against 8.93), which is the
instrument behaving: more context predicts better.

## The ruling: q4_0 at 128k stays

The pre-registered threshold — a gap larger than the control's — is cleared. The effect is
**real**. It is also **0.44%**, and the guardrail is what decides: q8_0 does not fit at 128k
at all, and with the display on this card its ceiling is about 90k. **Thirty percent of the
context for 0.44% of perplexity is a bad trade**, and the measurement is what makes that
sentence sayable.

Note what the pre-registration bought: had the rule been "adopt whichever perplexity is
lower", q8_0 would have won on a number that is real and worthless.

## The rig, for next time

`make perplexity` with `PPL_CTX`, `PPL_CTK`, `PPL_CTV`, `PPL_MODEL` as the arms; it refuses
while the router holds the card and says which two commands free it. The corpus is this
repo's own prose, regenerated from the tree and stamped with the commit it was built at —
in no training set, and not comparable to upstream's wikitext numbers.

`PPL_CTX` had to be added for this run: the first version of the target hardcoded 512,
which would have measured the protocol rather than the decision. That is the same mistake
as the harness cap in the quality run, caught earlier this time.

## What is owed

- **D8**, the quant question, needs another window: the plain `IQ3_S` is already on disk
  beside the `-mtp` file, and two more arms (plus `--kl-divergence-base` for a true KLD)
  answer whether the MTP head costs prediction quality. Upstream never evaluated those
  files, so it would be the first number anyone has.
- The stack came back on its own terms: slot context 131072, 1,652 MiB of VRAM free,
  `make check` green.
