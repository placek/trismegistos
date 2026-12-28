# The effort shim: Laya picks the level, Qwen obeys

Hermes' `model.base_url` points at `server.py`, not at llama.cpp, because Qwen3.8 reads
`reasoning_effort` out of `chat_template_kwargs` and nothing in Hermes can put it there.
The shim adds it on the way past; `laya_judge.py` decides what to add.

This file is the evidence behind that setup: which of its claims were measured, which came
from upstream, and which are still assumptions. `make effort-verify` reproduces the
measurements.

## The claims, and what each is worth

Checked against upstream before anything ran (2026-10-20), then measured on the box:

| Claim | Status |
|---|---|
| `IQ3_S` with MTP is 12.12 GB | **Confirmed.** `Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S-mtp.gguf`; the plain file is 11.77 GB, so the MTP head costs 0.35 GB |
| Reasoning effort defaults to xhigh | **Confirmed.** `low`, `medium`, `xhigh` only; xhigh is the default |
| Effort is a usable per-task dial | **Not as shipped.** Nothing in Hermes can set it; hence `server.py` |
| Skip the vision projector | **Nothing to skip.** The base model is multimodal, but this GGUF repo ships no mmproj, so it is text-only already |
| Largest context ~110K at q8_0 | **No.** It clears by 15 MiB once the footprint after sustained use is used instead of the one just after load — not a margin. Max safe q8_0 is ~90k with a display on this card, ~115k without |
| ~128K at q4_0 | **Measured and comfortable.** `n_ctx_slot = 131072` initialised; KV is 2,309 MiB and the whole process 13,232–13,758 MiB of 16,303 |
| Monitor on the iGPU frees ~0.9 GB | **Frees it, but is not required.** The preset loaded with `display_active: Enabled` and the display using about 896 MiB. Moving it buys headroom for q8_0, it is not a precondition |
| The pinned llama.cpp takes the preset's flags | **Confirmed.** `--spec-type` lists `draft-mtp`; `--reasoning-effort`, `--spec-draft-n-max` and `--spec-draft-model` all present |
| `minimal`/`high`/`max` are a trap | **Confirmed from the other side.** llama.cpp's own `--help` advertises all six levels, so it will accept what Qwen's template rejects |
| MTP on | **Needs a flag.** `--spec-type draft-mtp`; llama.cpp loads the `nextn` tensors and ignores them otherwise. Probe the pinned image first — `verify.sh` section 1 |

The two caveats that matter most for reading any quality result:

- **The file named in the preset is the unevaluated one.** In `release-manifest.json`
  every `-mtp` file is `"evaluated": false` with `"development_kld": null`. The plain
  `IQ3_S` has the numbers (KLD 0.051265). Upstream says "MTP decoding speed and quality
  have not been separately evaluated."
- **All upstream KLD was measured at 512 tokens.** Its own README: "these 512-token
  tests do not establish quality at 32K or longer contexts", and "the example context
  setting is not a claim that these quants were evaluated at that length." Nothing
  published supports this quant at 128K.

Also worth knowing: IQ3_S scores *worse* than the ISTA comparison quants on five of
seven domains.

## Measured, 2026-10-20

Run on the box with `make qwen-verify`. The claims that were only arithmetic before:

- **MTP works, and it is the clearest win here.** The log shows
  `common_speculative_init_result: creating MTP draft context`, and across four
  generations **draft acceptance ran 0.784 to 0.838 with mean accepted length 2.57 to
  2.68** — roughly 2.6 tokens per target-model forward pass. Upstream never evaluated
  these files, so this is the first number anyone has for them.
- **Decode is ~28 tok/s** at `spec-draft-n-max = 2`, and effort levels are within
  noise of each other. Effort changes how much the model thinks, not how fast it
  thinks, so that is the expected shape rather than a null result.
