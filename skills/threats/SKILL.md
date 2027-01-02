---
name: threats
description: "Use at ship's verify stage, or on input, auth, paths, deps: threat-model a diff."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Threats

Numbered steps; `method` holds the defaults. Four axes over a diff, not a scan of the codebase:
Injection, Secrets, Trust boundaries, Dependencies.

- `fixed_point` (required): a SHA, branch or tag. Loaded by `audit`: its fixed point. No value: STOP.
- "Diff": the output of `git diff <fixed_point>...HEAD`. Read code outside it only to follow a trace.
- "Untrusted": not controlled by the program: a user, a request, a file, the environment, the
  network, another process.
- "Finding": a problem with a trace: a source, a sink and the path between them, in the Diff.
- "Suspicion": a problem without a trace. It never blocks.

### S1. Pin the Diff
1. Run `git rev-parse <fixed_point>`.
2. Run the Diff command.
- Post: `git rev-parse` exited 0, and the Diff has at least one line.

### S2. Walk Injection
1. List each sink the Diff touches: a shell command, a query, a file path, a template render, an eval, a deserialiser.
2. Trace each sink back to its source. If you cannot, record a Suspicion.
3. If an Untrusted value reaches it without parameterisation, quoting, escaping or an allow-list, record a Finding.
- Post: each sink has a Finding, a Suspicion, or the reason it is safe.

### S3. Scan for secrets
1. Run `gitleaks git --log-opts="--no-merges <fixed_point>..HEAD" --no-banner -v --redact`.
2. Run `git rev-list --count --no-merges <fixed_point>..HEAD`.
3. If the gitleaks commit count is missing, 0 or not equal to that count, record `scan: not run` with the cause.
4. Record each leak as a Finding, whatever the counts.
- **Read the commit count, not the verdict.** Gitleaks prints `no leaks found` and exits 0 after
  scanning nothing (a wrong range, or a repo git refuses to open: `safe.directory`).
- Post: two equal counts are recorded, or `scan: not run` with a cause.

### S4. Walk Secrets by hand
1. Read each added line of the Diff and each commit message in `<fixed_point>..HEAD`.
2. Record a Finding for each credential or personal data in code, fixtures, config examples, logs or commit messages.
3. Record a Finding for each log line that prints what `security` keeps out of logs.
4. For each credential found in S3 or S4, name the rotation steps of `security` as the fix.
- MUST do this step after a clean scan too: the scanner misses a credential named `example_token`.
- Post: every added line and commit message was read.

### S5. Walk Trust boundaries
1. List each new or changed function, route, command or flag that code outside its module can call.
2. Name the caller of each.
3. Check each for an internal function now exposed, a path taken from a user, a flag that skips a check.
4. If the code trusts an Untrusted caller, record a Finding or, without a trace, a Suspicion.
- Post: each entry point has a named caller and a yes or no to "trusts an Untrusted caller".

### S6. Walk Dependencies
1. List each dependency the Diff adds. If there is none, record `dependencies: none`.
2. For each, record why it is needed, what it touches and whether it is maintained.
- "Maintained": the question "Who maintains it, and is it alive?" in
  [`../audit/DEPENDENCIES.md`](../audit/DEPENDENCIES.md). `audit` runs that whole file; this is the lighter pass.
- Post: each dependency has three answers, or `dependencies: none` is recorded.

### S7. Rule on each Finding
1. If a Finding affects a person who uses the software, mark it a block: it blocks the ship, like a spec violation.
2. If not, write `Ruling: <finding> - <why declined> - <cost if wrong>`.
3. In a ship run, append each ruling to the ship log: `## Ship` in its `spec.md`.
- Post: each Finding is a block or has a ruling.

## DONE
Report, in this order:
1. One line per Finding: axis, path:line, the trace, the fix.
2. One line per Suspicion, labelled `suspicion`.
3. One line per new dependency: its name and its S6 answers.
4. `scan: not run` and its cause, if S3 recorded it. Never report it as clean.
5. Each ruling.
6. One summary line: `N findings, N blocks, N rulings`.
