---
name: security-review
description: Threat-model a diff before it ships. Use at the verify stage of /ship, and whenever a change touches input handling, auth, file paths, shell or query execution, logging, or dependencies.
---

# Security Review

A diff is reviewed for behaviour (spec) and style (standards). This skill is the
third axis: **does the diff add an attack surface?** It is a checklist over the
diff, not a scan of the codebase.

## The four axes

Walk each, in order, against the diff since the fixed point:

1. **Injection.** Find every sink the diff touches — a shell command, a query, a
   file path, a template render, an eval, a deserialiser. Trace each sink back to
   its source. Any untrusted value reaching a sink without a transformation that
   closes the gap (parameterisation, quoting, escaping, allow-list) is a finding.
2. **Secrets.** Nothing in code, fixtures, config examples, logs, or commit
   messages carries a credential. Log lines print only what they must, scrubbed
   for what a request can contain.
3. **Trust boundaries.** Name the caller of every new or changed entry point.
   Does the code assume a caller is trusted where it is not — an internal
   function now exposed, a path taken from a user, a flag that skips a check?
4. **Dependencies.** Every new dependency: why it is needed, what it touches,
   is it maintained? A dependency is a supply-chain decision and gets the same
   scrutiny as the code it ships.

## Rules

- **A finding needs a trace.** A finding is a source, a sink, and the path
  between them, in this diff. A suspicion without a trace is labelled a
  suspicion and is not a block.
- **Findings that affect a person using the software block the ship**, the same
  class as a spec violation. A judgement call is a ruling in the ship log:
  `Ruling: <finding> - <why declined> - <cost if wrong>`.
- **Report shape:** one line per finding — axis, path:line, the trace, and the
  fix. Then a one-line summary: N findings, N blocks, N rulings.