- **`spec-draft-n-max = 2` is the measured optimum, and llama.cpp's default of 3 is
  worse here.** Three runs per setting, same prompt, `xhigh`:

  | n-max | median decode | acceptance | mean len | ceiling (n+1) |
  |---|---|---|---|---|
  | **2** | **28.9 tok/s** | 0.78-0.84 | 2.56-2.69 | 85-90% of 3.0 |
  | 3 | 26.5 tok/s | 0.72-0.80 | 3.13-3.38 | 78-84% of 4.0 |
  | 4 | 24.0 tok/s | 0.62-0.72 | 3.48-3.90 | 70-78% of 5.0 |

  Longer accepted runs do not pay for the forward passes thrown away on rejection:
  per-token acceptance decays 0.82 -> 0.76 -> 0.68 as the drafts go deeper. The cause
  is architectural -- this GGUF has one `nextn` block, trained to predict a single
  token ahead, so even drafting 2 applies it recursively past its trained depth. The
  prediction that the 3.0 ceiling was the binding constraint was wrong; the head's
  depth is.
- **The sampler fix was worth about 11%.** Same `n-max 2`: 25.1-26.3 tok/s at
  temperature 0.7 with llama.cpp's default min-p of 0.05, against 27.8-29.3 at
  temperature 1.0 and min-p 0. Three runs each rather than a controlled A/B of the
  sampler alone, so observed rather than attributed -- most likely min-p 0 dropping a
  per-token filter step.
- **Effort does not simply mean "longer".** On one run xhigh finished on its own in
  492 tokens (`finish=stop`) while medium was still going at the 512 cap
  (`finish=length`). The deeper setting produced the shorter complete answer. Worth
  remembering before assuming medium is the cheap option.
- **The effort dial is real.** `xhigh`, `medium` and `low` all return 200 and produce
  visibly different reasoning; `high` and `max` return 500 with the template's own
  words: *"Unexpected reasoning effort high. Supported types are xhigh (default),
  medium, and low."* That is the trap confirmed from both sides — llama.cpp's `--help`
  advertises six levels, the template accepts three.
- **It fits with room to spare.** 13,232 MiB for the orchestrator against a predicted
  13,866, with the display still on the card. KV plus compute buffers came to about
  1,673 MiB where the preset's comment predicted 2,308 of KV alone, so the estimate
  was pessimistic.
- **The KV figure cannot be read from the log.** This image's `srv` log level never
  prints the `KV self size` lines — confirmed by loading the model CPU-only and reading
  the whole output — so the handle on it is a delta. Measured by loading CPU-only at two
  context sizes, where KV is the only thing that changes: **18,472 B/token at q4_0 and
  34,881 at q8_0**, both within 0.2% of
  `2 × 4 KV heads × 256 head_dim × 16 full-attention layers`.
- **The non-KV footprint moves, so budget from the larger.** 10,923 MiB just after load,
  11,449 MiB after sustained generation. Using the larger: with a display on this card
  there is room for ~169k at q4_0 or ~90k at q8_0; with the display on the iGPU, ~217k
  and ~115k. An optimistic figure here does not cost accuracy, it fails a load.

- **The logit_bias shape costs 4.5 s a request, the ban itself costs nothing.** Measured
  2026-12-25 against the router directly, 65,932 entries either way: as a JSON object
  4.40-4.67 s before generation starts, as a list of `[id, bias]` pairs 0.09-0.10 s, with
  an empty bias at 0.05 s. Decoding is unaffected in both, so the cost is the server
  building its table from string keys, once per request. The shim sends pairs since that
  day (`bias_pairs()`); the measured path cost fell to 0.22 s on the auto shim, 0.11 and
  0.08 on the two fixed ones. Re-measure with the subtraction that found it: wall minus
  the server's own `prompt_ms + predicted_ms`
  ([docs/log/2026-12-25-the-shape-of-a-ban.md](../docs/log/2026-12-25-the-shape-of-a-ban.md)).
- **Draft depth is no longer separable on decode rate**, only on acceptance: 0.883 / 0.840
  / 0.733 / 0.635 at depths 1/2/3/4 (2026-12-23), where the end-to-end medians of depths 2,
  3 and 4 sit inside 1.2 tok/s and one unchanged configuration drifted 3.5 between two
  measurements. Depth 1 is clearly slowest at 30.8 against 34.1. Read the acceptance line
  in the router's log, not `bench.py`, when this decision comes up again
  ([docs/log/2026-12-23-phase-a-the-ban-that-costs-a-turn.md](../docs/log/2026-12-23-phase-a-the-ban-that-costs-a-turn.md)).

