# An interrupted child

Reached from `delegate` when a child comes back `status=interrupted` — a stall, not a
failed check, so the moves are different.

`status=interrupted` is a stall, not a failed check: there is no check output, so
escalation is off the table and the moves are a tighter brief or inline. First
verify the tree the child left (`git status`, `git diff --stat`, `git log <base>..HEAD` for anything that predates the child):
a clean tree parks nothing; uncommitted work gets `git stash push` as in step 4.1
before any decision.

A tighter brief means the parent does the scoping the child burned its run on, and
the answers go in the brief's Context: exact files, exact revs, exact run commands,
and the seams the child cannot find itself — a source that is host-only but
reachable through a clone, a runner that only exists on the host. "Find where X
lives" is a brief a child spends an hour on; "X is at <path>, read it with
<command>" is free.

A child that stops at its iteration cap reports `status=completed` with a
TRUNCATED flag — that is a completion, not an interruption: the work is usually
on disk, uncommitted as always. Verify it per step 3 (acceptance command,
`git diff --stat`, scope), then commit it yourself as step 3.3 says, staging only the
in-scope files.
