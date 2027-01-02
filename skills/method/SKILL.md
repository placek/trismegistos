---
name: method
description: "Use when unsure which skill applies, what starts itself, what needs a yes, and what done means."
metadata:
  author: Paweł Placzyński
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
| choosing between options on evidence | `measure` |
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

## Running numbered steps

A skill with steps `S1`, `S2`, … states only what differs from these defaults:

- **Order.** A step starts when the `Post` of the step before it is true. With no `Next`
  that matches, go to the next step; after the last one, `DONE`.
- **Next.** Check the `Next` lines that carry a condition first; the first match wins. A
  `Next` without one (`Next: S6`) names the step that follows a true `Post`.
- **Otherwise.** `Post` is false and no `Next` matches: `STOP`.
- **Loops.** Repeat a correction or a step at most 3 times for the same item (one commit,
  one ticket, one finding), then `STOP`.
- **STOP.** Report the step, the last command and its output. Try no other approach. Wait
  for the user; unattended, log a `Ruling:` and continue where the standing rules allow it.
- **DONE.** Report the fields the skill names.

## The gate takes yes or no; the conversation takes the rest

Through the gate: starting an orchestrator, an irreversible or destructive operation, a
side effect outside the repo, a hand-off to Claude Code. Anything needing an answer rather than
permission is a question. Prose first, always: what, why, the cost of being wrong.

## Definition of done

"Done" is a claim about all of this at once, and anything unmet makes it "not done, and here
is what is left". Scoping down is the user's call, never a quiet rounding up.

**A change to a repository is done when:**

1. **Acceptance.** Every acceptance criterion of the ticket was checked one by one, by a
   command run in this session (`verify`). No ticket: the user's ask, restated and checked.
2. **The gate is green.** The project's full `check` target (`setup`), not a subset. A
   failure you did not cause is proven against the unmodified base, not assumed.
3. **Tests.** A behaviour change has a test you saw fail and then pass (`tdd`).
4. **Scope.** The diff holds what was asked and nothing else; `git status` shows no stray
   files; anything delegated was reviewed against its brief, not its summary (`delegate`).
5. **Safe.** No secret or personal data in the diff (`security`); touching input, auth,
   paths or dependencies, `threats` was walked, and a non-trivial change went through `audit`.
6. **Documented.** The ticket's `Status:` is set (`issues`); the log, finding, decision or
   state entry the change earns is written, in its own `docs:` commit (`docs`).
7. **Committed.** Atomic commits on a feature branch, nothing left uncommitted, the base
   untouched (`branching`); a merge carries its summary and is verified again afterwards.
8. **Recorded and reported.** A checkable task has its `record_outcome` row; the final
   message says what changed, what proves it, and what is left.

**Other work.** A *docs-only* change: links resolve, front matter is complete, the index
lists it. *Research*: a findings file where every claim carries the source it was read from
(`sources`). *A journal write*: the entries were read back and the user said yes (`journal`).
*A card handed to a receiver*: its report is a claim until you run the acceptance command
yourself. *Live-only checks* (a device, the phone, the running gateway): the ticket is
`implemented`, not `done`, and says which check is owed.

## Not this

- The gate asked an open question: three denials in a session trip a hard stop.
- An orchestrator handed over on a card: a receiver runs one bounded slice.
- Starting `audit` to *show* a diff: showing is `git diff`; `audit` judges a finished diff.
