# Standing rules for any delegation

- **Never run `claude` from the terminal.** `escalate` is the only path, and not for
  neatness: it strips the ten environment variables that would otherwise put the run on
  metered API billing instead of the subscription, scopes the shell it hands over, records
  the limit lockout, and writes the decision to a log. A hand-rolled `claude` call does
  none of that and spends the quota invisibly.
- Escalation is never yours to take. You propose; the user decides.
- `escalation_mode` set to `local` makes `escalate` refuse before Laya is even asked. Check
  `escalation_status()` if you are unsure where the session stands.
- Never delegate `/ship`, an unscoped "make it work", or the decision that something is
  done. Delegation does not transfer responsibility — for either receiver: you write the
  ticket, you read the diff, you run the tests.
- Keep the outer loop. You hold the plan, the tickets and the gates; a receiver executes a
  bounded slice.
- One child at a time is not a preference. The model serves a single slot, so a second
  child queues and evicts the first one's KV cache.
- An escalated run has about six minutes and a scoped shell. A ticket that cannot be
  finished in that is a ticket that needs cutting smaller, not a bigger budget.
