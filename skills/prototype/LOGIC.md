# Logic prototype

Reached from S1 of [SKILL](SKILL.md) when the question is about business logic, state
transitions or data shape. The prototype is one self-contained HTML file in which a person
drives the state model with buttons. The Post lines of S2 there bind each step here.

- "Core": the one `<script>` block with the logic that answers the question. It is written to be lifted into the real code.
- "Shell": everything else in the file. It is throwaway.

### L1. State the question
- Pre: No prototype code is written.
1. Write one paragraph that names the state model and states the question in one sentence.
2. If S1 picked by assumption, add the assumption.
- Post: The paragraph exists.

### L2. Isolate the logic
1. If no Core exists, write it in the shape that fits the question, not the easiest to wire up:
   - A pure reducer, `(state, action) => state`: actions are discrete events and the state is one value.
   - A state machine with explicit states and transitions: "which actions are legal now" is part of the question.
   - A small set of pure functions over a plain data type: there is no current state, only transformations.
   - A class or module with a clear method surface: the logic owns internal state that continues between calls.
2. If S3 sent you here with a new action, add it to the Core.
- MUST NOT use the DOM, `document` or a button handler in the Core. The Shell calls the Core, never the reverse.
- MUST NOT generalise: write nothing for a case the question does not ask about ("what if we wanted to support X later").
- Post: A search of the Core for `document.` and `addEventListener` finds nothing.

### L3. Build the HTML file
1. If no file exists, create one that holds the Core, the CSS and the Shell inline.
2. Build these four parts, from top to bottom, each with one line of plain words on what it shows:
   - **Title and one-line explanation.** What the demo lets the user explore, with the paragraph of L1 as a visible intro.
   - **Current state.** Every field as a labelled panel, not a raw JSON dump. Render it after every click, and highlight each changed field.
   - **Free-play buttons.** One button for each action, always available, in any order.
   - **Guided walkthroughs.** One tab for each scenario: a short description (the situation, what to watch for), then the ordered buttons to press.
3. Make each walkthrough button perform its action and move to the next step.
4. Reset the state to a known initial state when a scenario starts, so it runs the same way each time.
5. Write at least three scenarios: the happy path, a tricky edge case, an attempt at an illegal action.
6. Write each label, button and field in the words of the business, not the names in the code.
7. If S3 sent you here, add the requested button or scenario.
- MUST NOT use a framework, a bundler, a server or a file outside the HTML file: it opens by double-click and survives email.
- Post: No `src=` or `href=` points outside the file. It holds the four parts and at least three scenario tabs.

### L4. Style the page (loose step)
- Goal: nothing on the page competes with the state and the buttons.
- Criteria: one accent colour; no animation; no decoration without a function; type that is easy to read; clear space between the four parts.
- Output: the same HTML file.
- Post: The CSS holds one accent colour and no `animation`, `@keyframes` or `transition`.
- Next: S2 in [SKILL](SKILL.md).

## Reply

Used by S3. The user clicks through the page when they have time.

- "Wait, that shouldn't be possible" or "I assumed X would be different" names a fault in the
  idea, which is what the prototype is for. It belongs in the Verdict. Do not correct the
  prototype for it.
- A request for a new action or a new scenario is a change request.

## Fold

Used by S5. The decision is the validated Core: lift it into the real module. The Shell stays
on the `scratch/<slug>` branch, where the file still runs by double-click. You MUST NOT put the
Shell into production: it is made for a person who clicks by hand.
