# 07: Compress the descriptions

Status: done
Type: enhancement
Blocked by: 05, 06

## Where it stands now

Thirty-four descriptions are about 6.0 KB, roughly 1.5k tokens, paid on every turn whether
or not a skill fires. Several carry sentences the body already states, and the longest
(`review`, 473 bytes) is three times the shortest useful one.

## What to build

Every description at most 160 bytes, keeping every distinct trigger branch.

- Lead with the triggering word, keep one trigger per branch, cut identity the body
  carries and the "Use when the user wants to…" scaffolding.
- Where a skill genuinely has more branches than 160 bytes can hold, keep the branches and
  say so in the ticket's comments rather than dropping a trigger silently.
- `tests/test_stack.py` enforces the cap, with vendor and `.curated/` exempt.

## Acceptance criteria

- [x] every hand-authored skill's `description` is at most 160 bytes
- [x] no trigger branch present before is missing after (list the branches per changed
      skill under `## Comments`)
- [x] the cap fails `make test` when exceeded
- [x] `make test` passes

## Out of scope

- Bodies: ticket 08.

## Comments

6054 -> 4481 bytes across 35 descriptions, about 390 tokens off every turn. Seventeen were
over; branch-for-branch, nothing was dropped:

- `review`: branch / PR / work-in-progress / "review since X" kept; the three axis names
  replace the sentence that explained each.
- `refactor`: "refactor", "clean up", "tidy", "simplify", "extract", "this is a mess" are
  one branch written six times — three synonyms carry it, plus the behaviour-preserving ask.
- `delegate`: bigger-than-surgical and the failed-check escalation kept; the "only path to
  the Max quota" line is identity the body already carries.
- `design`: interface / seam / testability kept; "another skill needs the vocabulary" is not
  a user-visible branch, and the term list now does that triggering.
- `headless`, `branching`, `ship`, `setup`, `security`, `perf`, `issues`, `docs`,
  `wayfinder`, `threats`, `prototype`, `tickets`, `research`: scaffolding cut ("Use when the
  user wants to…", restated identity), every trigger kept.

The cap is `DESCRIPTION_CAP` in `tests/test_stack.py`.
