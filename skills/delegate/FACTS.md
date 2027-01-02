# Facts behind the steps

Reached from `SKILL.md`. Each fact sits under the part of `SKILL.md` that uses it. Nothing
here is a step: the steps are in `SKILL.md` and [`HANDOFF.md`](HANDOFF.md).

## Definitions

- `delegate_task` is off in this profile through `agent.disabled_toolsets`.
- `claudius` has its own tools and subagents. It reads the tree, edits, runs the checks and
  commits. That is why it takes work in a repository first.
- `heavy` has the `coding` tools and the operator's signing key.
- `heavy` and `claudius` are the only things here that are not local. That is why Own data
  stays out of a Brief.

## S2. The approval

- `claude_card` asks the user first. The approval travels to the run as a one-time token.
  So you cannot give it yourself, and the worker refuses a card that you write by hand with
  `kanban_create`.
- `heavy_card` asks the user first as well: it spends metered money.
- `heavy_card` is a plugin tool, not `kanban_create`, because `kanban_create` is not in the
  toolsets that every surface keeps.
- A reply of `refused` means the user said no. Do not ask again.

## S3. The wait and the answer

- Hermes abandons any tool call at 420 s. So a long run comes back `done: false` with the
  same id. That is not an error.
- A silent turn that lasts five minutes reads as a hang. That is why you tell the user
  before you block.
- A Card you stop waiting for is marked, and the robot reads its `summary` out loud when it
  closes. So to abandon a wait is a choice with a consequence, not a loss.
- The maximum of 24 calls is two hours of waiting.

The answer comes back in one of two shapes:

| Shape | Where | What it is |
|---|---|---|
| In the Card | `summary` | One or two sentences. Mail-sized results use it, and the robot reads it aloud. |
| In a file | `report` | It names `RAPORT.md` in the Card's workspace, when the Receiver wrote one. A report that you have not opened is not evidence. |

## S4. The check

- `verify` applies in full to every Card.
- Both Receivers cut the branch that the Brief names and commit their own work there, in
  atomic commits (`branching`).
- An unrecorded attempt is itself a finding.

## S5. The parked work

- A branch that the Receiver committed on is the record of the attempt. That is why it
  stays unmerged.
- "Do not loop" is the limit of 3 Cards for one piece of work.
