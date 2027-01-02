---
name: prototype
description: "Use when prototyping to answer one design question: the state model feel, or what a UI should look like."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Prototype

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

## Definitions
- "Prototype": throwaway code that answers one Question. The Question decides its Kind.
- "Question": the one design question the Prototype answers.
- "Kind": Logic ("Does this logic / state model feel right?": one shareable HTML file that a non-developer can drive) or UI ("What should this look like?": several Variants on one route, switched by a URL search param and a floating bottom bar).
- "Default Kind": Logic when the code the Prototype is for is a backend module. UI when it is a page or component.
- "Attended": a user message started this turn.
- "Marked": the path of each file or route that the Prototype adds contains the word `prototype`.
- "Variant": one rendering of the page in a UI Prototype, in its own exported component.
- "State": Logic: every field of the model. UI: the key and the name of the current Variant.
- "Verdict": the user's reply that settles the Question, given after the hand-over.
- "Answer": the Question and the Verdict, one sentence each.
- "Issue": the file in `docs/issues/` under which the decision is implemented.

## Steps

### S1. Pick the Kind
- Pre: A user or a ticket asked for a Prototype.
- Do:
  1. Read the user's prompt and the code the Prototype is for.
  2. Write the Question in one sentence.
  3. If the Question fits one Kind, pick that Kind.
  4. If it fits both Kinds or neither, and the turn is Attended, ask the user.
  5. If it fits both or neither, and the turn is not Attended, pick the Default Kind.
  6. If you did sub-step 5, record the assumption for the top of the Prototype.
- Post: The Question is written and one Kind is chosen.
- Next:
  | Result | Go to |
  |---|---|
  | The user gave a Verdict on a Prototype that exists | S4 |
  | The Kind is Logic | L1 in [LOGIC.md](LOGIC.md) |
  | The Kind is UI | U1 in [UI.md](UI.md) |
  | Anything else | STOP |

### S2. Check the Prototype
- Pre: L4 or U5 sent you here.
- Do:
  1. Test each Post line: yes or no.
  2. If a line is no, correct the Prototype and test again.
- Constraints: You MUST NOT do sub-step 2 more than 3 times.
- Post: Each line is true.
  - Place: each file the Prototype adds is Marked. It sits beside the module or page it is for, or where UI.md puts it.
  - Start: a Logic Prototype is one HTML file that opens by double-click. A UI Prototype starts from one command in the project's task runner (`pnpm <name>`, `python <path>`, `bun <path>`).
  - Memory: the Prototype persists nothing: its data lives in memory. Only when the Question names a database, it uses a scratch database or a file under the scratch root, named as `scratch` prescribes.
  - No polish: it has no tests, no abstractions and no error handling beyond what it needs to run.
  - Shown: it prints or renders the full State after every action (Logic) or Variant switch (UI).
- Next: Post is true → S3. Anything else → STOP.

### S3. Hand over
- Pre: S2 Post is true.
- Do:
  1. If the Kind is Logic, send the file to the user or open it for them.
  2. If the Kind is UI, give the user the URL and each `?variant=` key.
  3. Wait for the user's reply.
  4. Read the reply as "Reply" in the Kind's file says.
- Post: The user replied.
- Next:
  | Result | Go to |
  |---|---|
  | The reply is a Verdict | S4 |
  | The reply asks for a change to the Prototype, and this row has run fewer than 5 times | L2 (Logic) or U3 (UI) |
  | Anything else | STOP |

### S4. Capture the Prototype
- Pre: The user gave a Verdict.
- Do:
  1. If an Issue exists, write the Answer and the branch name `scratch/<slug>` in it.
  2. If no Issue exists, put the Answer in the message body of the commit of sub-step 3.
  3. Commit each file the Prototype added or changed, by name, to a `scratch/<slug>` branch (`branching`).
- Constraints: You MUST NOT put the Prototype into main.
- Post: `git log -1 --stat scratch/<slug>` lists each of those files. The Answer is in the Issue or in that commit.
- Next: Post is true → S5. Anything else → STOP.

### S5. Fold the decision
- Pre: S4 Post is true.
- Do:
  1. If the Verdict validates a decision, write it into the real code as "Fold" in the Kind's file says.
  2. Remove from the feature branch (`branching`) each part of the Prototype that is not the decision.
- Post: `git status` and `git diff --stat` on the feature branch show no Marked path. They show the decision, if the Verdict validated one.
- Next: Post is true → DONE. Anything else → STOP.

## STOP
1. Report the step ID, the last command and its output.
2. Do not try another approach.
3. Wait for the user.

## DONE
Report: the Question, the Kind, the path or URL of the Prototype, the Verdict, the `scratch/<slug>` branch and its commit hash, where the Answer is, and what S5 folded. Without an Issue, this report is the pointer to the branch.
