# Migrating an agentic skill to the strict format

Reached from `authoring` when an existing skill is converted to the strict format
([`STRICT-FORMAT.md`](STRICT-FORMAT.md)). Plan by Paweł Placzyński, 2027-01-02.

## Scope and outcome

This plan converts one existing skill into numbered, testable steps, then releases it only if it performs at least as well as the original. A person or an agent can run it.

**Use it for** skills that describe a process: an ordered set of actions with a checkable result.

**Do not use it for** pure reference skills (facts, style guides) or open-ended creative skills. Step S2 filters these out.

| Parameter | Required | Default | Meaning |
| --- | --- | --- | --- |
| `skill_path` | yes | none | Folder that contains `SKILL.md` |
| `owner` | yes | none | Person who decides what an ambiguous instruction means |
| `runs` | no | 5 | Runs per test case, for each version |
| `max_rework` | no | 3 | Total returns to an earlier step before the migration stops |

The defaults are starting points. Raise `runs` for skills where a failure is expensive.

## Target format

The skeleton, the rules R1 to R10 and the acceptance checklist: [`STRICT-FORMAT.md`](STRICT-FORMAT.md).

## Migration steps

The migration has ten steps. S1 to S5 analyze the old skill, S6 and S7 build the new one, and S8 to S10 check and release it.

```text
S1 baseline → S2 classify → S3 inventory → S4 resolve doubts → S5 assign
→ S6 build scripts → S7 write the skill → S8 check format → S9 compare → S10 release

rework: S8 → S7 (rule violation) · S8 → S4 (the agent had to guess) · S9 → S7 (worse than baseline)
```

In that diagram the three `rework` arrows are the loops. All three loops share one limit, `max_rework`. Any step can also end at STOP: leave the original skill in place, and report the step ID and the reason to `owner`.

### S1. Record the baseline

- **Pre:** `skill_path/SKILL.md` exists and is under version control.
- **Do:**
  1. Tag the current version as `pre-migration`.
  2. Write at least five test cases: three normal, one edge case, one that must fail safely.
  3. Give each case a pass condition that a script or a yes/no question can check.
  4. Run the original skill `runs` times on each case, in a sandbox.
  5. Save the pass count for each case in `migration/baseline.md`.
- **Constraint:** You MUST NOT edit the skill in this step.
- **Post:** `migration/baseline.md` has a pass count for every case.

| Result | Go to |
| --- | --- |
| Post is true | S2 |
| Anything else | STOP |

### S2. Classify the skill

- **Pre:** S1 is complete.
- **Do:** Answer two questions. Does the skill have an ordered sequence of actions? Does it have a checkable result?
- **Post:** Both answers are in `migration/baseline.md`.

| Ordered actions | Checkable result | Go to |
| --- | --- | --- |
| Yes | Yes | S3 |
| Yes | No | Ask `owner` for a result. If there is one, S3. If not, STOP. |
| No | Yes or no | STOP: keep the skill as it is |

### S3. Inventory every instruction

- **Pre:** S2 sent you here.
- **Do:**
  1. Split the skill text into single statements.
  2. Put each statement in `migration/inventory.md` with an ID and its source line.
  3. Give each statement one type: action, condition, constraint, fact, judgment or noise.
  4. Add each implicit action that appears in the S1 runs but not in the text.
- **Constraint:** You MUST NOT reword a statement in this step.
- **Post:** Every non-blank source line maps to at least one inventory ID.

| Result | Go to |
| --- | --- |
| Post is true | S4 |
| Anything else | Repeat S3 once, then STOP |

### S4. Resolve ambiguity

- **Pre:** The inventory is complete.
- **Do:**
  1. Mark each statement that breaks R4, R5 or R6.
  2. Mark each pair of statements that conflict.
  3. Mark each condition that has no “otherwise” branch.
  4. Write one question for each mark, with two or three possible answers.
  5. Send all questions to `owner` in one message.
  6. Record each answer beside its inventory ID.
- **Constraint:** You MUST NOT guess an answer.
- **Post:** No mark is without an answer.

| Result | Go to |
| --- | --- |
| Post is true | S5 |
| Anything else | STOP until `owner` answers |

### S5. Assign a mechanism

- **Pre:** All marks have answers.
- **Do:** Give each inventory ID the first mechanism in this table that matches.
- **Post:** Each inventory ID has exactly one mechanism.

| If the statement is | Mechanism | Destination |
| --- | --- | --- |
| Noise, or something the model does correctly without it | Delete | None; record the reason |
| An action with the same output for the same input | Script | `scripts/` |
| An order or limit that must never be broken | Enforcement outside the prompt | Hook, permission or workflow engine |
| An action that needs the model but has a checkable result | Strict step | `## Steps` |
| A judgment with several valid answers | Loose step: goal, criteria and output format only | `## Steps` |
| A fact used in one branch only | Reference file | `references/` |
| Any other fact | Definition or parameter | `SKILL.md` |

