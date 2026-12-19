# Proposing an escalation

Reached from `delegate` step 4, and only after a check you watched fail. The call, what
it actually does, and the three outcomes.

```
escalate(ticket=<path>, workdir=<the checkout>, failure=<the check output, trimmed to the
         lines that show the failure>, attempt=<one line on what the child did>)
```

`failure` is required. Without it the question degenerates into predicting failure from a
description, which is the thing this replaced.

**What it does, so you do not expect it to just run:** it asks Laya one question about the
failure you observed, then puts the decision to the **user** through the same approval gate
that guards dangerous shell commands. It spends nothing on its own, and you cannot approve
it on the user's behalf — the gate is not something you call.

Three outcomes, one move each:

- **`refused`** — not approved, nothing ran, no quota spent. Go back to step 4 and take one
  of the other two moves. **Do not ask again for the same ticket.** A refusal is an answer.
- **`locked_out`** — a limit is in force until the stated time. Tell the user when it
  resets and stop; calling again before then refuses.
- **`ran`** — read `next`. The report is a claim: run the ticket's acceptance command
  yourself and read `git diff --stat`, exactly as for a child. A stronger model does not
  make its "done" evidence.

If the run reports `limit_hit`, nothing it did counts: park whatever it left, tell the user
when the limit resets, and stop.
