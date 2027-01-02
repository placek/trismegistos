---
name: prototype
description: "Use when prototyping to answer one design question: the state model feel, or what a UI should look like."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Prototype

Numbered steps; `method` holds the defaults. A prototype is throwaway code that answers one design question.

- "Kind": what the question asks.
  - Logic, "Does this logic / state model feel right?": one shareable HTML file that a non-developer can drive ([LOGIC.md](LOGIC.md)).
  - UI, "What should this look like?": several variants on one route, switched by a URL search param and a floating bottom bar ([UI.md](UI.md)).
- "Verdict": the user's reply that settles the question, given after the hand-over.

### S1. Pick the Kind
1. Write the question in one sentence, from the user's prompt and the code it concerns.
2. If it fits one Kind, pick that Kind.
3. If it fits both or neither, and a user message started this turn, ask the user.
4. If none did, pick Logic for a backend module, UI for a page or component.
5. If you did sub-step 4, state the assumption at the top of the prototype.
- Post: The question is written and one Kind is chosen.
- Next: The user gave a Verdict on a prototype that exists → S4.
- Next: The user asked to change a prototype that exists → L2 (Logic) or U3 (UI).
- Next: The Kind is Logic → L1 in `LOGIC.md`. The Kind is UI → U1 in `UI.md`.

### S2. Check the prototype
1. Test each Post line: yes or no.
2. If a line is no, correct the prototype and test again.
- Post: Each line is true.
  - Place: each added file sits beside the module or page it is for, or where `UI.md` puts it. Its path contains `prototype`.
  - Start: Logic opens by double-click. UI starts from one command in the project's task runner (`pnpm <name>`, `python <path>`, `bun <path>`).
  - Memory: data lives in memory. Only a question that names a database uses a scratch one, or a file under the scratch root (`scratch`).
  - No polish: no tests, no abstractions, no error handling beyond what it needs to run.
  - Shown: after each action (Logic) it shows every field of the model. After each switch (UI) it shows the variant's key and name.

### S3. Hand over
1. Logic: send the file to the user or open it for them. UI: give the URL and each `?variant=` key.
2. Wait for the reply, and read it as "Reply" in the Kind's file says.
- Post: The reply is a Verdict or a change request.
- Next: It is a change request → L2 (Logic) or U3 (UI), at most 5 times, then STOP.

### S4. Capture the prototype
1. Write the question, the Verdict and the branch name `scratch/<slug>` in the decision's issue in `docs/issues/`.
2. If there is no such issue, write the question and the Verdict in the commit message body.
3. Commit each file the prototype added or changed, by name, to `scratch/<slug>` (`branching`).
- MUST NOT put the prototype into main.
- Post: `git log -1 --stat scratch/<slug>` lists each of those files. The Verdict is in the issue or the commit.

### S5. Fold the decision
1. If the Verdict validates a decision, write it into the real code as "Fold" in the Kind's file says.
2. Remove every other part of the prototype from the feature branch (`branching`).
- Post: `git status` and `git diff --stat` show the validated decision, if there is one, and no path of the prototype.

## DONE
Report: the question, the Kind, the path or URL, the Verdict, the `scratch/<slug>` branch and its commit hash, where the Verdict is written, and what S5 folded.
