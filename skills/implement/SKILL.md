---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
---

Implement the work described by the user in the spec or tickets. These usually live in `.issues/<feature-slug>/`: a `spec.md` plus numbered ticket files.

Work the tickets in order, taking only ones whose `Blocked by:` tickets are all `Status: done`. Set a ticket's `Status:` line to `in-progress` when you start it, tick its acceptance criteria as they pass, and set it to `done` when it is finished.

Load the `tdd` skill (`skill_view`) and use it where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full gate once at the end: the project's `check` target (`project-setup`).

Once done, load the `code-review` skill (`skill_view`) to review the work.

Load `branching` (`skill_view`) and commit atomically, one logical change per commit, including the updated `.issues/` files, on the current feature branch.