- **The judge's cold build is 5.6 s and no longer lands in a turn.** It used to: the first
  request after a restart paid 8.4 s of `Router(preload=True)` with the orchestrator
  waiting. `warm_judge()` does it in a thread at startup (auto mode only, never fatal), and
  the first real request is back to 0.16 s outside generation — a number `make check` now
  gates at 1.0 s and `effort/bench.py` prints on every line
  ([docs/log/2026-12-28-three-instruments.md](../docs/log/2026-12-28-three-instruments.md)).

**Auto mode works, and the ordering separates.** Two turns through the shim:

```
effort=medium (P(hard)=0.369 < 0.5)    "Fix the typo recieve -> receive in README.md"
effort=xhigh  (P(hard)=0.589 >= 0.5)   "Refactor the routing plugin so the judge
                                        backend is pluggable across three judges,
                                        migrate the ledger schema, ..."
```

0.22 apart, with the default 0.5 landing between them — on two samples, which is not
a calibration. Collect the logs and set `HARD_THRESHOLD` from where your own turns
actually split. The first request pays about 16 s for the cold `Router(preload=True)`
build on CPU; after that Laya adds well under a second.

What is still not measured: anything about quality. Both bench runs stopped at
`finish=length`, so neither finished its reasoning, and no task has been given to this
model and checked. The 512-token KLD upstream published says nothing about 128k.

## Running it

`make install` builds the venv and the unit; `make enable` starts it. The repo README's
[install](../README.md#install) section is the whole sequence. To drive it by hand instead:

```bash
make ready                      # flags, display, VRAM, model files
systemctl --user stop trismegistos-effort
EFFORT=medium make effort-run    # or xhigh, or low, or auto
make effort-verify               # measure
```

A fixed `EFFORT` needs nothing but the standard library. Only `auto` loads Laya, which is
why `effort/.venv` (torch, ~5.6 GB) is built lazily and gitignored.

## Reading the effort decisions

`EFFORT=auto` logs one line per request:

```
effort=medium (P(hard)=0.118 < 0.5)
effort=xhigh (P(hard)=0.642 >= 0.5)
```

**Do not trust the 0.5.** Laya's absolute probabilities are calibrated in distribution
and not out of it, and "is this coding turn hard" is out of it — upstream's own
`laya/confidence.py` says the checkpoints are over-confident as shipped and that the
calibration does not transfer. Collect a few dozen of those lines, see where the split
actually falls on your turns, and set `HARD_THRESHOLD` there. The relative ordering is
the signal; the absolute number is not.

## Open questions this does not answer

- **Sampling.** `temperature`/`top-p`/`top-k` in the preset belong to the model this
  replaced, carried over unverified. Find Qwen's own recommendation before reading
  anything into a quality result.
- **Whether a 27B at IQ3_S is good enough to be the orchestrator.** The model this
  replaced was chosen deliberately for results over speed. What is measured here is
  speed and fit; nothing measures whether the planning, reviewing and gate-keeping
  still hold up, and there is no longer a stronger rung to catch it when they do not.
- **What asking Laya on every turn costs.** 193–464 ms on CPU, preloaded, in front of
  every orchestrator turn. The CPU is free now that the model is dense, but the latency
  is still on the critical path.

## Sources

- [Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF](https://huggingface.co/ukisai/Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF) — the manifest, KLD table and MTP note
- [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) — `config.json`, for the KV arithmetic
- [reasoning effort vs reasoning budget](https://prismix.dev/news/f4146afe4fbf)
- [qwen38-thinking-levels](https://github.com/soster/qwen38-thinking-levels) — the level names and the minimal/high/max trap
- [qwen38-mtp](https://github.com/sudoingX/qwen38-mtp) — `--spec-type draft-mtp`
