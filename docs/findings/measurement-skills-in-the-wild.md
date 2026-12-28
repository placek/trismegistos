---
title: What published agent skills say about measuring before deciding
type: finding
status: confirmed
updated: 2026-12-23
tags: [skills, measurement, evals, sources]
---

# What published agent skills say about measuring before deciding

Searched before writing `skills/measure`, to take the rules from what people running
these harnesses already found rather than from first principles. Four claims below were
read at the source; the rest were seen only in search summaries and are marked as such,
because a summary is not a reading (`sources`).

## Read at the source

- **Pre-register the parameters, then verify the instrument before reading the result.**
  A published experiment-design skill states its contract as: start from an observed
  problem and a falsifiable mechanism *"not a preferred variant"*; *"predefine population,
  assignment, exposure, primary metric, practical threshold, guardrails, sample method,
  duration, and decision rule"*; *"verify implementation and instrumentation before
  interpreting results"*; report uncertainty, deviations and data-quality problems. Its
  named prohibitions are repeated peeking until the favoured result wins, treating
  significance as mechanistic proof, and assuming business value without evidence.
  — [skillsdirectory.com/skills/mtent-experiment-design](https://www.skillsdirectory.com/skills/mtent-experiment-design)
- **Layered grading, and controls that can fail.** A skill-benchmarking harness describes
  its method as *"deterministic checks first, then LLM-as-judge"*, an *"isolated sandbox
  per session — clean state, no shared artifacts"*, *"multiple runs to account for
  non-determinism"*, *"negative control tasks to detect false positives"* and transcript
  analysis for behavioural signals. It does not publish the number of runs or its
  thresholds.
  — [skills.sh/workersio/skills/skill-benchmark](https://www.skills.sh/workersio/skills/skill-benchmark)
- **The gate is a paired run plus a no-regression clause.** Cortex gates every proposed
  skill or rule on measurement and prunes what fails: it *"keeps it only if repeated runs
  with and without it show a net gain and no task made noticeably worse."* That one
  sentence is both rule 3 (paired arms, the current state always an arm) and rule 5 (a
  guardrail beside the target metric) of `measure`.
  — [arxiv.org/abs/2610.14216](https://arxiv.org/abs/2610.14216)

## Seen in search summaries only, not read

Recorded as leads, not as evidence. Each would need fetching before being cited for
anything load-bearing.

- *SkillsBench* (arXiv 2602.12670) reportedly measures detailed, focused skills at
  **+18.8 pp** and exhaustive ones at **−2.9 pp** — if it holds, it is an argument for
  this repo's 6144-byte body cap rather than against it.
- *SkillTester* (arXiv 2603.28815) reportedly defines a skill's utility *relative to
  matched no-skill execution*, which is the same paired-baseline shape as Cortex.
- Three more published skills cover the same ground from the data-science side
  (`data-scientist` in borghei/Claude-Skills, `experiment-designer` on skill.design, an
  `a-b-testing` skill in a registry). None was opened.

## What this changed

`skills/measure` carries eight rules, of which three are lifted almost directly from the
sources above (pre-registration, instrument audit with a negative control, the net-gain
plus no-regression ruling) and the rest from this repo's own experience — notably
"measure the old side by running the old code", which `verify` already owned, and the
stale-tuning trap that `llama/presets.ini` walked into when the sampler moved under a
measured `spec-draft-n-max`.

The skill is one file in `skills/measure/`, symlinked into the operator's Claude Code
harness at `~/.claude/skills/measure` the way `skills/docs` already is — one home, two
readers, no copy to drift.
