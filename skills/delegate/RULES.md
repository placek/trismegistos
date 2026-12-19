# Standing rules for any delegation

- **Never run `claude` from the terminal.** `escalate` and `claude_task` are the only
  paths, and not for neatness: they strip the ten environment variables that would otherwise
  put the run on metered API billing instead of the subscription, scope the shell they hand
  over, record the limit lockout, allow one run at a time, and write the decision to a log.
  A hand-rolled `claude` call does none of that and spends the quota invisibly.
- **A child that hits a usage limit resolves to you.** The configured fallback chain points
  back at the local model, so the turn continues rather than dying — which means a limit and
  a genuine failure look alike from here. Read what came back: a child that stopped at a
  limit leaves the work part-done and says so, and finishing it inline is your job, not a
  reason to retry the brief.
- Escalation is never yours to take. You propose; the user decides. A hand-off is theirs to
  start too: `claude_task` answers an ask, it is not a move you make for them.
- `escalation_mode` set to `local` turns the whole rung off — `escalate` refuses before
  Laya is even asked, and `claude_task` refuses too. Check `escalation_status()` if you are
  unsure where the session stands.
- When the work mixes mechanical changes (renames, index entries, placeholder masking) with
  meaning-level ones (rewriting a claim, choosing between alternatives), scope the ticket to
  the mechanical half and put the meaning-level findings in Out of scope as *report, not
  apply*. The receiver has no owner to ask, so it must not guess intent: the findings come
  back as a report and you decide, or the user does.
- Never delegate `/ship`, an unscoped "make it work", or the decision that something is
  done. Delegation does not transfer responsibility — for either receiver: you write the
  ticket, you read the diff, you run the tests.
- On a turn started by a delegation result, the approval policy can block `execute_code`
  and heredoc scripts. Put the acceptance check in a file and run it; do not retry the
  inline form.
- Keep the outer loop. You hold the plan, the tickets and the gates; a receiver executes a
  bounded slice.
- One child at a time is not a preference. The model serves a single slot, so a second
  child queues and evicts the first one's KV cache.
- An **escalated** run has about six minutes and a scoped shell, because the call waits on
  it inside Hermes' tool deadline. A ticket that cannot be finished in that is a ticket that
  needs cutting smaller, not a bigger budget. A **handed-off** run (`claude_task`) is not
  waited on and gets hours — that is the difference between the two doors, and the reason
  the long one is the user's to open.
