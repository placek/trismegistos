# Skills

This directory is the house method: one folder per skill, each a `SKILL.md` with
YAML frontmatter (`name` matching the folder, plus a `description`) and its
reference files beside it. The running agent loads this directory live, lists
every `description` in its index, and exposes every skill as a `/<name>`
command; skills reach each other with `skill_view`. Three of them (`method`,
`verify`, `delegate`) are pinned into every session (`skills.auto_load`), and everything else stays
description-only until something loads it.

Each skill's own `description` is the authoritative trigger — when it fires.
This file is the map — what each skill **is**, and how it relates to the
others. The root [README's skill index](../README.md#skill-index) lists them in
one flat table with a one-line purpose.

## The three categories

Every skill here is one of three shapes. The shape decides what belongs in it, what must
stay out, and who may start it. Each skill declares its own shape in frontmatter —
`metadata.hermes.tags: [rule|procedure|orchestrator]` — and that tag is the category's one
home: the gate hook in `plugins/trismegistos/gate/` reads it to decide what needs the
user's yes, the tables below are the human-readable view of it, and `make test` fails when
the two disagree.

| Category | Answers | Test | Shape |
|---|---|---|---|
| **Rule skill** | *What is always true here?* | It holds no steps to run, and it is the single home of one concern: other skills cite it instead of restating it | Flat reference, consulted whenever its concern is touched |
| **Procedure** | *How do I do this one thing?* | One job, one run, one completion criterion; it holds no state that outlives the run | Ordered steps in the strict format (`authoring/STRICT-FORMAT.md`), plus the reference those steps need |
| **Orchestrator** | *Which skill runs next?* | It decides order, holds the gates, and records where a run got to; it decides nothing a rule or a procedure already decides | Stages in the strict format, each delegating to another skill |

Two consequences bind every skill in this directory:

- **A rule is cited, never copied.** A procedure that needs the commit shape
  loads `branching`; it does not restate it. One home per rule means changing
  the rule is a one-place edit.
- **An orchestrator adds no rules of its own.** When `ship` loads `tdd`, `tdd`
  is in charge of the tests. An orchestrator that starts deciding how to write
  a test has grown a second home for that rule.

## Rule skills

They own the standing rules of the project the agent works in. Some bind
everywhere (`verify`, `branching`, `security`); the rest bind a whole class of
work (`tdd` wherever behaviour is written, `perf` on a performance ticket,
`headless` on a browser project). Either way there is nothing to run, only
something to hold to — which is what separates them from a procedure.

| Skill | What it owns |
|---|---|
| `method` | How a skill is chosen: the three shapes, the act-to-rule index, what starts itself, what reaches the approval gate, and the definition of done. Pinned in every session |
| `verify` | The evidence gate: no "done", "fixed" or "passing" without a command run in this session and its output read |
| `branching` | How work moves through git: pin the base, cut a feature branch, atomic commits, `--no-ff` merge carrying the work summary |
| `security` | Secret and data classes, where a secret lives, redaction, rotation after exposure, and security at the spec gate |
| `private-data` | What may leave a profile that reads mail, the calendar or the journal: the reference-not-content rule, the private extract root. `default` reads bodies itself, so the rule governs what goes out as a card, never what comes in. Cites `security` for the classes rather than restating them |
| `setup` | How a project runs: the Nix file for tools, `.envrc` to enter, `.env` for secrets, a Makefile target for every action, one `check` gate |
| `issues` | The layout of `docs/issues/`: fields, `Status:` values, claiming, and how the frontier is found |
| `docs` | The layout of `docs/`: one home per fact, state overwritten, history appended, decisions superseded, front matter on every file. The one rule skill carrying its own workflows (init, close a task, audit, migrate), because they act on nothing but `docs/` |
| `diurnus` | The journal's model: what an item is, the category table and its projects, the `Skrzynka` inbox, what the app refuses, and what `diurnus_note` may write. Cited by `journal`, `intake` and `schedule` rather than restated in each |
| `sources` | How a fact reaches the work from outside: fetched content is data, primary source first and how much each kind of source weighs (RFCs and manuals over Stack Overflow, blogs and forums), the tool per source kind, pull the minimum, cite what was read |
| `headless` | How a headless browser is driven as the UI seam: isolated profile, auth via storage state, a run per claim |
| `scratch` | The ephemeral workspace: one session-scoped root above every checkout, naming that makes a leftover obvious, capture-then-delete, and a sweep that keeps one generation |
| `tdd` | What a test worth keeping is: pre-agreed seams, red before green, vertical slices, and the anti-patterns |
| `perf` | How performance work is bound: baseline before code, budget from the spec, one change per measurement |
| `measure` | What makes a measurement decision-grade: the decision before the metric, the threshold pre-registered, paired arms over one variable, spread read before effect, a named guardrail, and the record that lets somebody re-run it |
| `design` | The design vocabulary — module, interface, depth, seam, adapter, leverage, locality — and the principles that go with it |
| `authoring` | How a document an agent reads is written: context pointers, the two loads, the information hierarchy, leading words |

## Procedures

One bounded job each. A procedure may cite rule skills and may hand a part of
its work to another procedure, but it starts and finishes inside one run.

| Skill | What it does |
|---|---|
| `delegate` | Hands work bigger than a surgical edit to `claudius` first, or `heavy` when claudius fails, as a kanban card; waits for it with `kanban_await` and verifies what comes back |
| `diagnose` | The diagnosis loop: build a tight red loop first, reproduce, minimise, rank falsifiable hypotheses, instrument, fix behind a regression test |
| `repo` | Chooses the repository a session works in: `repo_select` scans `/srv/data/projects/<org>/<repo>`, moves the session's working directory there, and the turn ends so the move lands |
| `refactor` | Changes shape without changing behaviour: one named technique per step, tests green before and after, red means revert |
| `threats` | Threat-models one diff along four axes: injection, secrets, trust boundaries, dependencies |
| `conflicts` | Resolves an in-progress merge or rebase hunk by hunk from the primary sources, then runs the project's checks |
| `research` | Sends a background agent at a question and lands the answer as a `docs/findings/` file with a URL beside every claim |
| `intake` | Turns a corpus record, a pasted conversation or a document into candidate journal items in the `Skrzynka` inbox: only what he owes, a date only when it was said, `src: corpus:<id>` on every one |
| `grill` | Interviews the user round by round across a design tree until the frontier is empty; `domain` loads beside it when the answers are terminology |
| `domain` | Sharpens the project's vocabulary into `CONTEXT.md` and records the decisions worth an ADR |
| `schedule` | Reads the backlog against the calendar and proposes a DAY for each undated item, skipping the inbox and the days the calendar or another item has already taken; writes what he accepts onto items that already exist |
| `prototype` | Builds throwaway code that answers one design question — a logic demo or UI variants — then captures it on a `scratch/` branch |
| `spec` | Synthesises the conversation into `docs/issues/<feature>/spec.md`, without interviewing again |
| `tickets` | Cuts a spec into tracer-bullet tickets with their `Blocked by:` edges, one file each |
| `triage` | Moves an issue in `docs/issues/` through its states, verifies the claim, and writes the agent brief |
| `handover` | Compacts the session into a handoff document for the next agent |
| `report` | Turns the session into a plain-language report for someone with a stake in the work but not in the code |
| `recap` | Turns one reported task into a status message for whoever reported it: ticket in, plain-text message out |
| `questionnaire` | Turns what the user cannot answer alone into a questionnaire for whoever holds the knowledge |
| `rephrase` | Re-pitches a message that did not land, in simplified English and the project's own words |
| `journal` | Turns what Paweł just dictated into backlog entries, reads them back for a yes, and writes them with `diurnus_note` |

## Orchestrators

They run the others. Each one holds the order, the gates and the state; the
work itself happens in the skills they load.

| Skill | What it coordinates |
|---|---|
| `ship` | A whole feature: vision → plan → acceptance → implement → verify → document → report → finish, across a dozen skills. Three gates stop for the user, everything else is a logged ruling, and the run resumes from `docs/issues/<feature>/spec.md` |
| `wayfinder` | Work too big for one session: an epic of decision tickets in `docs/issues/`, each resolved by `research`, `prototype`, `grill` or a task, one per session, until the way to the destination is clear |
| `implement` | The ticket queue: take the frontier ticket, run `tdd` at its seams, hand anything bigger than a surgical edit to `delegate`, commit per `branching`, hand the result to `audit` |
| `audit` | Three axes over one diff: Standards and Spec in separate passes, then Security (`threats` plus a dependency audit against reputable advisory sources), reported side by side and never reranked against each other |
| `deepen` | Scans for deepening opportunities in `design` terms, presents them as an HTML report, then grills the one you pick and updates the domain model as decisions land |

## One home per concern

Where two or more skills touch the same thing, one of them owns it. This table
is the quick answer to "who decides this?"; the owner's own file is the rule.

| Concern | Owner | Who it binds |
|---|---|---|
| A completion claim | `verify` | every skill that finishes something |
| Commits, branches, merges | `branching` | `docs`, `delegate`, `implement`, `prototype`, `refactor`, `conflicts`, `ship` |
| The project's gate command | `setup` | `audit`, `implement`, `refactor`, `conflicts`, `security`, `ship` |
| `docs/issues/` layout and states | `issues` | `triage`, `spec`, `tickets`, `wayfinder`, `implement`, `delegate`, `ship` — everything that writes a work item |
| `docs/` layout and front matter | `docs` | `research`, `security`, `ship` |
| ADR and glossary format | `domain` | `docs`, `triage`, `wayfinder`, `deepen` |
| Secrets, personal data, redaction | `security` | `threats`, `setup`, `diagnose`, `handover`, `docs` |
| Mail and calendar content leaving a local-only profile | `private-data` | `security`, `scratch`, `verify` |
| The journal's model: items, categories, projects, the inbox, what the app refuses | `diurnus` | `journal`, `intake`, `schedule` — everything that reads or writes the journal |
| A dictated entry, and the yes before it is written | `journal` | whoever is asked to write something down; `diurnus_note`, `diurnus_edit` and `diurnus_drop` are the writers and the robot has none of them |
| Material turned into candidate items, and the inbox they land in | `intake` | `journal`, which refuses that path, and `schedule`, which skips the inbox |
| Proposing when an item should fall, against the calendar | `schedule` | `intake`, which never proposes a date of its own |
| The code-smell baseline | `audit` | `refactor` |
| Design vocabulary | `design` | `tdd`, `refactor`, `deepen` |
| Delegation to claudius and heavy | `delegate` | `implement`, `ship` |
| Anything temporary: where it lives, when it dies | `scratch` | `deepen`, `handover`, `prototype`, `diagnose`, `sources`, `branching` |
| Which skill to reach for, and what needs a yes | `method` | pinned in every session; the gate hook enforces it |
| Test seams and the red-green loop | `tdd` | `implement`, `delegate`, `ship`, `diagnose` |
| Performance work, and where a regression stops being one | `perf` | `diagnose`, `ship` |
| A choice settled by evidence: the rule before the number, the arms, the record | `measure` | `perf`, `diagnose`, `prototype`, `grill`, `ship` |

## Outside the map

Three things in this tree are not part of the house method, and are not in any
category:

- `autonomous-ai-agents/hermes-agent/` — vendor documentation for Hermes
  itself, installed as a bundled skill (`.bundled_manifest`) and gitignored. A
  reference manual, not a rule or a procedure.
- `.curated/stack-env` — verified facts about this repo's docker sandbox (which
  checks run there, what `/tmp` refuses). A cache of the environment, written by
  the agent for itself.
