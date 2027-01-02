---
name: threats
description: "Use at ship's verify stage, or on input, auth, paths, deps: threat-model a diff."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Threats

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `fixed_point` (required): a SHA, branch or tag. When `audit` loaded this skill (its third pass, after Standards and Spec), use its fixed point. No value: STOP.

## Definitions
- "Axis": one of four, walked in order: Injection, Secrets, Trust boundaries, Dependencies.
- "Diff": the output of `git diff <fixed_point>...HEAD`.
- "Range": the commits `<fixed_point>..HEAD`.
- "Sink": a shell command, a query, a file path, a template render, an eval or a deserialiser.
- "Untrusted": not controlled by the program: a user, a request, a file, the environment, the network, another process.
- "Closing transformation": parameterisation, quoting, escaping or an allow-list, between the source and the Sink.
- "Trace": a source, a Sink and the path between them, in the Diff.
- "Finding": a problem with a Trace.
- "Suspicion": a problem without one. It is labelled `suspicion` and is never a Block.
- "Block": a Finding that affects a person who uses the software. It blocks the ship, the same class as a spec violation.
- "Ruling": a Finding you decline to mark a Block, written as `Ruling: <finding> - <why declined> - <cost if wrong>`.
- "Entry point": a function, route, command or flag that code outside its module can call.
- "Full procedure": [`../audit/DEPENDENCIES.md`](../audit/DEPENDENCIES.md) (lockfile delta, scanners, advisory sources, reachability, new-package checks). `audit` runs all of it. S6 is the lighter pass.
- "Maintained": passes the "Who maintains it, and is it alive?" test in section 5 of that file.

## Steps

### S1. Pin the Diff
- Pre: The checkout is a git repository, and `fixed_point` has a value.
- Do:
  1. Run `git rev-parse <fixed_point>`.
  2. Run `git diff <fixed_point>...HEAD`.
- Constraints: You MUST NOT scan the codebase. In every step, read code outside the Diff only to follow a Trace.
- Post: Sub-step 1 exited 0. Sub-step 2 printed at least one line.
- Next: Post is true → S2. Anything else → STOP.

### S2. Walk Injection
- Pre: S1 Post is true.
- Do:
  1. List each Sink the Diff touches.
  2. Trace each Sink back to its source.
  3. If an Untrusted value reaches a Sink without a Closing transformation, record a Finding.
  4. If you cannot complete a Trace, record a Suspicion.
- Post: Each listed Sink has a Finding, a Suspicion, a Closing transformation or a source that is not Untrusted.
- Next: Post is true → S3. Anything else → STOP.

### S3. Scan the Range for secrets
- Pre: S2 sent you here.
- Do:
  1. Run `gitleaks git --log-opts="<fixed_point>..HEAD" --no-banner`.
  2. Run `git rev-list --count <fixed_point>..HEAD`.
  3. If the gitleaks commit count is missing, 0 or unequal to sub-step 2, record `scan: not run` with the cause.
  4. If the counts are equal, record each leak that gitleaks printed as a Finding.
- Constraints: **Read the commit count, not the verdict.** Gitleaks prints `no leaks found` and exits 0 after it scans nothing (a wrong Range, or a repo git refuses to open: `safe.directory`). You MUST NOT report `scan: not run` as clean.
- Post: You recorded two equal counts, or `scan: not run` with a cause.
- Next: Post is true → S4. Anything else → STOP.

### S4. Walk Secrets by hand
- Pre: S3 sent you here.
- Do:
  1. Read each added line of the Diff and each commit message in the Range.
  2. Record a Finding for each credential or personal data in code, fixtures, config examples, logs or commit messages.
  3. Record a Finding for each log line that prints what `security` keeps out of logs.
  4. For each S3 or S4 Finding that is a credential, name the rotation steps of `security` as the fix.
- Constraints: `security` sets the rules. You MUST do this step when S3 found nothing: the scanner finds shapes it knows, not a credential named `example_token`.
- Post: You read every added line and commit message. Each credential Finding names rotation as its fix.
- Next: Post is true → S5. Anything else → STOP.

### S5. Walk Trust boundaries
- Pre: S4 sent you here.
- Do:
  1. List each new or changed Entry point in the Diff.
  2. Name the caller of each Entry point.
  3. Check each for: an internal function now exposed; a path taken from a user; a flag that skips a check.
  4. If the code trusts an Untrusted caller, record a Finding or, without a Trace, a Suspicion.
- Post: Each listed Entry point has a named caller and a yes or no to "the code trusts an Untrusted caller".
- Next: Post is true → S6. Anything else → STOP.

### S6. Walk Dependencies
- Pre: S5 sent you here.
- Do:
  1. List each dependency the Diff adds.
  2. If the list is empty, record `dependencies: none`.
  3. For each dependency, record why it is needed, what it touches and whether it is Maintained.
- Constraints: A dependency is a supply-chain decision. You MUST NOT skip one.
- Post: Each listed dependency has three answers, or you recorded `dependencies: none`.
- Next: Post is true → S7. Anything else → STOP.

### S7. Rule on each Finding
- Pre: S6 sent you here.
- Do:
  1. For each Finding, answer: does it affect a person who uses the software?
  2. If the answer is yes, mark the Finding a Block.
  3. If the answer is no, write the Finding's Ruling.
  4. If a ship run is in progress, append each Ruling to the ship log: `## Ship` in its `spec.md`.
- Post: Each Finding is a Block or has a Ruling.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report, in this order:
1. One line per Finding: Axis, path:line, the Trace, the fix.
2. One line per Suspicion, labelled `suspicion`.
3. One line per new dependency: its name and its S6 answers.
4. `scan: not run` and its cause, if S3 recorded it.
5. Each Ruling.
6. One summary line: `N findings, N blocks, N rulings`.
