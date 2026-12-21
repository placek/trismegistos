---
type: log
status: in-progress
updated: 2026-12-21
---

# 2026-12-21 — the model that wrote Chinese

The local Qwen drifts into CJK mid-answer (a comment, a string, a word in a Polish sentence)
and the projects it writes break on it. Three layers now stop it.

## What changed

- **A hard ban, in one place.** `scripts/gen_no_cjk.py` reads each GGUF's vocabulary
  (`tokenizer.ggml.tokens`; a `tokenizer.json` works too), decodes every token and bans the
  ones matching `[\u2E80-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF\uFF00-\uFFEF]`, writing
  `biases/<gguf stem>.json` as `{"<id>": -100}`. Tokens with a Polish letter, ASCII and
  typographic punctuation (U+2000-U+206F) are never banned. `effort/server.py` merges the
  table into the `logit_bias` of every `/v1/chat/completions` it forwards (every client
  reaches the model through one of the three shims), keeps a caller's own bias, and reports
  the count as `X-Logit-Bias`. No grammar: tool calls are untouched.
- **A soft floor.** `min-p = 0.05` in `llama/presets.ini` (the reference is 0.0);
  temperature stays at the reference 1.0.
- **One line in the system prompt** of the profiles that run on Qwen (`profile/SOUL.md`,
  `profiles/claudius/SOUL.md`): "Odpowiadaj wyłącznie po polsku lub angielsku. Nie używaj
  znaków chińskich."

## Evidence

- Unit and HTTP tests in `tests/test_no_cjk.py`: generator rules, the shim's merge, an end
  to end request through the shim to a fake llama.cpp.
- The generator on llama.cpp's own Qwen2 vocabulary (`models/ggml-vocab-qwen2.gguf`):
  31,433 of 151,936 tokens banned (31,835 with byte fragments); `ą ść ł ż ę — “ ” … „`
  kept, `。 ， 中文` and U+3000 banned, no kept token matching the pattern.

## Owed

The model this stack serves (`Swift-1.5-Qwen3.8-27B…`) is on alpha, not where this was
written. Its table and the live check are still to run there: `make cjk-bias`, commit
`biases/`, `make restart-model`, `make cjk-check` (20 code + 20 Polish prompts at
temperature 1.0, expected 0 CJK), `make check`. If CJK remains: `make cjk-bias FRAGMENTS=1`.
