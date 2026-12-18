# Why `default` is not a safe place to put content either

`default` runs the local model, so it looks safe, and for the model itself it is. Its
**side jobs** are not: `title_generation` is pinned to `openrouter/ibm-granite-4.0-h-micro`
and `compression` to `openrouter/deepseek-v4.1-flash`, because running them on the local
model would evict the orchestrator's KV cache from llama.cpp's single slot.

So mail content that reaches a `default` session goes to OpenRouter the first time that
conversation compacts. No tool call, no delegation, nothing in the transcript to notice.
Those pins have a real reason and are not being removed; the answer is that content does
not go there in the first place.
