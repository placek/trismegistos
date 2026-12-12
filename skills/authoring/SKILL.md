---
name: authoring
description: Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md.
metadata:
  hermes:
    tags: [rule]
---

Reference for writing any document an agent consumes: a skill, an `AGENTS.md` / `CLAUDE.md`, a doc reached by a pointer. The packaging differs; the writing does not: the same levers make each one predictable, since the agent takes the same _process_ every run rather than producing the same output.

When the document you're writing is a skill, read [`SKILL-MECHANICS.md`](SKILL-MECHANICS.md) for frontmatter, invocation choice, and router skills.

## Context pointers

A **context pointer** is a reference held in the agent's context that names some out-of-context material and encodes the condition for reaching it. A skill's description is one; a line in `AGENTS.md` naming a doc is the same object. The pointer's _wording_, not its target, decides when the agent reaches the material, and how reliably. A must-have target behind a weakly worded pointer is a variance bug: sharpen the wording first, and inline the material only if sharpening fails.

A pointer does two jobs: state what the material is, and list the **branches** that should trigger reaching it (a branch is a distinct case the document handles, so different runs take different paths through it). Every word of an always-loaded pointer costs on every turn, so it earns even harder pruning than the body:

- **Front-load the leading word**: the pointer is where it does its triggering work.
- **One trigger per branch.** Synonyms that rename a single branch are one branch written twice; collapse them and keep only genuinely distinct branches.
- **Cut identity the body already carries.**

## The two loads

Every document and pointer you add spends one of two budgets:

- **Context load** is the cost of always-loaded material on the agent's window: an `AGENTS.md` line, a skill description, anything sitting in context every turn, spending tokens and attention whether or not it fires.
- **Cognitive load** is the cost on the human: which documents exist and when to reach for each. The human is the index. Not a cost to minimise: it is the price of human agency; spend it where human judgement matters, remove it where it does not.

Material reached only through a pointer escapes context load at the price of the pointer's own line; material with no pointer at all rides entirely on cognitive load.

## Information hierarchy

A document is built from two content types: **steps** (the ordered actions the agent performs) and **reference** (definitions, rules, facts consulted on demand). The two mix freely: all steps (a recipe), all reference (a review's rules, this skill), or both. The core decision is where each piece sits on the **information hierarchy**, a ladder ranked by how immediately the agent needs the material:

1. **In-file step** is the primary tier: what the agent does, in order.
2. **In-file reference** is consulted on demand. Often a legitimately flat peer-set (every rule of a review on one rung), which is a fine arrangement, not a smell.
3. **Disclosed reference** is pushed out into a separate file, reached by a context pointer, loaded only when the pointer fires. Spans a sibling file in the same folder through fully external reference that lives anywhere and any document can point at.

Push too little down and the top bloats; push too much and you hide material the agent actually needs. That tension is the whole decision.

**Progressive disclosure** is the move down the ladder (out of the main file and behind a pointer) so the top stays legible. Not primarily a token optimisation: it is how the hierarchy is protected. Branching is the cleanest disclosure test: inline what every branch needs, and push behind a pointer what only some branches reach. When a document has steps, in-file reference that should be disclosed buries them and turns attending to them into a coin-flip: a variance lever, not just a legibility one.

**Co-location** is the within-file companion: where the ladder decides _how far down_ a piece sits, co-location decides _what sits beside it_ once there. Keep a concept's definition, rules, and caveats under one heading rather than scattered, so reading one part brings its neighbours with it. The test: the document should read like documentation written for the agent. Grouped material reads that way; scattered material does not. (Distinct from duplication: that repeats one meaning in two places; scattering fragments one meaning across many.)

**Sprawl** is the failure mode here: a document simply too long, even when every line is live and unique. Attention thins across the excess, and every extra line is one more to keep relevant. The cure is the ladder: disclose reference behind pointers, and split by branch or sequence so each path carries only what it needs.

## Steps and completion criteria

Every step ends on a **completion criterion**, and two properties make it a lever:
**clarity** (can the agent tell done from not-done? a vague bound invites *premature
completion*) and **demand** (how much it requires, which drives the legwork). Sharpen the
bound before hiding later steps. That, and the two cuts worth splitting a document along:
[`STEPS.md`](STEPS.md).

## Updating an existing agent-instruction file

When the task is a merge into an existing `AGENTS.md` / `CLAUDE.md` rather than a fresh write:

- **Read the current file in full, in this task, immediately before writing.** The write tool refuses to overwrite a file whose last full read is an older turn — and it should: a stale conversation copy silently drops any edits made in the meantime. A prior-turn read does not count; re-read after any intervening change.
- **One file owns each section.** If both `AGENTS.md` and `CLAUDE.md` exist and both carry the same rules, keep one copy and make the other a pointer to it. Two copies of one section drift, and the drift stays invisible until an agent follows the stale copy.
- **Budget the lines before finishing.** An `AGENTS.md` loads every session, so every line spends context: target under ~100 lines total, and trim to the budget as the final step, not as an afterthought.
- **Preserve the user's wording.** Merge in only what is missing or verifiably stale; minimal surgical edits over rewrites, even when the file is below the bar.

## Cutting it down

A **leading word** is a compact concept already in the model's pretraining that the agent
thinks with while running the document (*lesson*, *fog of war*, *tracer bullets*); repeated
as a token it anchors a whole region of behaviour, and it beats steering by **negation**,
which drags the forbidden behaviour into context. Then prune: a **single source of truth**
per meaning, no **cache** of what the environment already says, every line checked for
**relevance**, and **no-ops** hunted sentence by sentence. Both levers in full, with
examples: [`REFACTORING.md`](REFACTORING.md).

