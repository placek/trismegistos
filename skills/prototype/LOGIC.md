# Logic Prototype

Reached from S1 of [SKILL](SKILL.md) when the Kind is Logic: the Question is about
business logic, state transitions or data shape. The Prototype is one self-contained HTML
file (a shareable demo) in which a person drives the state model with buttons.

The terms with a capital letter are in the Definitions below or in those of
[SKILL](SKILL.md). The Post lines of S2 there bind each step here. Steps L1 to L4 build the
demo and hand back to S2.

## Definitions
- "Core": the one `<script>` block that holds the logic that answers the Question.
- "Shell": everything in the file that is not the Core.
- "Domain language": the words the business uses for its things and actions, not the names in the code.
- "Scenario": one guided walkthrough: a description and an ordered list of buttons.

## Steps

### L1. State the Question
- Pre: S1 chose Logic. No Prototype code is written.
- Do:
  1. Write one paragraph that names the state model and states the Question.
  2. If S1 recorded an assumption, add it to the paragraph.
- Post: The paragraph exists, and it states the Question in one sentence.
- Next: Post is true → L2. Anything else → STOP.

### L2. Isolate the logic
- Pre: L1 Post is true, or S3 sent you here with a change request.
- Do:
  1. If no Core exists, pick its shape from the table "Core shapes".
  2. If no Core exists, write it in that shape, as one `<script>` block.
  3. If S3 sent you here with a new action, add the action to the Core.
- Constraints:
  - The Core MUST NOT use the DOM, `document` or a button handler. The Shell calls the Core. The Core never calls the Shell.
  - You MUST pick the shape that fits the Question, not the shape that is easiest to wire to a page.
  - You MUST NOT generalise: write nothing for a case the Question does not ask about ("what if we wanted to support X later").
- Post: A search of the Core for `document` and `addEventListener` finds nothing.
- Next: Post is true → L3. Anything else → STOP.

### L3. Build the HTML file
- Pre: L2 Post is true.
- Do:
  1. If no file exists, create one HTML file that holds the Core, the CSS and the Shell inline.
  2. Build the four parts of "Page layout", in that order from top to bottom.
  3. Put the paragraph of L1 in a visible intro below the title, not only in a comment.
  4. Write each label, button and State field in Domain language.
  5. Add one line of plain words beside each part that says what the part shows.
  6. Write at least three Scenarios: the happy path, one edge case, one attempt at an illegal action.
  7. If S3 sent you here through L2, add the requested button or Scenario to the page.
- Constraints: You MUST NOT use a framework, a bundler, a server or a file outside the HTML file.
- Post: The file holds no `src=` or `href=` that points outside the file. It holds the four parts and at least three Scenario tabs.
- Next: Post is true → L4. Anything else → STOP.

### L4. Style the page (loose step)
- Pre: L3 Post is true.
- Do:
  1. Style the page to meet the Goal and the Criteria.
- Goal: Nothing on the page competes with the State and the buttons.
- Criteria: one accent colour; no animation; no decoration without a function; type that is easy to read; clear space between the four parts.
- Output: the same one HTML file.
- Post: The CSS holds one accent colour and no `animation`, `@keyframes` or `transition`.
- Next: Post is true → S2 in [SKILL](SKILL.md). Anything else → STOP.

## Core shapes

| Shape | Pick it when |
|---|---|
| A pure reducer, `(state, action) => state` | actions are discrete events and the state is one value |
| A state machine with explicit states and transitions | "which actions are legal now" is part of the Question |
| A small set of pure functions over a plain data type | there is no current state, only transformations |
| A class or module with a clear method surface | the logic owns internal state that continues between calls |

The Shell is throwaway. The Core is not: it is written so that it can be lifted out of the
file and put into the real code. That is why it stays pure.

## Page layout

| Part | Content |
|---|---|
| 1. Title and one-line explanation | What the demo lets the user explore: the Question of L1. |
| 2. Current State | The full State as a panel of labelled fields, not a raw JSON dump. Render it again after every click. Highlight each field that the last click changed. |
| 3. Free-play buttons | One button for each action, always available, so the user can press them in any order. Each click dispatches its action and renders the State again. |
| 4. Guided walkthroughs | One tab for each Scenario. The tab holds a short description in plain language (the situation and what to watch for), then the ordered buttons to press. Each button performs its action and moves to the next step. The start of a Scenario resets the State to a known initial State, so the Scenario runs the same way each time. |

Everything is inline, so the file opens by double-click and still works after it is sent by
email. It has nothing to install, so a non-developer (a designer, a PM, a domain expert) can
open it. That is why it uses Domain language.

The Scenarios are the cases that are hard to reason about on paper.

## Reply

Used by S3. The user clicks through the Scenarios and the free-play buttons when they have
time.

- A reply such as "wait, that shouldn't be possible" or "I assumed X would be different"
  names a fault in the idea, not in the Prototype. Do not correct the Prototype for it. It
  belongs in the Verdict.
- A reply that asks for a new action or a new Scenario is a change request.

## Fold

Used by S5.

- The decision is the validated Core (the reducer, the machine or the function set). Lift
  it into the real module.
- The Shell goes to the `scratch/<slug>` branch with the rest of the file (S4). The file is
  self-contained, so it still runs there by double-click.
- You MUST NOT put the Shell into production. It is made for a person who clicks by hand.
