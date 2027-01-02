# handover: inventory

Source: `SKILL.md` at `pre-migration`. Types: action, condition, constraint, fact, judgment,
noise. Mechanisms (S5): delete, script, enforce, strict step, loose step, reference,
definition.

## S3 and S5. Statements

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 12 | Write a handoff document summarising the current conversation so a fresh agent can continue the work. | judgment | loose step | S2 Goal, S2 criterion 1, Definitions "Document", "Next agent" |
| I2 | 12 | Save it into the scratch root (`scratch`). | action | strict step | S4.1, S4.2, Definitions "Scratch root", "Slug" |
| I3 | 12 | Not the workspace. | constraint | strict step (enforcement candidate) | S4 Constraints, STOP 2, Definitions "Workspace" |
| I4 | 12 | Give the next agent its absolute path. | action | strict step | DONE, S4 Post |
| I5 | 14 | Include a "suggested skills" section in the document. | action | loose step | S2 criterion 4 |
| I6 | 14 | Naming which skills the next agent should load with `skill_view`. | judgment | loose step | S2 criterion 4 |
| I7 | 16 | Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). | constraint | loose step | S2 criterion 3, Definitions "Artifact" |
| I8 | 16 | Reference them by path or URL instead. | action | loose step | S2 criterion 3 |
| I9 | 18 | Redact the document by the `security` skill's Redact rule (`skill_view`). | action | strict step | S3.1, S3.2 |
| I10 | 18 | Secrets and personal data never reach it. | constraint | strict step (enforcement candidate) | S3 Constraints, S3 Post, Definitions "Secret", "Personal data" |
| I11 | 20 | If the user passed arguments, treat them as a description of what the next session will focus on. | condition | parameter | Parameters `focus` |
| I12 | 20 | Tailor the doc accordingly. | judgment | loose step | S2 criterion 2 |
| I13 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I14 | implicit | Load `scratch` to learn where the root is. | action | strict step | S1.1 |
| I15 | implicit | Create the scratch root on first use (`scratch`: `mkdir -p`). | action | strict step | S1.2, S1 Post |
| I16 | implicit | Confirm that the file exists before its path is given. | action | strict step | S4 Post |

No statement is deleted. No script: the two deterministic actions are single commands
(`mkdir -p`, `test -s`) and stay inline.

Enforcement candidates (no hook exists; the constraint stays in the step until one does):
I3 (no write of the Document into the Workspace), I10 (no Secret or Personal data in the
saved file).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I1 | R6: "so a fresh agent can continue the work" is not testable | What must the document state so that the work can continue? | (a) where the work stands and the next action; (b) a fixed list of sections; (c) nothing beyond the rules of lines 14 to 20 | (a) |
| M2 | I4 | conflict with `scratch`: the session-end sweep moves `<root>/<session>/` to `<root>/.last/`, so the path given is stale when a new session reads it | Which path is given? | (a) the path as written, as the original does; (b) the path under `.last/`; (c) both | (a): no behaviour is added. `owner` decides. Source of the conflict: `plugins/trismegistos/gate/sweep.py` |
| M3 | I12 | R6: "tailor accordingly" is not testable | What does the focus change in the document? | (a) the focus is stated first and the content it needs comes first; nothing is dropped; (b) content the focus does not need is dropped | (a) |
| M4 | I11 | no "otherwise" branch | What if the user passed no arguments? | (a) the document covers the whole conversation, with no focus; (b) ask the user for a focus | (a), as parameter `focus` with default none |
| M5 | I2 | R5: the file has no name | What is the file called? | (a) `handover-<slug>.md`, a name not yet in the root; (b) a fixed `handover.md`, overwritten by a second run; (c) no rule | (a): `scratch` ("Naming") wants a leftover that is identifiable without opening it, and (a) overwrites nothing |
| M6 | I2 | R5: "scratch root" has no path in this skill | Which directory is it? | (a) the root that `scratch` defines; (b) a path restated here | (a) **repo**: `skills/scratch/SKILL.md`, "The root" |
| M7 | I3 | R5: "workspace" has no test | What counts as the workspace? | (a) every path inside a git checkout or the session's working directory; (b) the repository root only | (a) **repo**: `skills/scratch/SKILL.md` says the root "sits above every checkout" |
| M8 | I4 | R5: "the next agent" does not exist when the skill ends | Who receives the path? | (a) the final message to the user, who starts the next agent; (b) a kanban card | (a) |
| M9 | I6 | R6: "should load" has no criterion; no "otherwise" branch | Which skills are named, and what if there is none? | (a) each skill the next agent must load for the remaining work; the section says "none" when there is none; (b) every skill this session loaded; (c) leave the section out when it is empty | (a) |
| M10 | I7 | the list in brackets can be closed or a set of examples | Which artifacts count? | (a) the six kinds the text names; (b) every file or URL that holds content of the work | (a) |
| M11 | I8 | "by path or URL": a commit has neither | How is a commit referenced? | (a) by its hash; (b) by a URL only | (a) |
| M12 | I9, I10 | the order of redaction and saving is not stated | When is the document redacted? | (a) before it is saved; (b) after, in the file | (a) **repo**: `skills/security/SKILL.md`, "Redact": "Anything shown, saved or handed on is redacted first" |
| M13 | I10 | no "otherwise" branch | What if the redacted document can no longer serve the next agent? | (a) STOP and ask the user; (b) save it as it is | (a) **repo**: `skills/security/SKILL.md`, "Redact": "say so and ask the user" |
| M14 | I2, I3 | no "otherwise" branch | What if the scratch root cannot be created or written? | (a) STOP, and write nothing into the workspace; (b) fall back to another directory | (a): I3 forbids the workspace, and `scratch` allows no other place |
| M15 | I1, I9 | R4: "handoff document", "the document", "the doc", "it" name one thing | Which term is used? | (a) "Document"; (b) "Handoff" | (a) |
