# The body cap

A `SKILL.md` body has a hard size cap enforced by a test (this repo: 6144 bytes); the
reference files beside it carry no cap. When the body outgrows the cap — usually a lessons
commit added to it — disclose the least-core, most branch-specific section to a reference
file behind a pointer (the disclosure test in the main file), never a settled core section.
Measure the body with `wc -c`, and find what grew it with `git show <commit> -- <path>` so you
disclose the growth, not the core.
