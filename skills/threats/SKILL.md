---
name: threats
description: "Threat-model a diff: injection, secrets, trust boundaries, dependencies. Use at ship's verify stage and on any change to input, auth, paths or deps."
metadata:
  hermes:
    tags: [procedure]
---

# Threats

A diff is reviewed for behaviour (spec) and style (standards). This skill is the
third axis: **does the diff add an attack surface?** It is a checklist over the
diff, not a scan of the codebase.

## The four axes

Walk each, in order, against the diff since the fixed point:

1. **Injection.** Find every sink the diff touches — a shell command, a query, a
   file path, a template render, an eval, a deserialiser. Trace each sink back to
   its source. Any untrusted value reaching a sink without a transformation that
   closes the gap (parameterisation, quoting, escaping, allow-list) is a finding.
2. **Secrets.** The `security` skill sets the rules: nothing in code, fixtures,
   config examples, logs, or commit messages carries a credential or personal
   data, and log lines print only what they must. A leak found here follows its
   rotation steps. Run the scanner over the range first — reading
   a diff for entropy by eye is not a control:

   ```sh
   gitleaks git --log-opts="<fixed-point>..HEAD" --no-banner
   ```

   **Read the commit count, not the verdict.** Gitleaks prints `no leaks found`
   and exits 0 after scanning nothing at all, so `0 commits scanned` is a failed
   run wearing an all-clear. A wrong range says `0`; so does a repo git refuses to
   open (`safe.directory`, which is what a container running as the wrong user
   hits). Confirm the count matches the range, then walk the axis by hand anyway:
   the scanner finds shapes it knows, not a credential named `example_token`.
3. **Trust boundaries.** Name the caller of every new or changed entry point.
   Does the code assume a caller is trusted where it is not — an internal
   function now exposed, a path taken from a user, a flag that skips a check?
4. **Dependencies.** Every new dependency: why it is needed, what it touches,
   is it maintained? A dependency is a supply-chain decision and gets the same
   scrutiny as the code it ships. The procedure (lockfile delta, scanners, the
   advisory sources to cross-check, reachability, new-package checks) is
   [`../audit/DEPENDENCIES.md`](../audit/DEPENDENCIES.md); `audit` runs all of it, and a
   lighter pass here still names each new dependency and what it touches.

## Rules

- **A finding needs a trace.** A finding is a source, a sink, and the path
  between them, in this diff. A suspicion without a trace is labelled a
  suspicion and is not a block.
- **Findings that affect a person using the software block the ship**, the same
  class as a spec violation. A judgement call is a ruling in the ship log:
  `Ruling: <finding> - <why declined> - <cost if wrong>`.
- **Report shape:** one line per finding — axis, path:line, the trace, and the
  fix. Then a one-line summary: N findings, N blocks, N rulings.
