# The three gated stages

Reached from `ship` at the start of a run (S1 or S2): the vision, plan and acceptance Stages.
Each ends at a Gate. Slug, Stage, Ship log, Tick, Gate, Ruling and Acceptance test are
defined in [`SKILL.md`](SKILL.md). The constraints of S1 hold in every step here, and the
constraints of S2 hold from G5.

## Definitions
- "Size": one of the four rows below.
- "No seam": the project has no integration harness, no test database and no app-level entry point that an end-to-end test can drive.
- "Outside-in TDD" (the double loop): an outer loop of Acceptance tests, written in G10 from the spec, and an inner loop of unit-level red-green for each ticket in R4. Both loops follow `tdd`.

| Size | The request is | Path |
|---|---|---|
| Spike | a feasibility question | G2, and ship ends there |
| Small | a well-scoped change to a flow that already exists (a flag, a small endpoint, a one-file fix) | one ticket, with no spec and no breakdown |
| Feature | everything else | every Stage |
| Too big | several independent subsystems, or more than one session of decisions | `wayfinder` |

## Steps

### G1. Size the request
- Pre: S1 set the Stage to vision.
- Do:
  1. Give the request one Size.
  2. Tell the user the Size, so that the user can correct it.
  3. If the Size is Too big, suggest `wayfinder`. Ship can run one of its resolved slices later.
- Post: Your last message names one Size.
- Next:
  | Result | Go to |
  |---|---|
  | Spike | G2 |
  | Small or Feature | G3 |
  | Too big | STOP |
  | Anything else | STOP |

### G2. Answer the Spike
- Pre: The Size is Spike.
- Do (a loose step):
  - Goal: answer the feasibility question.
  - Criteria: the least work that gives the answer. No code from the Spike stays in the checkout.
  - Output: a progress report that states the finding, written with `report` (`skill_view`) at `docs/issues/<Slug>/report.md`.
- Post: `report.md` states the finding, and `git status --short` lists no other file that the Spike wrote.
- Next: Post is true → DONE. Anything else → STOP.

### G3. Reach a shared understanding
- Pre: The Size is Small or Feature.
- Do:
  1. Load `grill` and `domain` with `skill_view`.
  2. If a question is about a fact, find the answer in the codebase yourself.
  3. If the Size is Feature, grill the user until the frontier is empty (`grill`).
  4. If the Size is Small, grill the user for one round (`grill`).
  5. Write the shared understanding in four lines: what, for whom, done-when, out of scope.
- Constraints: You MUST NOT take a decision for the user in this step. The decisions are the user's.
- Post: Your last message holds the four lines.
- Next: Post is true → G4. Anything else → STOP.

### G4. Hold the vision Gate
- Pre: G3 Post is true.
- Do:
  1. Hold the Gate on the four lines.
- Post: The user confirmed the shared understanding, or corrected it.
- Next:
  | Result | Go to |
  |---|---|
  | The user confirmed | S2, with the Stage set to plan |
  | The user corrected | G3 |
  | Anything else | STOP |

The Tick for vision is written in G8: before G8 there is no Ship log.

### G5. Write the spec
- Pre: S2 sent you here with the Stage set to plan.
- Do:
  1. If the Size is Small, skip sub-steps 2 to 5.
  2. Load `spec` with `skill_view`.
  3. Write the conversation into `docs/issues/<Slug>/spec.md` (`spec`).
  4. Load `security` with `skill_view`.
  5. Write the spec's *Security and data* section: assets, trust boundaries, data classes, top threats, one control for each threat.
- Post: The Size is Small, or `spec.md` has a *Security and data* section.
- Next:
  | Result | Go to |
  |---|---|
  | The Size is Feature and Post is true | G6 |
  | The Size is Small | G7 |
  | Anything else | STOP |

