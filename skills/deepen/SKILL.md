---
name: deepen
description: "Use when scanning a codebase for deepening opportunities: an HTML report, then grill through the pick."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [orchestrator]
---

# Deepen

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Parameters
- `direction` (optional, default: none): a module, a subsystem or a pain point that the user named.

## Definitions
- "Term": a word of the `design` glossary (module, interface, depth, seam, adapter, leverage, locality) or of `CONTEXT.md`.
- "Candidate": a deepening opportunity: a refactor that turns shallow modules into a deep one, for testability and AI-navigability.
- "Hot spot": a file that 5 or more of the last 200 commits changed.
- "Scope": where S3 looks: `direction`, the Hot spots with their directories, or the whole codebase.
- "Large": a Scope of more than 50 files (`git ls-files -- <path> | wc -l`).
- "Friction": one of: one concept needs many small modules to understand; a shallow module (interface nearly as complex as implementation); pure functions extracted only for testability, with the bugs in how they are called (no locality); tightly-coupled modules that leak across their seams; code that is untested or hard to test through its interface.
- "Report": a self-contained HTML file, `architecture-review-<timestamp>.html`, in the scratch root (`scratch`). `<timestamp>` is `date +%Y%m%d-%H%M%S`.
- "Load-bearing reason": a reason that a later run needs, so that it does not suggest the same Candidate again. Not "not worth it right now"; not a self-evident reason.
- "ADR offer": the question "Want me to record this as an ADR so future architecture reviews don't re-suggest it?"

## Steps

### S1. Load the vocabulary
- Pre: The working directory is the codebase to scan.
- Do:
  1. Load `design` (`skill_view`): its glossary and its principles.
  2. If `CONTEXT.md` exists, read it.
  3. If `docs/decisions/` exists, read each ADR in it.
- Post: `design` is loaded.
- Next: Post is true → S2. Anything else → STOP.

### S2. Choose the Scope
- Pre: S1 Post is true.
- Do:
  1. If `direction` is set, make it the Scope.
  2. If `direction` is not set, run `git log --format= --name-only -200 | grep . | sort | uniq -c | sort -rn | head -20`.
  3. If sub-step 2 printed a Hot spot, make the Hot spots with their directories the Scope.
  4. If sub-step 2 ran and printed no Hot spot, make the whole codebase the Scope.
- Post: The Scope is `direction`, a list of paths, or "whole codebase".
- Next: Post is true → S3. Anything else → STOP.

### S3. Find the Candidates
- Pre: S2 Post is true.
- Do:
  1. If the Scope is Large, send the scan as one `delegate` card.
  2. If the Scope is not Large, read the code in the Scope yourself.
  3. Record each Friction with its paths.
  4. Apply the deletion test (`design`) to each module recorded as shallow.
  5. If deleting it would only move the complexity, remove that Friction.
  6. Write the Candidates that the remaining Frictions support.
  7. If a Candidate contradicts an ADR, keep it only with a one-sentence reason, from a Friction, to reopen the ADR.
- Constraints:
  - You MUST use the `design` Terms exactly in each Candidate.
  - You MUST NOT propose an interface.
- Post: Each Candidate names its files and one Friction or more.
- Next:
  | Result | Go to |
  |---|---|
  | One Candidate or more | S4 |
  | No Candidate | DONE |
  | Anything else | STOP |

### S4. Write the Report
- Pre: S3 wrote a Candidate.
- Do:
  1. Write the Report to the format in [HTML-REPORT.md](HTML-REPORT.md): one Candidate card for each Candidate, then the Top recommendation.
  2. Name the domain in `CONTEXT.md` Terms and the architecture in `design` Terms.
  3. Open the Report: `xdg-open <path>` on Linux, `open <path>` on macOS, `start <path>` on Windows.
  4. If the open command fails, continue.
  5. Tell the user the absolute path of the Report.
- Constraints:
  - You MUST NOT write the Report inside the repository.
  - You MUST NOT propose an interface.
- Post: `test -s <path>` exits 0, and `git status --short` does not list the Report.
- Next: Post is true → S5. Anything else → STOP.

### S5. Ask for the pick
- Pre: S4 Post is true.
- Do:
  1. Ask the user: "Which of these would you like to explore?"
  2. Wait for the answer.
- Post: The user named the Candidates to explore, or none.
- Next:
  | Result | Go to |
  |---|---|
  | One Candidate or more | S6 |
  | None | DONE |
  | Anything else | STOP |

### S6. Grill one picked Candidate
- Pre: A picked Candidate has not been through S6.
- Do:
  1. Load `grill` (`skill_view`).
  2. Load `domain` (`skill_view`).
  3. Run `grill` on the Candidate: constraints, dependencies, shape of the deepened module, what sits behind the seam, which tests survive.
  4. If the deepened module is named after a concept that `CONTEXT.md` lacks, add the Term (`domain`).
  5. If `CONTEXT.md` does not exist then, create it with that Term.
  6. If the conversation sharpens a fuzzy Term, update `CONTEXT.md` at once.
  7. If the user rejects the Candidate with a Load-bearing reason, ask the ADR offer.
  8. If the user accepts the ADR offer, write the ADR (`domain`).
  9. If the user asks for alternative interfaces, run the design-it-twice pattern of `design` (`skill_view`).
- Constraints:
  - You MUST do sub-steps 4 to 9 during the grill, when each condition becomes true.
  - You MUST NOT run S6 more than once for one Candidate.
- Post: The `grill` frontier is empty, or the user rejected the Candidate.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true, and each picked Candidate has been through S6 | DONE |
  | Post is true, and a picked Candidate has not been through S6 | S6 |
  | Anything else | STOP |

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report: the Scope; the number of Candidates; the Report's absolute path, when S4 wrote one; each picked Candidate with its result (grilled or rejected); each change to `CONTEXT.md`; each ADR written.
