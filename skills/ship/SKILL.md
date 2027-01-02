---
name: ship
description: "Use when running a feature end to end through the other skills: grill, spec, tickets, red tests, implement, verify, report. Resumable."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Ship

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `feature` (optional): a Slug, or one line that describes the work.

## Definitions
- "Slug": the feature's folder name in `docs/issues/`: lower-case words joined by hyphens. The `spec.md` and the tickets that the other skills write are in that folder.
- "Stage": one of the eight rows below, in that order.
- "Ship log": the `## Ship` section at the end of `docs/issues/<Slug>/spec.md`: a `Branch:` line, one box for each Stage, the Ruling lines. Template: G8.
- "Tick": set the Stage's box in the Ship log to `[x]`.
- "Gate": show the Stage's result to the user, then wait. The user approves or corrects. After 5 corrections at one Gate, go to STOP.
- "Ruling": a decision that you take without the user. Write it in the Ship log: `Ruling: <what> - <why> - <cost if wrong>`.
- "Stop condition": one of four. (1) An irreversible or destructive operation. (2) A security-sensitive action: one on a secret or on personal data (`security`). (3) A side effect outside the repository (a merge, a push, a publish), or a hand-off to `claudius` or `heavy`: each card asks the user once, because it spends a subscription or money. (4) A plan so broken that every path forward is a guess.
- "Acceptance test": a test at the highest seam that states what the software must do for a person. It starts red. It does not specify the shape of the code.
- "Check": the project's `check` target (`setup`). Without one: its typecheck, lint, test suite and build commands.

| Stage | Steps | Skills it runs | Ends when |
|---|---|---|---|
| vision | G1-G4 | `grill`, `domain` | the user confirms the shared understanding (Gate) |
| plan | G5-G8 | `spec`, `security`, `tickets` | the user approves the tickets (Gate) |
| acceptance | G9-G12 | `tdd` | the Acceptance tests are written and red, and the user approves them (Gate) |
| implement | R1-R6 | `implement`, `delegate`, `tdd`, `perf`, `diagnose` | every ticket is `Status: done` |
| verify | R7-R10 | `verify`, `refactor`, and the review that `THE-RUN.md` names (it asks for its own yes) | the Check is green and every criterion is walked |
| document | R11 | `domain`, `docs` | the documents are in their homes, committed as `docs:` |
| report | R12 | `report` | a change summary for the person who asked is committed |
| finish | R13-R14 | `branching` | the user's choice (merge, pull request, or neither) is done |

G steps: [`GATES.md`](GATES.md). R steps: [`THE-RUN.md`](THE-RUN.md). Read the file when you enter the Stage. G1 gives the request a size before anything else: a spike ends there, a small change skips the spec, and work too big for one epic goes to `wayfinder`.

## Steps

### S1. Find the Slug and the Stage
- Pre: The user started ship.
- Do:
  1. If `feature` is missing, ask the user for one line that describes the work.
  2. If `docs/issues/<feature>/` exists, use `feature` as the Slug.
  3. If it does not exist, derive the Slug from the line.
  4. If `docs/issues/<Slug>/spec.md` has a Ship log, set the Stage to the first Stage without a Tick.
  5. If there is no Ship log, set the Stage to vision.
  6. Tell the user the position: "Resuming `<Slug>` at `<Stage>`, `<n>` of `<m>` tickets done."
- Constraints (they hold for the whole run):
  - You MUST NOT run a Stage that has a Tick again. This includes the grill of the vision Stage.
  - You MUST NOT skip a Gate because the answer seems obvious. Show the result, then wait.
- Post: Your last message names the Slug and the Stage.
- Next:
  | Result | Go to |
  |---|---|
  | The Stage is vision | G1 |
  | The Stage is a later Stage | S2 |
  | Every Stage has a Tick | DONE |
  | Anything else | STOP |

### S2. Enter the branch
- Pre: The vision Gate is passed: G4 sent you here, or the Ship log has its Tick.
- Do:
  1. Load `branching` with `skill_view`.
  2. If the Ship log has a `Branch:` line, check out that branch.
  3. If there is no `Branch:` line, pin the base and cut `feature/<Slug>` (`branching`).
- Constraints (they hold from here to DONE):
  - You MUST follow `branching` for each commit, up to the merge.
  - You MUST NOT implement on `main` or `master`.
  - Outside a Gate, you MUST NOT ask the user. If a loaded skill says to ask or confirm (`tdd` confirming seams, `diagnose` showing its hypotheses), take its recommended option, log a Ruling and continue.
  - Before an action under Stop condition 1, 2 or 3, you MUST have the user's yes. On a no, and under Stop condition 4, go to STOP. Anything else is a Ruling.
  - You MUST NOT merge, push or publish before the user chooses it in R13.
  - You MUST NOT fix a bug or refactor beyond the tickets, except the cleanup in R9. Anything else is a new ticket or a `refactor` session.
- Post: `git branch --show-current` prints `feature/<Slug>`.
- Next: Post is true → the first step of the Stage. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach. Leave the Ship log as it is.
3. Wait for the user. A later run resumes at S1.

## DONE
Report: the Slug, the branch, the count of commits, the Check result, the path of the report.
End the final message with two lists, both complete:
- **Rulings I made**: each Ruling in the Ship log, with its cost if wrong.
- **Left for later**: deferred review findings, follow-up ideas, remaining smells.

## Credits

The stage shape, gates, rulings, the four stops, resume-from-ledger, and the finish menu are adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT): `brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`, `finishing-a-development-branch`. The stages themselves are this repo's skills.
