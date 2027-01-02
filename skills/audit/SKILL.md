---
name: audit
description: "Use when auditing a branch, PR, or a review-since-X ask: the diff on standards, spec, security."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Audit

Three-axis review of the diff between `HEAD` and a fixed point the user supplies:

- **Standards**: does the code conform to this repo's documented coding standards?
- **Spec**: does the code faithfully implement the originating issue / spec?
- **Security**: does the diff add an attack surface, and are the dependencies it ships safe? Run by loading `threats` (`skill_view`) over the same diff, plus the dependency audit in [`DEPENDENCIES.md`](DEPENDENCIES.md), after the other two passes return.

The axes run as **separate passes in sequence**, each from its own brief, none reading
another's findings. A diff too big for this context sends each pass as a card through
`delegate`. "Sub-agent" below means a pass.

## When the head branch is not fetchable

No network, or a CI-only branch: do not guess at its contents. Work what is local and ask
for a bundle — the five moves are [`UNFETCHABLE.md`](UNFETCHABLE.md).

## Process

### 1. Pin the fixed point

The user's fixed point (SHA, branch, tag, `HEAD~5`) is it; if none was given, ask.

Capture the diff command once: `git diff <fixed-point>...HEAD` (three-dot, against the merge-base), and the commits via `git log <fixed-point>..HEAD --oneline`. Confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty, so a bad ref fails here, not inside a pass.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. A path the user passed as an argument.
2. `docs/issues/` files referenced in the commit messages or touched by the diff (a `spec.md` and its numbered tickets).
3. A spec under `docs/issues/<feature-slug>/` (or `docs/`, `specs/`) matching the branch name or feature.
4. If nothing is found, ask the user where the spec is. If they say there isn't one, the **Spec** sub-agent will skip and report "no spec available".

### 3. Identify the standards sources

Anything in the repo that documents how code should be written, such as `CODING_STANDARDS.md` or `CONTRIBUTING.md`, and the rule skills that apply to the diff: `branching` (commit shape, staging), `docs`, `issues`, `setup`, `security`, `sources`. A breach of a rule skill is a documented-standard violation and can be a hard finding.

The Standards axis always also carries the **smell baseline**: twelve Fowler code smells (*what it is* -> *how to fix*) in [`SMELLS.md`](SMELLS.md), applied even when a repo documents nothing. Load it: step 4 pastes it into the Standards sub-agent's prompt. Two rules bind it:

- **The repo overrides.** Where a documented repo standard endorses what the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. Skip anything tooling enforces.

### 4. Spawn both sub-agents, in sequence

**Standards sub-agent prompt** should include:

- The full diff command and commit list.
- The list of standards-source files you found in step 3, **plus the smell baseline from step 3** pasted in full (the sub-agent has no other access to it).
- The brief: "Report, per file/hunk where relevant, (a) every place the diff violates a documented standard: cite the standard (file + the rule); and (b) any baseline smell you spot: name it and quote the hunk. Documented-standard breaches can be hard; baseline smells are judgement calls. Skip anything tooling enforces. Under 400 words."

**Spec sub-agent prompt** should include:

- The diff command and commit list.
- The path or fetched contents of the spec.
- The brief: "Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in the diff that wasn't asked for (scope creep); (c) requirements that look implemented but where the implementation looks wrong. Quote the spec line for each finding. Under 400 words."

If the spec is missing, skip the Spec sub-agent and note this in the final report.

### 5. Run the security pass

Load `threats` (`skill_view`) and walk its four axes over the same diff. The fourth,
dependencies, is the full audit in [`DEPENDENCIES.md`](DEPENDENCIES.md): scanners over every
lockfile and pin, each finding and each new dependency cross-checked against reputable
advisory sources (OSV, GitHub Advisory Database, NVD, CISA KEV, EPSS) read through
`web_research` under `sources`. Report what **this diff introduces** apart from what was
**already there**. A scanner or lookup that could not run is reported as not run, never as
clean. This pass reads neither of the other reports.

### 6. Aggregate

Present the three reports under `## Standards`, `## Spec` and `## Security` headings, verbatim or lightly cleaned. Do **not** merge or rerank findings: a change can pass one axis and fail another, and separate reports stop one axis masking another.

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any), never a single winner across axes.