### G6. Cut the tickets and hold the plan Gate
- Pre: `docs/issues/<Slug>/spec.md` exists.
- Do:
  1. Load `tickets` with `skill_view`.
  2. Break the spec into tracer-bullet tickets with `Blocked by:` edges (`tickets`).
  3. Write one ticket for each control in the *Security and data* section.
  4. Hold the Gate: the quiz that `tickets` runs on the breakdown is this Gate.
- Post: The user approved the breakdown, and each ticket is a file in `docs/issues/<Slug>/`.
- Next: Post is true → G8. Anything else → STOP.

### G7. Write the single ticket
- Pre: The Size is Small.
- Do:
  1. Load `tickets` with `skill_view`.
  2. Write one ticket by hand from the `tickets` template, in `docs/issues/<Slug>/`.
  3. Hold the Gate on that ticket. Do not run the `tickets` quiz.
- Post: The user approved the ticket.
- Next: Post is true → G8. Anything else → STOP.

### G8. Record the plan
- Pre: The user approved the tickets in G6 or G7.
- Do:
  1. If `spec.md` does not exist, create it with a title and a `Status:` line (`issues`).
  2. Append the template below to `spec.md`, with the branch of S2 in the `Branch:` line.
  3. Tick vision.
  4. Tick plan.
  5. Write the ticket count beside the Tick for plan.
  6. Commit `docs/issues/` on the branch (`branching`).
- Post: The Ship log has `[x] plan`, and `git status --short docs/issues` prints nothing.
- Next: Post is true → G9. Anything else → STOP.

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

### G9. Pick the seam
- Pre: The Ship log has `[x] plan`.
- Do:
  1. Load `tdd` with `skill_view`. Its seam vocabulary and its test rules bind G9 to G12.
  2. Take the seam that the spec's Testing Decisions name.
  3. If the spec names none, pick the highest seam available and log a Ruling (`tdd`).
  4. If the project has No seam, write a ticket that builds the seam, first on the frontier (`issues`).
- Constraints: You MUST NOT write unit tests and call them Acceptance tests.
- Post: One seam is named: the HTTP or CLI surface, the application service, or the UI flow.
- Next: Post is true → G10. Anything else → STOP.

### G10. Write the Acceptance tests
- Pre: G9 Post is true.
- Do:
  1. Write one failing Acceptance test for each user story in the spec.
  2. If a story covers more than one ticket, write one test for each ticket instead.
  3. If there is no spec with user stories (Small), write one test for the ticket.
  4. Assert in each test an outcome that the story's actor can observe, in the domain's vocabulary.
  5. Take each expected value from the spec.
- Constraints:
  - You MUST NOT derive an expected value from the code.
  - You MUST NOT mock anything except a system boundary.
- Post: Each user story, or each ticket, has an Acceptance test.
- Next: Post is true → G11. Anything else → STOP.

### G11. Run the Acceptance tests red
- Pre: G10 Post is true.
- Do:
  1. Run the Acceptance tests.
  2. If a test passes, or fails for another reason than the missing behaviour (a typo), correct the test.
  3. If you corrected a test, run the Acceptance tests again.
  4. Write under `## Tests` in each ticket file which tests cover that ticket.
- Constraints: You MUST NOT do sub-step 3 more than 3 times.
- Post: Every Acceptance test fails because the behaviour is missing, and every ticket file has a `## Tests` section.
- Next: Post is true → G12. Anything else → STOP.

### G12. Hold the acceptance Gate
- Pre: G11 Post is true.
- Do:
  1. Hold the Gate on the list of Acceptance tests and the red run.
  2. If the user confirmed that these are the right outcomes, Tick acceptance.
- Post: The user confirmed the outcomes, or changed them.
- Next:
  | Result | Go to |
  |---|---|
  | The user confirmed, and the Ship log has `[x] acceptance` | R1 in [`THE-RUN.md`](THE-RUN.md) |
  | The user changed an outcome | G10 |
  | Anything else | STOP |

After this Gate, each change to an Acceptance test follows Hardening in [`THE-RUN.md`](THE-RUN.md).
