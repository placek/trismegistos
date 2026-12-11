<!-- Reached from security/SKILL.md when a secret has left its home. -->

# Rotation

Six steps, in order. Step 1 happens before anything else, including
diagnosis.

1. **Revoke and reissue at the provider**, immediately, before anything else.
2. **Install the new secret** in its home (`.env`, CI store, secret manager) and
   restart what uses it.
3. **Check for use of the old one**: provider audit logs over the window from
   exposure to revocation. Anything unexpected is an incident.
4. **Tell the user** what leaked, where, for how long, and what the audit
   showed. If personal data may have been reached, the breach clock in
   `PERSONAL-DATA.md` has started.
5. **Clean the repo** with the user's go-ahead: rewrite history only for
   unpublished commits; for published ones add the leaked pattern to the
   scanner and leave history as it is.
6. **Record it** as a finding in `docs/findings/`: what, when, how it was found,
   what changed so it does not repeat. The value never appears.

Scheduled rotation: every secret has a rotation interval noted beside its
variable in `.env.example`, and rotates when a person with access leaves.
