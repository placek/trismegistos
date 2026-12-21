---
type: log
status: done
updated: 2026-12-21
---

# 2026-12-21 — the pin that moved and the tool that did not

An audit of whether every element of the stack is current. `make doctor` was green
end to end, and four of the pins were nonetheless behind upstream.

## What changed

- `Makefile` — `GRAFT_VERSION` 0.30.1 → 0.31.0 (with `sandbox/Dockerfile`'s
  `ARG`, which carries the same pin), `DEFUDDLE_VERSION` 0.19.4 → 0.19.13,
  `LAYA_VERSION` 0.4.12 → 0.6.0, `piper-tts` 1.8.0 → 1.9.2 in `make voices`.
- `Makefile` — `make defuddle` builds `$(DEFUDDLE_STAMP)` instead of
  `$(DEFUDDLE_BIN)`, and both it and `$(EFFORT_STAMP)` sweep their stale stamps.
- Host: graft reinstalled and the sandbox image rebuilt at 0.31.0, defuddle at
  0.19.13, laya 0.6.0 in `effort/.venv`, the three effort units restarted.
- `graft/` rebuilt: 96 files, 1,324 nodes, 2,645 edges, 96 cards.

## What was learned

**A target named after a path with no version in it cannot be bumped.**
`make defuddle` depended on `$(DEFUDDLE_BIN)`, which exists at every version, so
moving `DEFUDDLE_VERSION` left make with nothing to do. graft had the stamp for
exactly this reason and defuddle never got one.

**`check` reported the easy half again.** It asks whether the defuddle binary is
executable, never which version it is — so the drift was invisible in
`make doctor` as well as in make. The graft check does compare
`TRISMEGISTOS_GRAFT_VERSION` against both the host and the sandbox, which is why
graft could not drift the same way.

**The graft cache went two months stale with nothing reporting it.** The markdown
cards were from 2026-10-22: 25 files against 91 tracked `.py` files, naming
`escalate/tool.py` and `escalate/judge.py` after both were deleted and missing
the `repo`, `corpus` and journal-writing code entirely. It is a gitignored local
cache, so no test and no check covers it, and the agent is told to read it before
the source. `graft check` reports it in one line; nothing runs `graft check`.

**Laya was the only bump that could have broken a live path**, since the effort
shim calls it per turn. Checked in a throwaway venv first: `Router(preload=True,
device="cpu")`, `predict(state, questions, model=...)`, the `typed-decisions`
checkpoint and the `noul` answer key all survive 0.6.0, and P(hard) still lands
either side of the 0.5 threshold on real turns (0.383 mechanical, 0.526 a
debugging trace).

## What is not covered

- Hermes (`hermes.rev`, 12-18) and the llama.cpp image (`llama/image.lock`, built
  12-14) are both behind upstream and were deliberately left alone: each has its
  own target with its own check, and moving either restarts the live stack.
- `claude` on this box is 2.1.223 against 2.1.353 upstream. It is not pinned in
  this repo — it comes from the user's nix profile.
- The graft rebuild is structural only. The meaning tier is 0% (1,324 nodes
  pending) because `graft build --deep` needs `GRAFT_API_KEY`, which no local
  provider sets; the cards carry signatures and line spans, no prose.
- Nothing yet reports a stale graft cache. The check that would catch the next
  two-month drift does not exist.