When complete, go to S6.

### S6. Build the scripts

- **Pre:** S5 is complete.
- **Do:**
  1. Write one script for each group of “Script” statements that run together.
  2. Make each script exit with 0 on success and non-zero on failure.
  3. Make each script print one line that states the result.
  4. Test each script with one valid input and one invalid input.
- **Constraint:** A script MUST NOT ask for interactive input.
- **Post:** All script tests pass.

| Result | Go to |
| --- | --- |
| Post is true, or S5 assigned no scripts | S7 |
| Anything else | Correct the script. After three failed corrections, STOP |

### S7. Write the new skill

- **Pre:** S6 is complete.
- **Do:**
  1. Copy the skeleton into `SKILL.md` on a new branch.
  2. Write the parameters and the terms first.
  3. Write one step for each outcome, and put its inventory IDs in `migration/inventory.md`.
  4. Write a Post for each step, and a Pre or a Next only where it differs from the defaults in `method`.
  5. Move branch-only facts to `references/`, and name the file in the step that needs it.
- **Constraints:**
  - You MUST NOT change `name` or `description`. They control when the skill triggers, so a change would distort the comparison in S9.
  - You MUST NOT add behavior that is not in the inventory.
- **Post:** Every inventory ID that was not deleted has a destination in the new files.

| Result | Go to |
| --- | --- |
| Post is true | S8 |
| Anything else | Add the missing IDs and check again. After three failed checks, STOP |

### S8. Check the format

- **Pre:** S7 is complete.
- **Do:**
  1. Check the new skill against R1 to R10 and the acceptance checklist in `STRICT-FORMAT.md`.
  2. Follow every Next table by hand. Confirm that each path ends at DONE or STOP.
  3. Give the skill to a fresh agent session without your notes. Ask it to list each point where it must guess.
- **Post:** There are no rule violations, no dead ends and no guesses.

| Result | Go to |
| --- | --- |
| Post is true | S9 |
| A rule violation or dead end, rework count < `max_rework` | S7 |
| A guess, rework count < `max_rework` | S4 |
| Anything else | STOP |

### S9. Compare with the baseline

- **Pre:** S8 is complete. The model, tools and test cases are the same as in S1.
- **Do:**
  1. Run the new skill `runs` times on each case.
  2. Record the pass count and the sequence of step IDs for each run.
  3. If a case drops by one pass, run both versions on that case `2 × runs` more times. Use the new totals.
- **Post:** `migration/result.md` shows both versions side by side.

| Result | Go to |
| --- | --- |
| No case is worse, and runs of the same case follow the same step path | S10 |
| A case is worse or paths differ, rework count < `max_rework` | S7, and correct only the step where the runs diverge |
| Anything else | STOP: keep the original |

Different paths are acceptable when a Next table sends different results to different steps.

### S10. Release

- **Pre:** S9 sent you here, and `owner` approved the result.
- **Do:**
  1. Merge the branch.
  2. Tag the release as `strict-v1`.
  3. Keep the test cases beside the skill.
- **Post:** The installed skill is `strict-v1`.

When complete, the migration is DONE. Run the S9 comparison again after each change of model or skill.

## Rollout and rollback

Migrate one skill completely before you start a second one, because the first will expose gaps in the rules.

1. **Pilot:** choose a skill that runs often, is short and is safe to fail.
2. **Correct the format:** update the skeleton and rules from what the pilot showed.
3. **High-risk skills:** migrate skills with destructive or external actions next. They gain the most from Post checks and STOP.
4. **The rest:** migrate the others when you next need to change them.

**Roll back** to `pre-migration` if the released skill fails a case that the original passed, or if it stops in a situation that the original handled. Add that situation to the test cases, then start again at S4.

Strict wording reduces variation between runs, but it does not make a model deterministic. Where a broken order or limit is unacceptable, use the enforcement route in S5.

## In this repository

- **This plan spells out every Pre and Next; a skill does not.** A skill leaves out what the
  defaults in `method` cover (`STRICT-FORMAT.md`).
- **Where the files go.** `migration/baseline.md` and `migration/inventory.md` sit in the
  skill's folder: `skills/<name>/migration/`. The test cases stay there after release.
- **`references/`** in S5 and S7 means a reference file beside `SKILL.md`, the layout every
  skill here uses. Scripts go in `skills/<name>/scripts/`.
- **S4 runs as "propose, then review"** (owner's decision, 2027-01-02): for each mark write
  the question, two or three answers and the answer the new skill uses. An answer that a
  file in the repository settles names that file. `owner` corrects the proposals in review.
- **S1 and S9 run on the machine that holds the model.** Where it cannot be reached, write
  the cases and their pass conditions, leave the pass counts empty, and do not release: the
  branch stays a draft until S9 has run against the `pre-migration` tag.
- **S5 "enforcement outside the prompt"** needs a hook that may not exist. Until it does,
  keep the constraint in its step and list the statement as an enforcement candidate in the
  inventory.
