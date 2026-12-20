---
name: method
description: Which skill to reach for, what starts itself, and what needs the user's yes.
metadata:
  hermes:
    tags: [rule]
---

# Method

Skills in `skills/` are the house method. Each is one of three shapes, and the shape
decides who starts it.

| Shape | Who starts it |
|---|---|
| Rule | nobody: it binds whether or not it is loaded |
| Procedure | you, when the task matches its description |
| Orchestrator | the user, through the approval gate |

## Load the rule before the act it governs

| The act | The rule |
|---|---|
| touching git | `branching` |
| claiming anything done | `verify` |
| a secret, personal data, a leak, a spec's risks | `security` |
| mail or calendar content, and what may leave with it | `private-data` |
| reading from or writing to the journal | `diurnus` |
| a dictated task list, material to mine for tasks, dating the undated | `journal`, `intake`, `schedule` |
| tooling, env vars, secrets files, the Makefile | `setup` |
| planning tasks | `issues` |
| documenting processes, work, state | `docs` |
| reaching a source outside this conversation | `sources` |
| anything temporary: script, extract, harness | `scratch` |
| writing a test | `tdd` |
| a number to hit: latency, memory | `perf` |
| shaping a module or a seam | `design` |
| a rendered page as the seam | `headless` |
| writing a skill, `AGENTS.md`, `CLAUDE.md` | `authoring` |

## Procedures start themselves

A procedure whose description matches the task runs without asking. It may still ask
*inside* the run for what it cannot decide — which seams to test, who a report is for.
That is a question, not a gate.

## Orchestrators need the user's yes

| Reach for | When |
|---|---|
| `ship` | a loose idea to a shipped feature, end to end |
| `wayfinder` | more decisions than one session can hold |
| `implement` | a spec or tickets already exist |
| `audit` | judging a finished diff |
| `deepen` | finding where the architecture fights back |

Say in prose what the orchestrator will do and why, then let the gate ask. One yes covers
the whole tree you announced; a nested orchestrator does not ask again. A resumed run asks
once, with where it stands.

## The gate takes yes or no; the conversation takes the rest

Through the gate: starting an orchestrator, an irreversible or destructive operation, a
side effect outside the repo, a hand-off to Claude Code. Anything needing an answer rather than
permission is a question. Prose first, always: what, why, the cost of being wrong.

## Not this

- An orchestrator started because the task looked big: the gate decides, not the size.
- The gate asked an open question: three denials in a session trip a hard stop.
- An orchestrator handed over on a card: a receiver runs one bounded slice.
- Starting `audit` to *show* a diff: showing is `git diff`; `audit` judges a finished diff.
- "Done" without `verify`.
