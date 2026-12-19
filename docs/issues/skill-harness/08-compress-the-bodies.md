# 08: Compress the bodies

Status: done
Type: enhancement
Blocked by: 05, 06

## Where it stands now

`SKILL.md` bodies total about 164 KB, and a `ship` run loads a good fraction of that.
Nine are over 6144 bytes: `docs`, `wayfinder`, `ship`, `authoring`, `diagnose`, `review`,
`delegate`, `refactor`, `tickets`.

## What to build

Every `SKILL.md` at most 6144 bytes, with nothing lost.

- The overflow is **disclosed, not deleted**: it moves into a reference file beside the
  skill, reached by a pointer that names the branch which needs it, so it loads only when
  that branch runs. Templates, audits, migrations, catalogues and worked examples are the
  usual candidates; the steps and the rules that every run needs stay in `SKILL.md`.
- Cut what earns nothing: a rule another skill now owns (cite it instead), an instruction
  the model already follows, a restatement of the environment, a credits section that
  belongs in the reference file.
- `tests/test_stack.py` enforces the cap, with vendor and `.curated/` exempt.

## Acceptance criteria

- [x] every hand-authored `SKILL.md` is at most 6144 bytes
- [x] every section moved out is reachable by a pointer that states when to follow it
- [x] no rule is deleted outright; each is either kept, moved, or replaced by a citation
      of the skill that owns it
- [x] the cap fails `make test` when exceeded
- [x] `make test` passes

## Out of scope

- Reference files: nobody pays for them until a pointer fires, so they carry no cap.

## Comments

174685 -> 136411 bytes across the 35 `SKILL.md` files, every one now under 6144. What moved,
and the branch that reaches it:

| Skill | Disclosed into | Reached when |
|---|---|---|
| `docs` | `SETUP.md`, `FILE-RULES.md` | setting docs up / auditing / migrating; writing or committing any file |
| `wayfinder` | `TICKET-TYPES.md`, `SCOPE.md`, `MODES.md` | creating or claiming a ticket; deciding ticket-vs-fog-vs-out-of-scope; running either mode |
| `ship` | `GATES.md`, `THE-RUN.md` | stages 1-3 (the gated front); stages 4-8 (the unattended run) |
| `authoring` | `STEPS.md`, `REFACTORING.md` | the document has steps; cutting an existing document down |
| `diagnose` | `LOOPS.md`, `AFTER-THE-LOOP.md` | building the loop, or failing to; phases 3-6 |
| `review` | `SMELLS.md`, `UNFETCHABLE.md` | the standards axis (pasted into the sub-agent); an unfetchable head branch |
| `delegate` | `INTERRUPTED.md`, `ESCALATION.md` | a child came back interrupted; a check you watched fail |
| `refactor` | `TECHNIQUES.md` | you have a smell and need the operation |
| `design` | `TESTABILITY.md` | shaping an interface for tests |
| `tickets` | `TEMPLATE.md` | writing the ticket files |

Two splits are by sequence rather than by branch, which is the sharper cut here: `ship`
divides at the last gate (so the post-gate stages are not in view while the user is still
shaping the work), and `diagnose` divides after the loop goes red (phase 1 is the skill,
the rest is mechanical).

Four rules were replaced by a citation rather than moved, since another skill now owns
them: the smell baseline (`refactor` -> `review/SMELLS.md`), the sensitive-data invariant
(`docs` -> `security`), the temp-file policy (five skills -> `scratch`), and the seam
vocabulary (`diagnose` phase 5 -> `tdd`).

Both caps are in `tests/test_stack.py` (`DESCRIPTION_CAP`, `BODY_CAP`), and a third test
walks every sibling pointer to make sure disclosure did not hide a rule behind a typo.
