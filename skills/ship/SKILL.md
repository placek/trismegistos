---
name: ship
description: "Use when running a feature end to end through the other skills: grill, spec, tickets, red tests, implement, verify, report. Resumable."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Ship

Numbered steps; `method` holds the defaults.

- `feature` (optional): a slug, the feature's folder name in `docs/issues/`, or one line that describes the work.
- "Ship log": the `## Ship` section at the end of `docs/issues/<slug>/spec.md` (template: G8). To tick a stage is to set its box there to `[x]`.
- "Gate": show the stage's result to the user, then wait for a yes or a correction. At most 5 corrections at one Gate, then STOP.
- "Ruling": a decision you take without the user, written in the Ship log: `Ruling: <what> - <why> - <cost if wrong>`.
- "Stop condition": one of four. (1) An irreversible or destructive operation. (2) An action on a secret or on personal data (`security`). (3) A side effect outside the repository (a merge, a push, a publish), or a hand-off to `claudius` or `heavy`: each card asks the user once, because it spends a subscription or money. (4) A plan so broken that every path forward is a guess.
- "Acceptance test": a test at the highest seam that states what the software must do for a person. It starts red and does not specify the shape of the code.
- "Check": the project's `check` target (`setup`); without one, its typecheck, lint, test suite and build.

| Stage | Steps | Ends when |
|---|---|---|
| vision | G1-G4 | the user confirms the shared understanding (Gate) |
| plan | G5-G8 | the user approves the tickets (Gate) |
| acceptance | G9-G12 | the Acceptance tests are red and the user approves them (Gate) |
| implement | R1-R6 | every ticket is `Status: done` |
| verify | R7-R10 | the Check is green and every criterion is walked |
| document | R11 | the docs are in their homes, committed as `docs:` |
| report | R12 | a change summary for whoever asked is committed |
| finish | R13-R14 | the user's choice (merge, pull request, or neither) is done |

Read the stage's file when you enter it: [`GATES.md`](GATES.md) holds G, [`THE-RUN.md`](THE-RUN.md) holds R. G1 sizes the request before anything else: a spike ends there, a small change skips the spec, and work too big for one epic goes to `wayfinder`.

### S1. Find the slug and the stage
1. If `feature` is missing, ask the user for one line that describes the work.
2. If `docs/issues/<feature>/` exists, `feature` is the slug.
3. Otherwise, derive the slug from the line: lower-case words joined by hyphens.
4. Take the first unticked stage of the Ship log. With no Ship log, take vision.
5. Tell the user: "Resuming `<slug>` at `<stage>`, `<n>` of `<m>` tickets done."
- MUST NOT run a ticked stage again, its grilling included.
- MUST NOT skip a Gate because the answer seems obvious.
- Post: your last message names the slug and the stage.
- Next: vision → G1.
- Next: every stage is ticked → DONE.

### S2. Enter the branch
1. Load `branching` (`skill_view`). It binds each commit, up to the merge.
2. Check out the `Branch:` of the Ship log. Without one, pin the base and cut `feature/<slug>`.
- Post: `git branch --show-current` prints `feature/<slug>`.
- Next: the first step of the stage.

From here to DONE:
- MUST NOT implement on `main` or `master`.
- MUST NOT ask the user outside a Gate. Where a skill says to ask or confirm (`tdd` its seams, `diagnose` its hypotheses), take its recommended option and log a Ruling.
- MUST have the user's yes before an action under Stop condition 1, 2 or 3. On a no, and under 4: STOP. Anything else is a Ruling.
- MUST NOT merge, push or publish before the user chooses it in R13.
- MUST NOT fix a bug or refactor beyond the tickets, except the cleanup in R9. Anything else is a new ticket or a `refactor` session.

## STOP
Leave the Ship log as it is. A later `ship` run resumes at S1.

## DONE
Report: the slug, the branch, the number of commits, the Check result, the path of the report. End with two lists, both complete:
- **Rulings I made**: each Ruling in the Ship log, with its cost if wrong.
- **Left for later**: deferred review findings, follow-up ideas, remaining smells.

## Credits

The stage shape, gates, rulings, the four stops, resume-from-ledger, and the finish menu are adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT): `brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`, `finishing-a-development-branch`. The stages themselves are this repo's skills.
