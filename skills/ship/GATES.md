# The three gated stages

Reached from `ship` S1 or S2: vision, plan and acceptance. [`SKILL.md`](SKILL.md) defines the
terms. The rules of S1 bind every step here; those of S2 bind from G5.

### G1. Size the request
1. Tell the user which size the request has, so that they can correct it.

| Size | The request is | Next |
|---|---|---|
| Spike | a feasibility question | G2; ship ends there |
| Small | a well-scoped change to a flow that already exists (a flag, a small endpoint, a one-file fix) | G3; one ticket, no spec |
| Feature | everything else | G3 |
| Too big | several independent subsystems, or more than one session of decisions | STOP: suggest `wayfinder`; ship one of its resolved slices later |

- Post: your last message names one size.
- Next: the last column of its row.

### G2. Answer the spike
- Goal: answer the feasibility question with the least work that gives the answer.
- Output: a progress report (`report`) that states the finding, at `docs/issues/<slug>/report.md`.
- Post: `git status --short` lists no other file that the spike wrote.
- Next: DONE.

### G3. Reach a shared understanding
1. Load `grill` and `domain` (`skill_view`).
2. Look up each fact in the codebase yourself. MUST NOT take a decision for the user.
3. Grill the user: for a Feature until the frontier is empty, for a Small change one round.
4. Write the shared understanding in four lines: what, for whom, done-when, out of scope.
- Post: your last message holds the four lines.

### G4. Hold the vision Gate
1. Hold the Gate on the four lines. G8 ticks vision: there is no Ship log yet.
- Post: the user confirmed or corrected.
- Next: confirmed → S2, with the stage set to plan.
- Next: corrected → G3.

### G5. Write the spec
1. If the size is Small, skip this step.
2. Load `spec` (`skill_view`) and write the conversation into `docs/issues/<slug>/spec.md`.
3. Load `security` (`skill_view`) for the spec's *Security and data* section.
4. Write there: assets, trust boundaries, data classes, top threats, one control per threat.
- Post: `spec.md` has a *Security and data* section.
- Next: the size is Small → G7.

### G6. Cut the tickets and hold the plan Gate
1. Load `tickets` (`skill_view`) and break the spec into tracer-bullet tickets with `Blocked by:` edges.
2. Include one ticket for each control in *Security and data*.
3. Hold the Gate: it is the quiz that `tickets` runs on the breakdown.
- Post: the user approved the breakdown, and each ticket is a file in `docs/issues/<slug>/`.
- Next: G8.

### G7. Write the single ticket
1. Load `tickets` (`skill_view`) and write one ticket by hand from its template, in `docs/issues/<slug>/`.
2. Hold the Gate on that ticket, without the `tickets` quiz.
- Post: the user approved the ticket.

### G8. Record the plan
1. If there is no `spec.md`, create it with a title and a `Status:` line (`issues`).
2. Append the template below to it, with the branch of S2 and the real ticket count.
3. Commit `docs/issues/<slug>/` on the branch, and nothing of another effort.
- Post: the Ship log has `[x] plan`, and `git status --short docs/issues/<slug>` prints nothing.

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
This is outside-in TDD: an outer loop of Acceptance tests, written now from the spec, and an
inner red-green loop for each ticket in R4. `tdd` binds both.

1. Load `tdd` (`skill_view`) for the seam vocabulary and the test rules.
2. Take the seam that the spec's Testing Decisions name.
3. If they name none, take the highest available and log a Ruling.
4. If an end-to-end test has nothing to drive, make building that seam the first frontier ticket (`issues`). Nothing to drive means: no integration harness, no test database and no app-level entry point.
- MUST NOT write unit tests and call them Acceptance tests.
- Post: one seam is named: the HTTP or CLI surface, the application service, or the UI flow.

### G10. Write the Acceptance tests
1. Write one failing Acceptance test for each user story in the spec.
2. If a story covers several tickets, or there are no stories (Small), write one per ticket.
3. Assert an outcome that the story's actor can observe, in the domain's vocabulary.
4. Take each expected value from the spec, never from the code.
5. Mock only system boundaries.
- Post: each user story, or each ticket, has an Acceptance test.

### G11. Run them red
1. Run the Acceptance tests.
2. Correct a test that passes, or that fails for another reason than the missing behaviour. Run again.
3. Write under `## Tests` in each ticket file which tests cover that ticket.
- Post: every test fails because the behaviour is missing, and every ticket has `## Tests`.

### G12. Hold the acceptance Gate
1. Hold the Gate on the list of tests and the red run: are these the right outcomes?
2. If the user confirms, tick acceptance, and commit the tests and `docs/issues/<slug>/`. They are red on purpose: the one exception to `branching`.
- Post: the Ship log has `[x] acceptance`, and `git status --short` names no Acceptance test.
- Next: the user changed an outcome → G10.
- Next: R1 in [`THE-RUN.md`](THE-RUN.md).