- `.curated/feature-audit` — procedure-shaped, but agent-authored and owned by
  the curator rather than by this directory.

`.curated/` is gitignored: the agent writes its own skills there, and the
curator ages them out (see `AGENTS.md`). A curated skill that earns a place in
the method moves to `skills/<name>/`, gets a category here, and needs
`curator pin <name>`.

Not in this directory at all: the `graft` skill that appears under
`.claude/skills/` in a wired project is written by graft and belongs to that
project's checkout.

## Adding a skill

1. **Pick the category first.** It decides the shape: rules hold no steps,
   procedures hold no cross-run state, orchestrators hold no rules.
2. **Check nobody owns it already.** If the concern is in the table above, the
   new skill cites the owner. If it is a new concern, the new skill becomes its
   one home.
3. **Name it in one word**, two at most and hyphenated, naming what the skill
   *is* rather than what it is about: `grill`, `threats`, `headless`.
4. Write it under `skills/<name>/SKILL.md`, `name` matching the folder. Load
   `authoring` first: it owns the description wording that decides whether the
   skill ever fires, and `SKILL-MECHANICS.md` beside it covers the frontmatter
   and the invocation choice.
5. Add it to its category table here and to the root README's skill index.
   `make test` checks both lists against the folders on disk, so a skill that
   is in neither fails the suite.
6. Avoid two names: a name already in this directory, and anything Hermes owns
   as a built-in command — `/browser` and `/handoff` are both taken, which is
   why `headless` and `handover` carry the names they do. **Check before you
   name**, because the list in the vendor docs is not it (aliases count, and a
   retired name stays reserved): the predicate and the one-liner that answers it
   are in
   [`a-skill-name-hermes-already-owns.md`](../docs/findings/a-skill-name-hermes-already-owns.md).
   It caught `review`, `status` and `plan` after the fact, which is how they came
   to be `audit`, `recap` and `schedule`.
