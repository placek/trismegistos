# The hand-off the user asks for

Reached from `SKILL.md` S1, when the user asked for Claude Code without a Card. The terms,
STOP and DONE of `SKILL.md` apply here, and so does [`RULES.md`](RULES.md). MUST and
MUST NOT have their RFC 2119 meanings.

## Definitions

- "Run": one call of `claude_task(brief, workdir, ticket?, max_turns?)`. It is Claude Code
  on the Max subscription, natively on this machine, in the background.
- "Refusal": a reply of `in_flight`, `uncollected`, `locked_out`, `refused` or `off`.
- "Workdir roots": the list in `escalate.workdir_roots`.

## Steps

### H1. Start the Run
- Pre: S1 Post is true, and the user asked for the Run. A Failure never starts a Run.
- Do:
  1. Keep the user's own words in the Brief; do not paraphrase them.
  2. If a ticket exists, pass it as `ticket`; do not inline it.
  3. If the Workdir roots are in context, go to sub-step 6.
  4. If you are in the sandbox, run `mount` and find the mount that holds the checkout.
  5. If on the host, read the Workdir roots from the plugin's `settings.py` or the `escalate.yaml` beside the profile config.
  6. Call `claude_task(brief=<the Brief>, workdir=<the checkout>)`.
- Constraints:
  - You MUST NOT guess `workdir`. It must be under the Workdir roots, and a guessed path only burns a refusal.
  - The Brief MUST state the real work. A Brief that hides it behind "do the thing" makes the user's yes meaningless.
- Post: The call returned a run id.
- Next:
  | Result | Go to |
  |---|---|
  | The call returned a run id | H2 |
  | The call returned a Refusal | H3 |
  | Anything else | STOP |

### H2. Follow the Run
- Pre: H1 Post is true.
- Do:
  1. When the user next writes or asks, call `claude_status(run)`.
- Constraints:
  - You MUST NOT call `claude_status` in a loop, or as a way of waiting.
  - You MUST NOT do sub-step 1 more than once for each message of the user.
  - You MUST NOT write to that checkout while the Run goes. Nothing else may write there.
- Post: `claude_status` reported the outcome of the Run.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, also with `subtype: timeout` | S4 in `SKILL.md`. The Run counts as a Card of `claudius`. In S4.4, commit by name what the Run left uncommitted |
  | The user asked to stop the Run | H4 |
  | The Run still goes | H2, at the next message of the user. The loop ends at `background_timeout_s` |
  | Anything else | STOP |

### H3. Answer the Refusal
- Pre: H1 returned a Refusal.
- Do:
  1. If the Refusal is `uncollected`, call `claude_status` and report that earlier outcome.
  2. If the Refusal is `locked_out`, tell the user the reset time from the reply.
  3. If the Refusal is `in_flight`, tell the user which run goes.
- Constraints: After `refused`, you MUST NOT ask twice.
- Post: The user knows which Refusal came back.
- Next:
  | Refusal | Go to |
  |---|---|
  | `uncollected`, the first time | H1 |
  | `locked_out` | DONE: continue locally |
  | `refused` | DONE with the work inline, or STOP to hand the work back |
  | `in_flight` | STOP: wait for that run |
  | Anything else, `off` included | STOP |

| Refusal | What it means |
|---|---|
| `in_flight` | A run is already going, in this session or another. |
| `uncollected` | A previous run finished and nobody read its outcome. |
| `locked_out` | Claude Code is rate-limited. The reply carries the reset time. |
| `refused` | The user said no at the gate, or the gate could not reach a human. Nothing launched, no quota spent. |
| `off` | The plugin is disabled in `escalate.yaml`. |

### H4. Stop the Run
- Pre: The user asked to stop the Run.
- Do:
  1. Call `claude_stop(run)`. It kills the Run and its children.
  2. Run `git status` in the checkout, before anything else.
  3. Run `git diff` in the checkout.
  4. Tell the user what state the Run left the tree in.
- Constraints: You MUST NOT call `claude_stop` unless the user asked for it.
- Post: The user knows the state of the tree.
- Next: Post is true → DONE: report the stop and the state of the tree. Anything else → STOP.

## Facts

- **The Brief is the whole task.** The Receiver has none of this conversation and may have
  no ticket. So the Brief carries what a ticket would: what must be true afterwards, where,
  and the exact command that proves it. A `ticket` is named for the Receiver to read from
  its own cwd.
- **The gate prompt** shows the opening of the Brief, the directory and the
  uncommitted-change count. That is what the user consents to.
- **From the sandbox, `settings.py` is not on disk.** Your terminal is a container; the
  plugin and its settings live on the host. What you can see is the mount. A checkout under
  a host-partition mount (`mount` shows `/srv/data/projects` as rw ext4) has the same path
  on both sides, so it is a valid `workdir` as it is.
- `escalate.yaml` is read only if it exists.
- A bare checkout is a valid `workdir`, even when the task is read-only and has no ticket.
- `claude_status(run)` gives the turns taken, the tool the Run is in, and how long the Run
  has gone. Once the Run is over, the same call collects the outcome and reports it.
- Two writers in one tree turn a half-applied change into an unreadable one.
- What a stopped Run changed stays in the tree uncommitted.
- A Run past `background_timeout_s` (two hours by default) is killed by the next
  `claude_status`, and reported with `subtype: timeout`. Nothing else watches it.
