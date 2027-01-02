---
name: ship
description: "Use when running a feature end to end through the other skills: grill, spec, tickets, red tests, implement, verify, report. Resumable."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Ship

Drive one piece of work from a loose idea to a verified, documented, reported change, by running the other skills in order. Ship itself decides nothing about the code; it decides **which skill runs next**, records where you are, and holds the gates.

```
vision  →  plan  →  acceptance  →  implement  →  verify  →  document  →  report  →  finish
 (gate)     (gate)     (gate)
```

Three gates stop for the user: after **vision** (shared understanding), after **plan** (tickets approved), and after **acceptance** (the acceptance tests that frame the work are written and red). From there ship runs to the end without check-ins. Only four things stop it: an irreversible or destructive operation; a security-sensitive action; a side effect outside the repo (a merge, a push, a publish) or a hand-off to `claudius` or `heavy` (each card asks the user once, on purpose: it spends a subscription or money); or a plan so broken that every path forward is a guess. Everything else is a **ruling**: decide, record it in the ship log as `Ruling: <what> - <why> - <cost if wrong>`, keep going.

**Between gates, unattended means ruled, not asked.** Every skill ship loads runs without a user at hand. Where one says to ask or confirm (`tdd` confirming seams, `diagnose` showing its hypotheses), take its recommended option, log a ruling, and continue. The four stops stay stops.

## State and resume

Everything lives in `docs/issues/<feature-slug>/`, next to the `spec.md` and tickets the other skills write. Ship keeps its own section at the bottom of `spec.md`:

```markdown
## Ship

Branch: feature/<slug>

- [x] vision (shared understanding reached)
- [x] plan (4 tickets approved)
- [ ] acceptance
- [ ] implement
- [ ] verify
- [ ] document
- [ ] report
- [ ] finish

Ruling: ...
```

On invocation, resolve the feature slug from the argument (or ask for one line describing the work and derive it). If `docs/issues/<slug>/spec.md` exists, read its `## Ship` section and resume at the first unchecked stage; do not redo checked stages. If it does not exist, start at vision. Announce where you are: "Resuming `invoice-payments` at implement, 2 of 4 tickets done."

Before touching code, load `branching` (`skill_view`) and follow it to the merge: it pins the base, cuts `feature/<slug>`, and sets the shape of the commits. Never implement on `main`/`master`.

## Stages

### The stages, and where their detail lives

| Stage | Ends on | Detail |
|---|---|---|
| 1. Vision | shared understanding, **gate** | [`GATES.md`](GATES.md) |
| 2. Plan | tickets approved, **gate** | [`GATES.md`](GATES.md) |
| 3. Acceptance | acceptance tests written and red, **gate** | [`GATES.md`](GATES.md) |
| 4. Implement | every ticket `Status: done` | [`THE-RUN.md`](THE-RUN.md) |
| 5. Verify | full checks green, every criterion walked | [`THE-RUN.md`](THE-RUN.md) |
| 6. Document | docs routed to their homes, `docs:` committed | [`THE-RUN.md`](THE-RUN.md) |
| 7. Report | a change summary for whoever asked | [`THE-RUN.md`](THE-RUN.md) |
| 8. Finish | the user picks merge, PR, or leave it | [`THE-RUN.md`](THE-RUN.md) |

Load the file for the stage you are entering — `GATES.md` while the user is still shaping
the work, `THE-RUN.md` once stage 3's gate is passed. Size the request in stage 1 before
anything else: a spike ends there, a small change skips the spec, and work too big for one
epic goes to `wayfinder` instead.

## What ship does not do

- It does not re-grill on resume: a checked stage is done.
- It does not skip a gate because the answer seems obvious. Present, then wait.
- It does not merge, push, or publish without the user choosing it in step 8.
- It does not fix bugs or refactor beyond the tickets, except the verify-stage cleanup above. Anything else is a new ticket, or a `refactor` session.

## Credits

The stage shape, gates, rulings, the four stops, resume-from-ledger, and the finish menu are adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT): `brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`, `finishing-a-development-branch`. The stages themselves are this repo's skills.
