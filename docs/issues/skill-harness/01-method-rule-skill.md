# 01: The method rule skill

Status: done
Type: enhancement
Blocked by: none

## Where it stands now

Skill selection lives in `profile/config.yaml` as `coding_instructions` strings: one
sentence per pipeline entry point, one listing six rule skills against the act that
triggers them, one on handover and reporting, one on delegation. Hermes rewrites that
file on its own (`hermes model`, `hermes plugins enable`), and the rewrite replaces the
symlink into this checkout with a regular file, so a rule kept there silently stops
tracking the repo.

## What to build

A rule skill whose concern is skill selection itself, pinned into every session.

- `skills/method/SKILL.md`, tagged `rule`, at most 2560 bytes, holding: the three shapes
  with who starts each; the *act -> rule* index covering all twelve rule skills (an act,
  not a path: "planning tasks", "documenting processes, work, state"); procedures start
  themselves and may still ask inside the run; orchestrators need a yes, one yes covers
  the announced tree, a resumed run asks once with where it stands; what goes through the
  gate (an orchestrator, an irreversible or destructive operation, a side effect outside
  the repo, an escalation) against what stays a question; and a short "not this" list.
- `skills.auto_load` lists `verify`, `delegate`, `method`.
- The skill-selection sentences leave `coding_instructions`, which keeps one line naming
  `method` as their home. Operational sentences that are not about choosing a skill
  (graft, read-before-patch, minimal diffs, unattended rulings, the delegate mechanics)
  stay.
- Rows in both indexes: `skills/README.md` rule table and the root README skill index.

## Acceptance criteria

- [x] `skills/method/SKILL.md` exists, `name: method`, tagged `rule`, at most 2560 bytes
- [x] its index names every rule skill in `skills/README.md`'s rule table
- [x] `profile/config.yaml` lists the three auto_load skills and carries one pointer line
      instead of the selection sentences
- [x] no rule stated in `method` is also stated in `coding_instructions`
- [x] `make test` passes

## Out of scope

- The gate itself (ticket 04) and the tags it reads (ticket 02).
- Trimming any other skill's text (tickets 06 and 07).
