---
type: log
status: done
updated: 2026-12-28
---

# 2026-12-28 — what the MTP head costs, and four instrument failures on the way

D8, decided, in the same window as D5. The question upstream left open: the `-mtp` files are
`"evaluated": false` with `"development_kld": null`, and its README says "MTP decoding speed
and quality have not been separately evaluated."

## Perplexity: the two files are the same model

Four arms, one variable (the GGUF), same corpus, KV at q4_0 as deployed:

| context | `IQ3_S-mtp` | plain `IQ3_S` |
|---|---|---|
| 16,384 | 5.4231 ± 0.05910 | 5.4231 ± 0.05910 |
| 512 | 8.9251 ± 0.23854 | 8.9251 ± 0.23854 |

Not "within the noise" — **identical to four decimals at both contexts, and identical chunk
by chunk** (16k: 5.7894 / 5.9846 / 5.7909 / 5.6294 / 5.5965 in both arms). Forty-five chunks,
no divergence anywhere.

That is not a sensitivity result, it is a structural one: both files carry the same quantised
base weights, and the `-mtp` file's fifteen extra `nextn` tensors take no part in predicting
the next token. Two consequences:

- **Upstream's KLD of 0.051265 for the plain `IQ3_S` applies to the `-mtp` file as well**, for
  the base path. The manifest's `"evaluated": false` is an administrative gap, not an unknown.
- The head cannot cost prediction quality in ordinary decoding, because it is not in it. Its
  whole price is the 0.35 GB it adds to the file.

**Ruling: `-mtp` stays**, now for a reason rather than by inheritance.

A KL-divergence run was dropped deliberately: between two models whose logits are identical,
KLD is zero by construction, and measuring a tautology is not worth a window.

## Decoding: switching MTP on changes the output, deterministically

Perplexity never touches the speculative path, so the other half was tested directly: the
same prompt at `temperature 0`, `seed 42`, comparing the **whole token stream** (reasoning
plus answer) with `--spec-type draft-mtp` and without.

```
MTP      finish=stop  reasoning=663  content=1789
no MTP   finish=stop  reasoning=662  content=1765     → DIFFERENT
```

The streams agree for about eight lines of reasoning and then diverge on a word ("a clear
explanation and examples" against "a brief explanation and example").

**The control that makes that readable**: the same arm run twice is **byte-identical**
(663/1789 both times). So the rig is deterministic within a configuration, and the
difference is attributable to the configuration rather than to run-to-run noise.

**What it still does not separate.** Turning MTP on changes two things at once: the
verification logic, and the batching the GPU does — draft tokens are verified as a batch,
and a batched matmul is not bitwise identical to a sequential one. At `temperature 0` a last
mantissa bit is enough to flip an argmax between two near-tied tokens. So "MTP alters the
distribution" and "MTP alters the rounding" both predict exactly this result, and this test
cannot tell them apart. The experiment that would — replaying the MTP stream's prefixes
through the non-MTP server and checking each accepted token against the target's own choice —
was not run, because its answer cannot change the ruling: the head stays either way, the
stack samples at temperature 1.0 where exact reproduction is not expected, and `make quality`
shows the model performing with MTP on.

## Four instrument failures, one cause

This experiment got the wrong answer four times before it got a right one, and the cause was
the same each time: **the channel that says the instrument is broken was being discarded.**

1. `llama cli` was invoked with `-no-cnv`, which this build does not have. The process died
   on the unknown flag, and `2>/dev/null` hid it. Both arms returned nothing.
2. The replacement read only `content` from the response, so an error body printed as an
   empty string.
3. `max_tokens: 120` was consumed entirely by reasoning — `finish_reason: length`,
   `content: ""`, the whole answer in `reasoning_content`. The *third* time a cap below the
   reasoning budget faked a failure in this campaign.
4. With both arms empty, `diff` reported **"IDENTICAL output"** on two one-byte files. A
   vacuous pass, reported as agreement, and only caught because the byte count was printed
   beside it.

The determinism control came last, after the interesting-looking result, when it should have
come first. The rule exists; following it only when a number looks exciting is the same as
not having it.

## What is owed

- The token-by-token replay, if anyone wants MTP's verification proven rather than assumed.
- An `--expect-nonempty` habit in these one-off harnesses: every one of the four failures
  would have been caught by refusing to compare empty output.
