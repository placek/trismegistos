---
name: deepen
description: "Use when scanning a codebase for deepening opportunities: an HTML report, then grill through the pick."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Deepen

Numbered steps; `method` holds the defaults.

- `direction` (default: none): a module, a subsystem or a pain point that the user named.
- "Candidate": a refactor that turns shallow modules into a deep one, for testability and
  AI-navigability.

### S1. Load the vocabulary
- Pre: the working directory is the codebase to scan.
1. Load `design` (`skill_view`): its glossary and its principles.
2. If `CONTEXT.md` exists, read it.
3. If `docs/decisions/` exists, read each ADR in it.
- Post: `design` is loaded.

### S2. Choose the scope
1. If `direction` is set, it is the scope. Skip sub-steps 2 to 4.
2. Run `git log --format= --name-only -200 | grep . | sort | uniq -c | sort -rn | head -20`.
3. If 5 or more of those commits changed a file, the scope is each such file with its directory.
4. If no file reaches 5, the scope is the whole codebase.
- Post: the scope is `direction`, a list of paths, or "whole codebase".

### S3. Find the Candidates
1. Count the files in the scope: `git ls-files -- <path> | wc -l`.
2. If there are more than 50, send the scan as one `delegate` card. If not, read the code yourself.
3. Record each friction below, with its paths:
   - One concept needs many small modules to understand.
   - A module is shallow: its interface is nearly as complex as its implementation.
   - Pure functions were extracted only for testability, and the bugs are in how they are called (no locality).
   - Tightly-coupled modules leak across their seams.
   - Code is untested, or hard to test through its interface.
4. Apply the deletion test (`design`) to each module recorded as shallow.
5. If deleting it would only move the complexity, remove that friction.
6. Write the Candidates that the remaining frictions support, in the exact terms of `design`.
7. If a Candidate contradicts an ADR, keep it only with a one-sentence reason, from a friction, to reopen the ADR.
- MUST NOT propose an interface before S6.
- Post: each Candidate names its files and one friction or more.
- Next: the scan found no Candidate → DONE.

### S4. Write the report
1. Write `architecture-review-<timestamp>.html` in the scratch root (`scratch`), with `date +%Y%m%d-%H%M%S` as the timestamp.
2. Follow [HTML-REPORT.md](HTML-REPORT.md): one card for each Candidate, then the Top recommendation.
3. Name the domain in `CONTEXT.md` terms and the architecture in `design` terms.
4. Open it: `xdg-open <path>` on Linux, `open <path>` on macOS, `start <path>` on Windows. If that fails, continue.
5. Tell the user its absolute path.
- MUST NOT write the report inside the repository.
- Post: `test -s <path>` exits 0, and `git status --short` does not list the report.

### S5. Ask for the pick
1. Ask the user: "Which of these would you like to explore?" Wait for the answer.
- Post: the user named the Candidates to explore, or none.
- Next: the user named none → DONE.

### S6. Grill one picked Candidate
1. Load `grill` and `domain` (`skill_view`).
2. Run `grill` on the Candidate: constraints, dependencies, shape of the deepened module, what sits behind the seam, which tests survive.
3. During the grill, do each of these when its condition becomes true:
   - The module is named after a concept that `CONTEXT.md` lacks: add the term (`domain`). Create the file if it does not exist.
   - The conversation sharpens a fuzzy term: update `CONTEXT.md` at once.
   - The user rejects the Candidate for a reason that a later run needs to not suggest it again: ask
     "Want me to record this as an ADR so future architecture reviews don't re-suggest it?"
     On a yes, write the ADR (`domain`). Do not ask for "not worth it right now" or a self-evident reason.
   - The user asks for alternative interfaces: run the design-it-twice pattern of `design`.
- Post: the `grill` frontier is empty, or the user rejected the Candidate.
- Next: Post is true, and a picked Candidate has not been through S6 → S6, once for each Candidate.

## DONE
Report: the scope; the number of Candidates; the absolute path of the report, if S4 wrote one; each picked Candidate, grilled or rejected; each change to `CONTEXT.md`; each ADR written.
