# Personal data and GDPR

Working rules for software that handles data about identifiable people in or
from the EU/EEA. They are engineering guidance; decisions that turn on legal
interpretation (lawful basis, transfer mechanism, whether a DPIA is required)
go to the user and their data protection officer or counsel.

## At design time (privacy by design and by default, Art. 25)

- **Minimise.** Collect the fields the feature needs; each field in a spec
  states its purpose. A field without a purpose does not ship.
- **Name a lawful basis** per purpose (consent, contract, legal obligation,
  legitimate interest, and so on), recorded in the spec.
- **Limit storage.** Each dataset has a retention period and a deletion path
  that runs.
- **Default to private.** The most protective setting is the default; sharing
  is an opt-in.
- **Separate and protect.** Encrypt in transit and at rest; pseudonymise or
  anonymise where the purpose allows; keep identifiers out of analytics.
- **A DPIA** (Art. 35) is run before building anything that profiles people at
  scale, processes special-category data (health, beliefs, biometrics, and so
  on), or monitors public spaces. Flag it to the user at spec time.
- **Record processing** (Art. 30): what data, whose, why, who receives it, how
  long, where; kept in `docs/state/`.

## Day to day

- Test data is synthetic. Production personal data stays in production.
- Logs, tickets, docs, commits, reports and prompts to hosted models carry
  pseudonymous identifiers (`user 4821`) and never names, emails or free text
  from users. A hosted model or external API that receives personal data is a
  processor and a possible transfer outside the EEA: the user approves it, and a
  data processing agreement (Art. 28) exists first.
- Access to personal data is by role, least privilege, and logged.

## People's rights

Build the paths for a person to get a copy of their data (access, portability),
fix it, delete it, restrict or object to its use. A request is answered within
one month (extendable for complex cases). Each right maps to a runbook in
`docs/runbooks/` and a make target or admin path that performs it, backups and
derived data included.

## Breach

A personal-data breach is a security incident that affects personal data.

1. Contain it (rotate, revoke, cut access), then tell the user at once.
2. The controller notifies the supervisory authority **within 72 hours of
   becoming aware** where the breach risks people's rights (Art. 33), and the
   affected people without undue delay when the risk is high (Art. 34).
3. Record every breach: facts, effects, actions taken, even those not notified.

## Vendors and transfers

Each processor has a signed agreement (Art. 28) and a listed purpose. Transfers
outside the EEA need a mechanism (adequacy decision, standard contractual
clauses); the user decides which. List processors and their region in
`docs/state/architecture.md`.
