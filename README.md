# trismegistos

A coding agent that lives on one machine, and a supporting assistant for its owner's own
tasks.

It runs on a local model and works with no one watching the screen. You give it a loose idea;
it grills the idea into a spec, cuts the work into small tickets, makes the changes, and only
calls something "done" after it has run the check that proves it works. Every change lands as
a commit you can read the diff of, and every decision, discovery and piece of work gets a
written entry in the repository's documentation.

**Local-first, not local-only.** Everything the agent reads, plans and edits stays on this
machine, and Paweł's mail, calendar and journal never go out. Three things deliberately leave,
because the operator currently holds the subscriptions that pay for them:

- **`claudius`**: Claude Code on a Claude subscription, for work too big for the local model;
- **`heavy`**: Claude through the metered Anthropic API, when `claudius` failed or is locked
  out (needs `ANTHROPIC_API_KEY`);
- **vision**: an image is read by Claude Haiku through the same API, because reading one well
  matters more than keeping it local.

Both Claude hand-offs go through a card, and every card asks **you** first; the local model
proposes and you decide. If those subscriptions change, so does this arrangement.

**The second job.** Beside the code, the agent helps keep hold of the owner's own tasks: it
reads the day (journal, calendar, mail), writes dictated tasks into the journal's backlog,
proposes dates against the calendar, and points a journal line at a project ticket. It is a
supporting role: project work is written out as tickets in `docs/issues/`, the journal keeps
only a pointer, and ticking a task off stays in the journal's own app.

**Surfaces.** The Desktop app is the primary one; Telegram is secondary; the TUI is used
now and then; a robot on the desk (`buddy`) answers out loud, read-only.

## Skills

The hand-authored skills live in `skills/` — the running agent's own
skills (the ones it writes itself land in `skills/.curated/` and are
managed there, not in this table). Each has a `SKILL.md` with a `name`
matching its directory and a `description` that decides when it fires.
[skills/README.md](skills/README.md) holds the categories, the ownership
table, and how to write one. The `authoring` skill covers the description
wording; `SKILL-MECHANICS.md` beside it covers frontmatter.

### Skill index

| skill | what it is |
|---|---|
| `authoring` | writing agent instruction files: skills, `AGENTS.md`, `CLAUDE.md` |
| `branching` | git discipline: pin the base, cut a feature branch, atomic commits, `--no-ff` merge |
| `conflicts` | resolve an in-progress merge or rebase |
| `deepen` | scan a codebase for deepening opportunities and present them |
| `delegate` | hand a bounded slice to `claudius` (first) or `heavy` as a card; wait; verify |
| `design` | deep-module vocabulary: module, interface, depth, seam, leverage |
| `diagnose` | diagnosis loop for hard bugs and performance regressions |
| `diurnus` | the journal's model: items, categories, what the app refuses, what the writer may add |
| `docs` | keep `docs/` navigable: state, decisions, log, findings, runbooks |
| `domain` | build and sharpen the project's domain model; the glossary lives at `CONTEXT.md` |
| `grill` | grill an idea relentlessly into a spec (the `ship` stage) |
| `handover` | compact the current conversation into a handoff document |
| `headless` | drive a headless browser as the project's rendered-page seam |
| `implement` | implement a spec or a set of tickets |
| `intake` | material in, candidate journal items out, into the `Skrzynka` inbox |
| `issues` | how tasks, features and epics are stored in `docs/issues/` |
| `journal` | write a dictated task list into the diurnus backlog, after reading it back |
| `measure` | decide on measured premises: the rule before the number, arms, spread, a guardrail |
| `method` | which skill to reach for, what starts itself, what needs the user's yes |
| `schedule` | propose days for undated backlog items, against the calendar |
| `perf` | performance work: baseline before code, budget from the goal |
| `private-data` | what may leave a profile that reads mail or the calendar |
| `prototype` | build a throwaway prototype to answer one design question |
| `questionnaire` | turn a decision you cannot fully answer into a questionnaire |
| `refactor` | behaviour-preserving restructuring in small test-gated steps |
| `rephrase` | the last message did not land: re-pitch it |
| `report` | turn this session into a report for a named reader |
| `research` | investigate a question against primary sources |
| `audit` | review a finished diff on three axes |
| `repo` | choose the repository a session works in: `/repo acme api` moves its working directory there |
| `scratch` | where temporary scripts, extracts and harnesses live |
| `security` | standing security rules: secrets, personal data, leaks, spec risks |
| `setup` | how a project runs: Nix file, `.envrc`, `.env`, Makefile |
| `ship` | a loose idea to a shipped feature, end to end |
| `sources` | how facts reach the work: web, code graph, API, database |
| `spec` | turn the current conversation into a spec and save it |
| `recap` | recap of one reported task, written back to whoever reported it |
| `tdd` | test-driven development: the failing test first |
| `threats` | threat-model a diff: injection, secrets, trust boundaries |
| `tickets` | break a spec into tracer-bullet tickets |
| `triage` | move `docs/issues/` through its state machine |
| `verify` | evidence before claims: no "done" without a check run this session |
| `wayfinder` | plan work too big for one session as an epic |

## Troubleshooting

Known symptoms and their fixes live in the documentation:
[docs/runbooks/troubleshooting.md](docs/runbooks/troubleshooting.md).

## Documentation

Everything else — how the stack is built, how to install and tune it, what
is in progress, and what the known limits are — lives in the repository
documentation: [docs/INDEX.md](docs/INDEX.md).

## Credits

Built on [Hermes Agent](https://hermes-agent.nousresearch.com) (Nous
Research), [llama.cpp](https://github.com/ggml-org/llama.cpp) and
[Laya](https://huggingface.co/PrunaAI) — all running locally.
