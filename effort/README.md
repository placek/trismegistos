# Spike: Swift 1.5 Qwen3.8-27B, with Laya picking the reasoning effort

**Throwaway.** This branch exists to test the claims below on this machine. It has no
tests beyond `verify.sh`, and keeping any of it is a separate decision.

Qwen replaces Laguna S 2.1 as the one GPU model, as both planner and worker. The `coder`
rung is not used, and Claude Code, the routing ladder and `route()` are untouched and
unexercised — nothing here has to be undone to go back.

## The claims, and what is already known about them

Verified against upstream before running anything (2026-10-20):

| Claim | Status |
|---|---|
| `IQ3_S` with MTP is 12.12 GB | **Confirmed.** `Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S-mtp.gguf`; the plain file is 11.77 GB, so the MTP head costs 0.35 GB |
| Reasoning effort defaults to xhigh | **Confirmed.** `low`, `medium`, `xhigh` only; xhigh is the default |
| Effort is a usable per-task dial | **Not as shipped.** Nothing in Hermes can set it; hence `server.py` |
| Skip the vision projector | **Nothing to skip.** The base model is multimodal, but this GGUF repo ships no mmproj, so it is text-only already |
| Largest context ~110K at q8_0 | **Tight, not impossible.** 11,559 + 3,653 = 15,211 MiB of 16,303, leaving 1,092 MiB — and only with the display off this card. Worth measuring, but q4_0 is where to start |
| ~128K at q4_0 | **Confirmed on paper.** 11,559 + 2,308 = 13,866 MiB, leaving 2,437 MiB |
| Monitor on the iGPU frees 1–2 GB | **Required, and not yet done.** `nvidia-smi` reports `display_active: Enabled` on this card today. `fit-target = 1024` assumes it has moved |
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

## Running it

```bash
# 1. The model, under $MODELS (default /srv/data/models).
#    Both files: the A/B against the evaluated variant is the point.
huggingface-cli download ukisai/Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF \
    Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S-mtp.gguf Swift-1.5-Qwen3.8-27B-GSQ-RCO-IQ3_S.gguf \
    --local-dir "$MODELS"

# 2. Check the pinned llama.cpp takes the preset's flags BEFORE restarting anything:
#    an unsupported flag is a server that will not start.
effort/verify.sh flags

# 3. Move the display to the integrated GPU, then bring the stack up.
make install && make enable

# 4. The shim. Fixed levels need nothing but Python:
EFFORT=medium python effort/server.py          # or xhigh, for the A/B

#    EFFORT=auto asks Laya, and needs its deps:
python3 -m venv effort/.venv && effort/.venv/bin/pip install laya==0.4.12
EFFORT=auto effort/.venv/bin/python effort/server.py

# 5. Point Hermes at the shim — the one manual edit, reverted by putting 8088 back:
#      profile/config.yaml: model.base_url -> http://127.0.0.1:8090/v1
#    Hermes has no model to talk to while the shim is down, so start it first.

# 6. Measure.
effort/verify.sh
```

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

## Open questions this spike does not answer

- **Sampling.** `temperature`/`top-p`/`top-k` in the preset are Poolside's numbers for
  Laguna, carried over unverified. Find Qwen's recommendation for this model before
  reading anything into a quality result.
- **Whether a 27B at IQ3_S is good enough to be the orchestrator.** Ticket 09 chose
  Laguna S deliberately, "for results over speed". This spike measures speed and fit;
  it does not measure whether the planning and gate-keeping still hold up.
- **What asking Laya on every turn costs.** 193–464 ms on CPU, preloaded, in front of
  every orchestrator turn. The CPU is free now that the model is dense, but the latency
  is still on the critical path.

## Sources

- [Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF](https://huggingface.co/ukisai/Swift-1.5-Qwen3.8-27B-GSQ-RCO-GGUF) — the manifest, KLD table and MTP note
- [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) — `config.json`, for the KV arithmetic
- [reasoning effort vs reasoning budget](https://prismix.dev/news/f4146afe4fbf)
- [qwen38-thinking-levels](https://github.com/soster/qwen38-thinking-levels) — the level names and the minimal/high/max trap
- [qwen38-mtp](https://github.com/sudoingX/qwen38-mtp) — `--spec-type draft-mtp`
