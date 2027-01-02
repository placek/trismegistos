# Standing rules for any delegation

You keep the plan and the gates; a Receiver types the code. These rules bind every step of
`SKILL.md` and [`HANDOFF.md`](HANDOFF.md). The steps in brackets are where a rule applies
first.

- **[S0] You MUST NOT delegate `/ship`, an unscoped "make it work", or the decision that
  something is done.** Delegation does not transfer responsibility, for either Receiver.
- **[S1] If the work mixes changes that need no judgment with changes of meaning, scope
  the Brief to the first kind.** Changes that need no judgment: renames, index entries,
  placeholder masking. Changes of meaning: rewriting a claim, choosing between
  alternatives. Put the changes of meaning in the Brief's `Constraints:` field as *report,
  not apply*. The Receiver has no owner to ask, so it MUST NOT guess intent: the findings
  come back as a report, and you decide, or the user does.
- **[S2, H1] You MUST NOT run `claude` from the terminal.** `claude_card` and `claude_task`
  are the only paths. They strip the ten environment variables that would put the run on
  metered API billing, scope the shell, record the limit lockout, allow one run at a time
  and log the decision. A hand-rolled `claude` call does none of that.
- **[S2, H1] One Claude Code run at a time.** A second `claude_card` or `claude_task` while
  one is in flight is refused (`in_flight`). Wait for it, or send the second Brief to
  `heavy`.
- **[S2, H2]** `claude_status()` says where a run stands, and whether the subscription is
  locked out.
- **[S4] On a turn started by a delegation result, the approval policy can block
  `execute_code` and heredoc scripts.** Put the Acceptance command in a file and run the
  file. You MUST NOT retry the inline form.
- **[S5] A limit looks like a Failure until you read it.** A `claudius` run that hit the
  subscription limit stops part-done and says so. That is the case for the move "the same
  Brief to `heavy`". You MUST NOT retry `claudius` before the reset.
