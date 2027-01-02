# conflicts: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | See the current state of the merge/rebase. | action | strict step | S1.1 |
| I2 | 12 | Check git history. | action | strict step | S1.3 |
| I3 | 12 | Check the conflicting files. | action | strict step | S1.2, Definitions "Conflicted file" |
| I4 | 14 | Find the primary sources for each conflict. | action | strict step | S2 |
| I5 | 14 | Understand deeply why each change was made, and what the original intent was. | judgment | strict step | S2.3, Definitions "Intent" |
| I6 | 14 | Read the commit messages. | action | strict step | S2.1 |
| I7 | 14 | Check the PRs. | action | strict step | S2.2 |
| I8 | 14 | Check original issues/tickets. | action | strict step | S2.2 |
| I9 | 16 | Resolve each hunk. | action | strict step | S3 |
| I10 | 16 | Preserve both intents where possible. | judgment | strict step | S3.1 |
| I11 | 16 | Where incompatible, pick the one matching the merge's stated goal. | condition | strict step | S3.2, Parameters `goal`, Definitions "Incompatible" |
| I12 | 16 | Note the trade-off. | action | strict step | S3.3, S5.2, DONE |
| I13 | 16 | Do not invent new behaviour. | constraint | strict step | S3 Constraints |
| I14 | 16 | Always resolve; never `--abort`. | constraint | strict step (enforcement candidate) | S3 Constraints, STOP 2 |
| I15 | 18 | Run the project's automated checks: the `check` target (`setup`). | action | strict step | S4.1, Definitions "Check" |
| I16 | 18 | Without one: the typecheck, then tests, then format. | condition | definition | Definitions "Check" |
| I17 | 18 | Fix anything the merge broke. | action | strict step | S4.2 |
| I18 | 20 | Finish the merge/rebase. | action | strict step | S5 |
| I19 | 20 | Stage the files you resolved by name (`branching`: never `git add -A`). | constraint | strict step (enforcement candidate) | S5.1, S5 Constraints |
| I20 | 20 | Commit. | action | strict step | S5.3 |
| I21 | 20 | If rebasing, continue the rebase until all commits are rebased. | condition | strict step | S5.4, S5 Next |
| I22 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I23 | implicit | Confirm that no conflict marker is left before the checks run. | action | strict step | S3 Post |

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I14 (`--abort`), I19 (`git add -A`).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I5 | R6: "understand deeply" is not testable | What shows that the intent is understood? | (a) one sentence per side with its commit hash; (b) nothing is written | (a) |
| M2 | I10 | R6: "where possible" | When can both intents not be kept? | (a) when they are incompatible, the case I11 names; (b) a separate test | (a) |
| M3 | I11 | R5: "the merge's stated goal" has no source | Where is the goal stated? | (a) the user's request for this merge or rebase; (b) the ticket or pull request of the incoming branch | (a), as parameter `goal` |
| M4 | I11 | no "otherwise" branch | What if the goal matches neither side? | (a) STOP and ask the user; (b) keep the base side | (a) |
| M5 | I12 | R5: "note" has no place | Where is the trade-off noted? | (a) commit message body and the report; (b) the report only | (a) |
| M6 | I7, I8 | no "otherwise" branch | What if there is no pull request or ticket? | (a) use the commit messages alone; (b) STOP | (a) |
| M7 | I16 | no "otherwise" branch | What if the project has no check of any kind? | (a) continue and say so in the report; (b) STOP | (a) |
| M8 | I17 | R9: a correction loop with no maximum | How many correction rounds? | (a) 3; (b) 1; (c) 5 | (a) |
| M9 | I17 | R5: "the merge broke" has no test | Which failures are the merge's? | (a) failures in code the Operation changed; a failure that also occurs on the commit before it is recorded, not corrected; (b) every failure | (a) |
| M10 | I21 | R9: the rebase loop has no maximum | What bounds the loop? | (a) one pass per commit in the rebase; (b) a fixed number | (a) |
| M11 | I14 | conflict with STOP ("do not try another approach") | What state does STOP leave? | (a) the Operation stays in progress, never aborted; (b) abort on STOP | (a) **repo**: I14 |
| M12 | I13 | R4: "new behaviour" | What counts as new? | (a) behaviour that neither side contains; (b) any line not taken verbatim | (a) |

## Compact pass

Pilot of the compact form. The defaults of `method` are left out: Pre lines that repeat the
Post before them, the loop maximum, the STOP protocol. Step IDs are unchanged.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- a correction outside the conflicted files was not staged
- `git rebase --continue` opened an editor
- a modify/delete conflict leaves no marker
