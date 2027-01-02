# Standing rules for any delegation

- **Never run `claude` from the terminal.** `claude_card` and `claude_task` are the only
  paths: they strip the ten environment variables that would put the run on metered API
  billing, scope the shell, record the limit lockout, allow one run at a time and log the
  decision. A hand-rolled `claude` call does none of that.
- **A limit looks like a failure until you read it.** A `claudius` run that hit the
  subscription limit stops part-done and says so. That is the case for handing the brief to
  `heavy`, not for retrying `claudius` before the reset.
- `claude_status()` says where a run stands, and whether the subscription is locked out.
- When the work mixes mechanical changes (renames, index entries, placeholder masking) with
  meaning-level ones (rewriting a claim, choosing between alternatives), scope the brief to
  the mechanical half and put the meaning-level findings in Out of scope as *report, not
  apply*. The receiver has no owner to ask, so it must not guess intent: the findings come
  back as a report and you decide, or the user does.
- Never delegate `/ship`, an unscoped "make it work", or the decision that something is
  done. Delegation does not transfer responsibility, for either receiver.
- On a turn started by a delegation result, the approval policy can block `execute_code`
  and heredoc scripts. Put the acceptance check in a file and run it; do not retry the
  inline form.
- One Claude Code run at a time: a second `claude_card` or `claude_task` while one is in
  flight is refused (`in_flight`). Wait for it, or send the second brief to `heavy`.
