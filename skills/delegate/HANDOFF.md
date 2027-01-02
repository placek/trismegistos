# The hand-off the user asks for

Reached from `SKILL.md` S1, when the user asked for Claude Code without a card. The terms
and DONE of `SKILL.md` apply here, and so does [`RULES.md`](RULES.md).

- "Run": one call of `claude_task(brief, workdir, ticket?, max_turns?)`: Claude Code on the
  Max subscription, natively on this machine, in the background.

### H1. Start the Run
- Pre: S1 Post is true, and the user asked for the Run. A Failure never starts a Run.
1. Keep the user's own words in the Brief; do not paraphrase them.
2. State the real work in the Brief. Hidden behind "do the thing", it makes the user's yes meaningless.
3. If a ticket exists, pass it as `ticket`; do not inline it.
4. Check that `workdir` is under `escalate.workdir_roots`. If the list is not in context, find it:
   - In the sandbox, run `mount` and find the mount that holds the checkout.
   - On the host, read the plugin's `settings.py`, or the `escalate.yaml` beside the profile config.
5. Call `claude_task(brief=<the Brief>, workdir=<the checkout>)`.
- MUST NOT guess `workdir`: a guessed path only burns a refusal.
- Post: the call returned a run id.
- Next: the reply is `in_flight`, `uncollected`, `locked_out`, `refused` or `off` → H3.

### H2. Follow the Run
1. When the user next writes or asks, call `claude_status(run)`, once for each message.
- MUST NOT call `claude_status` in a loop, or as a way of waiting.
- MUST NOT write to that checkout while the Run goes. Nothing else may write there.
- Post: `claude_status` reported the outcome of the Run.
- Next: the user asked to stop the Run → H4.
- Next: the Run still goes → H2, at the user's next message. `background_timeout_s` ends the loop.
- Next: Post is true, also with `subtype: timeout` → S4 in `SKILL.md`. The Run counts as a card of
  `claudius`; in S4.4, commit by name what it left uncommitted.

### H3. Answer the refusal
1. Do what the row says.
- Post: the user knows which refusal came back.
- Next: the target in the row.

| Reply | What it means | What to do | Next |
|---|---|---|---|
| `in_flight` | A run is already going, in this session or another. | Tell the user which run goes. | STOP: wait for that run |
| `uncollected` | A previous run finished and nobody read its outcome. | Call `claude_status` and report that outcome. | H1, the first time; then STOP |
| `locked_out` | Claude Code is rate-limited. | Tell the user the reset time from the reply. | S2 in `SKILL.md`, for `heavy`: its card asks the user |
| `refused` | The user said no at the gate, or the gate could not reach a human. Nothing launched, no quota spent. | MUST NOT ask twice. | DONE with the work inline, or STOP to hand it back |
| `off` | The plugin is disabled in `escalate.yaml`. | Say so. | STOP |

### H4. Stop the Run
- Pre: the user asked to stop the Run. MUST NOT call `claude_stop` otherwise.
1. Call `claude_stop(run)`. It kills the Run and its children.
2. Run `git status`, then `git diff`, in the checkout, before anything else.
3. Tell the user what state the Run left the tree in.
- Post: the user knows the state of the tree.
- Next: Post is true → DONE: report the stop and the state of the tree.

## Facts

- **The Brief is the whole task.** The receiver has none of this conversation and may have
  no ticket, so the Brief carries what a ticket would: what must be true afterwards, where,
  and the exact command that proves it. It reads a named `ticket` from its own cwd.
- **The gate prompt** shows the opening of the Brief, the directory and the
  uncommitted-change count. That is what the user consents to.
- **From the sandbox, `settings.py` is not on disk.** Your terminal is a container; the
  plugin and its settings live on the host. A checkout under a host-partition mount
  (`mount` shows `/srv/data/projects` as rw ext4) has the same path on both sides, so it is
  a valid `workdir` as it is.
- `escalate.yaml` is read only if it exists.
- A bare checkout is a valid `workdir`, even when the task is read-only and has no ticket.
- `claude_status(run)` gives the turns taken, the tool the Run is in, and how long it has
  gone. Once the Run is over, the same call collects the outcome and reports it.
- Two writers in one tree turn a half-applied change into an unreadable one.
- What a stopped Run changed stays in the tree uncommitted.
- A Run past `background_timeout_s` (two hours by default) is killed by the next
  `claude_status`, and reported with `subtype: timeout`. Nothing else watches it.
