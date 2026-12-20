# Standing rules for any delegation

- **Never run `claude` from the terminal.** `claude_card` and `claude_task` are the only
  paths, and not for neatness: they strip the ten environment variables that would otherwise
  put the run on metered API billing instead of the subscription, scope the shell they hand
  over, record the limit lockout, allow one run at a time, and write the decision to a log.
  A hand-rolled `claude` call does none of that and spends the quota invisibly.
- **A limit looks like a failure until you read it.** A `claudius` run that hit the
  subscription limit stops part-done and says so. That is the case for handing the brief to
  `heavy`, not for retrying `claudius` before the reset.
- A hand-off is the user's to start: `claude_card` and `claude_task` ask them first, and
  that is not a step you skip or answer for them.
- `escalation_mode` set to `local` turns Claude Code off for the session, and `claude_task`
  refuses. Check `escalation_status()` if you are unsure where the session stands.
- When the work mixes mechanical changes (renames, index entries, placeholder masking) with
  meaning-level ones (rewriting a claim, choosing between alternatives), scope the brief to
  the mechanical half and put the meaning-level findings in Out of scope as *report, not
  apply*. The receiver has no owner to ask, so it must not guess intent: the findings come
  back as a report and you decide, or the user does.
- Never delegate `/ship`, an unscoped "make it work", or the decision that something is
  done. Delegation does not transfer responsibility — for either receiver: you write the
  brief, you read the diff, you run the tests.
- On a turn started by a delegation result, the approval policy can block `execute_code`
  and heredoc scripts. Put the acceptance check in a file and run it; do not retry the
  inline form.
- Keep the outer loop. You hold the plan, the tickets and the gates; a receiver executes a
  bounded slice.
- One Claude Code run at a time: a second `claude_card` or `claude_task` while one is in
  flight is refused (`in_flight`). Wait for it, or send the second brief to `heavy`.
