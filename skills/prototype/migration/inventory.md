# prototype: inventory

Source: `SKILL.md`, `LOGIC.md` and `UI.md` at `pre-migration`. The two reference files hold
steps of the process, so they are part of the skill and are inventoried too. Types: action,
condition, constraint, fact, judgment, noise. Mechanisms (S5): delete, script, enforce,
strict step, loose step, reference, definition.

A markdown link in a statement is written as its text only (`LOGIC.md`, `SKILL`), because a
test resolves every link in this folder. No other word of a statement is changed.

Destinations without a file name are in `SKILL.md`. Steps L1 to L4 and the sections "Core
shapes", "Page layout", "Reply" and "Fold" of the Logic branch are in `LOGIC.md`. Steps U1 to
U5 and the sections "Switcher", "Reply" and "Fold" of the UI branch are in `UI.md`.

## S3 and S5. Statements of `SKILL.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| I1 | 1-10 | Front matter and title. | fact | unchanged | front matter |
| I2 | 12 | A prototype is **throwaway code that answers a question**. | fact | definition | Definitions "Prototype", "Question" |
| I3 | 12 | The question decides the shape. | fact | definition | Definitions "Prototype", "Kind"; S1 Next |
| I4 | 14, 23 | Headings: "Pick a branch", "Rules that apply to both". | noise | delete | replaced by the titles of S1 and S2; nothing in the repository cites them |
| I5 | 16 | Identify which question is being answered, using the user's prompt, the surrounding code, | action | strict step | S1.1, S1.2, S1.3 |
| I6 | 16 | or by asking if the user is around: | condition | strict step | S1.4, Definitions "Attended" |
| I7 | 18 | **"Does this logic / state model feel right?"** → LOGIC.md. | condition | strict step | Definitions "Kind"; S1 Next |
| I8 | 18 | Build a single shareable HTML file (free-play buttons plus tabbed guided walkthroughs) that pushes the state machine through cases that are hard to reason about on paper, and that a non-developer can drive. | action | reference | Definitions "Kind" (summary); L3, "Page layout" |
| I9 | 19 | **"What should this look like?"** → UI.md. | condition | strict step | Definitions "Kind"; S1 Next |
| I10 | 19 | Generate several radically different UI variations on a single route, switchable via a URL search param and a floating bottom bar. | action | reference | Definitions "Kind" (summary), "Variant"; U3, U4, U5 |
| I11 | 21 | If the question is genuinely ambiguous and the user isn't reachable, default to whichever branch better matches the surrounding code (a backend module → logic; a page or component → UI) | condition | strict step | S1.5, Definitions "Default Kind", "Attended" |
| I12 | 21 | and state the assumption at the top of the prototype. | action | strict step | S1.6; L1.2; U2.6 |
| I13 | 25 | **Throwaway from day one, and clearly marked as such.** | constraint | definition | Definitions "Prototype", "Marked"; S2 Post "Place" |
| I14 | 25 | Locate the prototype code close to where it will actually be used (next to the module or page it's prototyping for) so context is obvious, | constraint | strict step | S2 Post "Place" |
| I15 | 25 | but name it so a casual reader can see it's a prototype, not production. | constraint | definition | Definitions "Marked"; S2 Post "Place" |
| I16 | 25 | For throwaway UI routes, obey whatever routing convention the project already uses; don't invent a new top-level structure. | constraint | reference | U1.6, U1 Constraints |
| I17 | 26 | **Trivial to run.** | constraint | strict step | S2 Post "Start" |
| I18 | 26 | A UI prototype starts from one command in the project's task runner: `pnpm <name>`, `python <path>`, `bun <path>`, etc. | constraint | strict step | S2 Post "Start" |
| I19 | 26 | A logic demo is a single HTML file the user double-clicks. | constraint | strict step | S2 Post "Start" |
| I20 | 26 | Either way, no thinking required to start it. | noise | delete | restates I17 |
| I21 | 27 | **No persistence by default.** State lives in memory. | constraint | strict step | S2 Post "Memory" |
| I22 | 27 | Persistence is the thing the prototype is _checking_, not something it should depend on. | noise | delete | the reason for I21; it holds no action |
| I23 | 27 | If the question explicitly involves a database, hit a scratch DB or a file under the scratch root, named as `scratch` prescribes. | condition | strict step | S2 Post "Memory" |
| I24 | 28 | **Skip the polish.** No tests, no error handling beyond what makes the prototype _runnable_, no abstractions. | constraint | strict step | S2 Post "No polish" |
| I25 | 28 | The point is to learn something fast. | noise | delete | the reason for I24 |
| I26 | 29 | **Surface the state.** After every action (logic) or on every variant switch (UI), print or render the full relevant state so the user can see what changed. | constraint | strict step | S2 Post "Shown", Definitions "State" |
| I27 | 30 | **Capture it when done.** | action | strict step | S4 |
| I28 | 30 | Fold any validated decision into the real code, | action | strict step | S5.1 |
| I29 | 30 | then capture the prototype itself as a **primary source**: commit it to a `scratch/<slug>` branch (`branching`), out of main, | action | strict step (enforcement candidate) | S4.3, S4 Constraints |
| I30 | 30 | and leave a context pointer to that branch on the implementation issue. | action | strict step | S4.1, Definitions "Issue"; DONE |
| I31 | 30 | Capture the answer too (the verdict and the question it settled) in the issue or a commit. | action | strict step | S4.1, S4.2, Definitions "Answer", "Verdict" |
| I32 | 30 | The main branch keeps only the validated decision. | constraint | strict step (enforcement candidate) | S4 Constraints, S5.2, S5 Post |
| I33 | implicit | Check the finished prototype against the rules for both branches before the hand-over. | action | strict step | S2 |
| I34 | implicit | Hand the prototype over and wait for the reply (the original states this in `LOGIC.md` 45 and `UI.md` 87 only). | action | strict step | S3 |
| I35 | implicit | When the user comes back with a verdict on a prototype that exists, continue at the capture. | condition | strict step | S1 Next row 1 |
| I36 | implicit | Pick the branch that the question fits, when it fits one. | action | strict step | S1.3 |

## S3 and S5. Statements of `LOGIC.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| IL1 | 1, 7, 9, 13, 26, 43, 47, 51 | Title and headings. | fact | strict step | title; titles of L1, L2, L3, S3, S4; Constraints |
| IL2 | 3 | A single, self-contained HTML file (a **shareable demo**) that lets anyone drive a state model by clicking buttons. | fact | reference | intro |
| IL3 | 3 | Use this when the question is about **business logic, state transitions, or data shape**: the kind of thing that looks reasonable on paper but only feels wrong once you push it through real cases. | condition | reference | intro |
| IL4 | 5 | Because it's one file with nothing to install, you can hand it to a non-developer (a designer, a PM, a domain expert) and let them feel the model for themselves. | fact | reference | paragraph under "Page layout" |
| IL5 | 5 | So it speaks their language, not the code's. | constraint | strict step | L3.4, Definitions "Domain language" |
| IL6 | 11 | Before writing code, write down what state model and what question you're prototyping. | action | strict step | L1 Pre, L1.1 |
| IL7 | 11 | One paragraph, at the top of the demo (in a visible intro, not just a comment). | constraint | strict step | L1.1, L3.3 |
| IL8 | 11 | Make the question explicit so it can be checked later. | constraint | strict step | L1 Post |
| IL9 | 15 | Put the actual logic (the bit that's answering the question) in a single `<script>` block written as a small, pure module that could be lifted out and dropped into the real codebase later. | action | strict step | L2.2, Definitions "Core"; paragraph under "Core shapes" |
| IL10 | 15 | The page around it is throwaway; this module isn't. | fact | reference | Definitions "Shell"; paragraph under "Core shapes" |
| IL11 | 17 | The right shape depends on the question: | fact | strict step | L2.1 |
| IL12 | 19 | **A pure reducer**: `(state, action) => state`. Good when actions are discrete events and state is a single value. | fact | reference | "Core shapes" row 1 |
| IL13 | 20 | **A state machine**: explicit states and transitions. Good when "which actions are even legal right now" is part of the question. | fact | reference | "Core shapes" row 2 |
| IL14 | 21 | **A small set of pure functions** over a plain data type. Good when there's no implicit current state, just transformations. | fact | reference | "Core shapes" row 3 |
| IL15 | 22 | **A class or module with a clear method surface** when the logic genuinely owns ongoing internal state. | fact | reference | "Core shapes" row 4 |
| IL16 | 24 | Pick whichever shape best fits the question being asked, *not* whichever is easiest to wire to a page. | judgment | strict step | L2.1, L2 Constraints |
| IL17 | 24 | Keep it pure: no DOM, no `document`, no button handlers reaching inside it. | constraint | strict step | L2 Constraints, L2 Post |
| IL18 | 24 | The page calls into it; nothing flows the other direction. | constraint | strict step | L2 Constraints |
| IL19 | 24 | This is what makes the prototype useful past its own lifetime: once the question's answered, the validated reducer / machine / function set lifts into the real module on its own. | fact | reference | paragraph under "Core shapes"; "Fold" |
| IL20 | 28 | One file, plain HTML/CSS/JS: no framework, no bundler, no server, everything inline so it opens by double-click and survives being emailed around. | constraint | strict step | L3.1, L3 Constraints, L3 Post; paragraph under "Page layout" |
| IL21 | 28 | Anyone should be able to run it by opening it. | noise | delete | restates IL20 and I19 |
| IL22 | 30 | Write it for a non-developer. Every label is in **domain language**, not code: buttons and state read like the business, not the reducer. | constraint | strict step | L3.4, Definitions "Domain language" |
| IL23 | 30 | Explain in plain words what's happening. | action | strict step | L3.5 |
| IL24 | 32 | Lay it out with a clean hierarchy, top to bottom: | action | strict step | L3.2 |
| IL25 | 34 | **Title and one-line explanation** of what this demo lets you explore (the question from step 1). | fact | reference | "Page layout" part 1 |
| IL26 | 35 | **Current state**: the full relevant state, rendered as a readable panel (labelled fields, not a raw JSON dump), re-rendered after every click so the change is visible. | fact | reference | "Page layout" part 2 |
| IL27 | 35 | Where it helps a non-developer follow, call out what just changed. | condition | reference | "Page layout" part 2 |
| IL28 | 36 | **Free-play buttons**: one button per action, always available, so anyone can poke at the model in any order. Each click dispatches its action and re-renders the state. | fact | reference | "Page layout" part 3 |
| IL29 | 37 | **Guided walkthroughs**: a set of **scenarios**, one per tab. Each tab holds a short plain-language description of the scenario (the situation it sets up and what to watch for) and underneath it, the ordered **buttons to press** for that scenario. Each step is a real button: clicking it performs that action and moves to the next step. Starting a walkthrough resets to a known initial state so the scenario runs the same way every time. | fact | reference | "Page layout" part 4; Definitions "Scenario" |
| IL30 | 39 | Choose scenarios that demonstrate the awkward cases, the ones hard to reason about on paper: the happy path, a tricky edge case, an attempt at something that should be illegal. | judgment | strict step | L3.6, L3 Post; last line under "Page layout" |
| IL31 | 41 | Keep it beautiful but restrained: clean typography, generous spacing, one accent colour. | judgment | loose step | L4 Goal, Criteria, Post |
| IL32 | 41 | No animations, no gimmicks: nothing that competes with the state and the buttons. | constraint | loose step | L4 Goal, Criteria, Post |
| IL33 | 45 | Send them the file, or open it for them. | action | strict step | S3.1 |
| IL34 | 45 | They'll click through the walkthroughs and free-play whenever they get to it; | fact | strict step | S3.3; "Reply" |
| IL35 | 45 | the interesting moments are when they say "wait, that shouldn't be possible" or "huh, I assumed X would be different"; those are the bugs in the _idea_, which is the whole point. | fact | reference | "Reply" |
| IL36 | 45 | If they want new actions or a new scenario, add them. | condition | strict step | S3 Next row 2; L2.3, L3.7; "Reply" |
| IL37 | 45 | Prototypes evolve. | noise | delete | the reason for IL36 |
| IL38 | 49 | Once the prototype has answered its question, capture the answer, then capture the prototype the way the SKILL describes. | action | strict step | S4 Pre, S4.1 to S4.3 |
| IL39 | 49 | The logic-specific mapping: the validated reducer / machine / function set lifts into the real module (the decision, absorbed); | fact | reference | "Fold" |
| IL40 | 49 | the HTML shell rides along to the throwaway branch that keeps the prototype as a primary source, and being one self-contained file, it stays trivially re-runnable there. | fact | reference | "Fold" |
| IL41 | 53 | **Don't generalise.** No "what if we wanted to support X later." | constraint | strict step | L2 Constraints |
| IL42 | 54 | **Don't ship the HTML shell into production.** The page is optimised for being clicked through by hand. The logic module behind it is the bit worth keeping. | constraint | reference (enforcement candidate) | "Fold" |

## S3 and S5. Statements of `UI.md`

| ID | Line | Statement | Type | Mechanism | Destination |
|---|---|---|---|---|---|
| IU1 | 1, 11, 17, 25, 27, 37, 47, 68, 85, 89, 96 | Title and headings. | fact | strict step | title; Definitions "Sub-shape A", "Sub-shape B"; titles of U1 to U5, S3, S4, S5; Constraints |
| IU2 | 3 | Generate **several radically different UI variations** on a single route, switchable from a floating bottom bar. | action | reference | intro; U3, U4, U5 |
| IU3 | 3 | The user flips between variants in the browser, picks one (or steals bits from each), then throws the rest away. | fact | reference | intro; "Reply"; "Fold" |
| IU4 | 5 | If the question is about logic/state rather than what something looks like, this is the wrong branch. Use LOGIC.md. | condition | strict step | U1 Next row 1 |
| IU5 | 7 | Two sub-shapes: strongly prefer sub-shape A | constraint | strict step | U1.2, U1.4 |
| IU6 | 9 | A UI prototype is much easier to judge when it's **butting up against the rest of the app**: real header, real sidebar, real data, real density. A throwaway route on its own is a vacuum: every variant looks fine in isolation. | fact | reference | paragraph under U1 |
| IU7 | 9 | Default to sub-shape A whenever there's a plausible existing page to host the variants. | condition | strict step | U1.2, Definitions "Host page" |
| IU8 | 9 | Only reach for sub-shape B if the prototype genuinely has no nearby home. | condition | strict step | U1.5, Definitions "Sub-shape B" |
| IU9 | 13 | The route already exists. Variants are rendered **on the same route**, gated by a `?variant=` URL search param. | fact | definition | Definitions "Sub-shape A"; U4.1 |
| IU10 | 13 | The existing data fetching, params, and auth all stay. Only the rendering swaps. | constraint | definition | Definitions "Sub-shape A"; U4.4 |
| IU11 | 13 | This is the default; pick it unless there's a specific reason not to. | condition | strict step | U1.2 to U1.5 |
| IU12 | 15 | If the prototype is for something that doesn't yet have a page but *would naturally live inside one* (a new section of the dashboard, a new card on the settings screen, a new step in an existing flow), it's still sub-shape A. | condition | definition | Definitions "Host page"; paragraph under U1 |
| IU13 | 15 | Mount the variants inside the host page. | action | reference | paragraph under U1 |
| IU14 | 19 | Only use this when the thing being prototyped genuinely has no existing page to live inside (e.g. an entirely new top-level surface, or a flow that can't be embedded anywhere sensible). | condition | strict step | U1.5, Definitions "Sub-shape B"; paragraph under U1 |
| IU15 | 21 | Create a **throwaway route** following whatever routing convention the project already uses. | action | strict step | U1.6 |
| IU16 | 21 | Don't invent a new top-level structure. | constraint | strict step | U1 Constraints |
| IU17 | 21 | Name it so it's obviously a prototype (e.g. include the word `prototype` in the path or filename). | constraint | strict step | U1 Constraints; `SKILL.md` Definitions "Marked" |
| IU18 | 21 | Same `?variant=` pattern. | fact | strict step | U4.5 |
| IU19 | 23 | Before committing to sub-shape B, sanity-check: is there really no existing page this could be embedded in? | action | strict step | U1.3, U1.4, U1.5 |
| IU20 | 23 | An empty route hides design problems that a populated one would expose. | fact | reference | paragraph under U1 |
| IU21 | 29 | Default to **3 variants**. | fact | definition | Definitions "N"; U2.1 |
| IU22 | 29 | More than 5 stops being radically different and starts being noise, so cap there. | constraint | definition | Definitions "N"; U2.3 |
| IU23 | 31, 33 | Write down the plan in one line, in the prototype's location or a top-of-file comment: "Three variants of the settings page, switchable via `?variant=`, on the existing `/settings` route." | action | strict step | U2.5, U2 Post; example under U2 |
| IU24 | 35 | This works whether the user is here to push back or not. | noise | delete | the reason for IU23 |
| IU25 | 39 | Draft each variant. Hold each one to: | action | strict step | U3.1 |
| IU26 | 41 | The page's purpose and the data it has access to. | constraint | strict step | U3 Constraints |
| IU27 | 42 | The project's component library / styling system (TailwindCSS, shadcn, MUI, plain CSS, whatever). | constraint | strict step | U3 Constraints |
| IU28 | 43 | A clear exported component name, e.g. `VariantA`, `VariantB`, `VariantC`. | constraint | strict step | U3.1; `SKILL.md` Definitions "Variant" |
| IU29 | 45 | Variants must be **structurally different**: different layout, different information hierarchy, different primary affordance, not just different colours. | constraint | definition | Definitions "Structurally different"; U3 Post |
| IU30 | 45 | Three slightly-tweaked card grids isn't a UI prototype, it's wallpaper. | noise | delete | an example of IU29 |
| IU31 | 45 | If two drafts come out too similar, redo one with explicit "do not use a card grid" guidance. | condition | strict step | U3.3, U3.4, U3.5, U3 Constraints |
| IU32 | 49-62 | Create a single switcher component on the route: (the `tsx` block) | action | strict step | U4.1, U4.2, U4.3; pseudo-code under U4 |
| IU33 | 64 | For sub-shape A (existing page): keep all the existing data fetching above the switcher; only the rendered subtree changes per variant. | condition | strict step | U4.4 |
| IU34 | 66 | For sub-shape B (new page): the throwaway route under `/prototype/<name>` mounts the same switcher. | condition | strict step | U4.5; line under the pseudo-code |
| IU35 | 70, 76 | A small fixed-position bar at the bottom-centre of the screen with three pieces: (and the label "Behaviour:") | fact | reference | "Switcher" |
| IU36 | 72-74 | **Left arrow**: cycles to the previous variant (wraps around). **Variant label**: shows the current variant key and, if the variant exports a name, that name too. e.g. `B (Sidebar layout)`. **Right arrow**: cycles forward (wraps around). | fact | reference | "Switcher" table |
| IU37 | 78 | Clicking an arrow updates the URL search param (use the framework's router, e.g. `router.replace` on Next, `navigate` on React Router, etc) so the variant is shareable and reload-stable. | constraint | reference | "Switcher" behaviour 1; U5 Post |
| IU38 | 79 | Keyboard: `←` and `→` arrow keys also cycle. Don't intercept arrow keys when an `<input>`, `<textarea>`, or `[contenteditable]` is focused. | constraint | reference | "Switcher" behaviour 2; U5 Post |
| IU39 | 80 | Visually distinct from the page (e.g. high-contrast pill, subtle shadow) so it's obviously not part of the design being evaluated. | constraint | reference | "Switcher" behaviour 3 |
| IU40 | 81 | Hidden in production builds: gate on `process.env.NODE_ENV !== 'production'` or an equivalent check, so a stray prototype merge can't ship the bar to users. | constraint | reference | "Switcher" behaviour 4; U5 Post |
| IU41 | 83 | Put the switcher in a single shared component so both sub-shapes can reuse it. Locate it wherever shared UI lives in the project. | action | strict step | U5.1, U5 Constraints; "Switcher" |
| IU42 | 87 | Surface the URL (and the `?variant=` keys). | action | strict step | S3.2 |
| IU43 | 87 | The user will flip through whenever they get to it. | fact | strict step | S3.3; "Reply" |
| IU44 | 87 | The interesting feedback is usually **"I want the header from B with the sidebar from C"**, which is the actual design they want. | fact | reference | "Reply" |
| IU45 | 91 | Once a variant has won, capture the answer (which variant and why), then capture the prototype the way the SKILL describes. | action | strict step | S4 Pre, S4.1 to S4.3; last line of "Reply" |
| IU46 | 91 | Fold the winner into the real code and move the rest onto the throwaway branch, not into main: | action | strict step | S5.1, S5.2; "Fold" |
| IU47 | 93 | **Sub-shape A**: fold the winner into the existing page; drop the losing variants and the switcher from main. | condition | reference | "Fold" row A |
| IU48 | 94 | **Sub-shape B**: promote the winning variant to a real route; drop the throwaway route and the switcher from main. | condition | reference | "Fold" row B |
| IU49 | 98 | **Variants that differ only in colour or copy.** That's a tweak, not a prototype. Real variants disagree about structure. | constraint | strict step | U3 Constraints |
| IU50 | 99 | **Sharing too much code between variants.** A shared `<Header>` is fine; a shared `<Layout>` defeats the point. Each variant should be free to throw out the layout. | constraint | strict step | U3 Constraints |
| IU51 | 100 | **Wiring variants to real mutations.** Read-only prototypes are fine. If a variant needs to mutate, point it at a stub: the question is "what should this look like", not "does the backend work". | constraint | strict step (enforcement candidate) | U3 Constraints |
| IU52 | 101 | **Promoting the prototype directly to production.** Rewrite it properly when you fold it in. | constraint | reference (enforcement candidate) | "Fold" |

No statement is a group of deterministic commands, so S5 assigned no script and S6 wrote
none. The git commands in S4 and S5 are single existing commands and stay inline.

Enforcement candidates (no hook exists; the constraint stays in its step until one does):
I29 and I32 (the prototype never reaches main), IL42 and IU52 (prototype code never reaches
production), IU51 (a variant never calls a real mutation).

## S4. Marks, questions and the answers used

`owner` chose "propose, then review": each answer below is a proposal that the new skill
uses. An answer marked **repo** is settled by a file in this repository.

| Mark | ID | Problem | Question | Options | Used |
|---|---|---|---|---|---|
| M1 | I6, I11 | R5: "if the user is around", "isn't reachable" have no test | What shows that the user can be asked? | (a) a user message started this turn; (b) ask, and treat silence as absent | (a), as "Attended". **repo**: `scratch/SKILL.md` and `ship/SKILL.md` call a turn without a user "unattended" |
| M2 | I11 | R6: "genuinely ambiguous" | When is the question ambiguous? | (a) it fits both branches or neither; (b) the agent's judgment | (a) |
| M3 | I11 | no "otherwise" branch | What if the code is neither a backend module nor a page or component? | (a) STOP; (b) Logic | (a) |
| M4 | I6 | no "otherwise" branch | What if the user is asked and gives no branch? | (a) STOP and wait; (b) pick the Default Kind | (a) |
| M5 | I14 | R6: "close to where it will actually be used" | How close? | (a) beside the module or page, as the parenthesis of I14 says, or where `UI.md` puts the route and the switcher; (b) anywhere in the same package | (a). **repo**: `scratch/SKILL.md` 31 ("beside the code it prototypes") |
| M6 | I15 | R6: "a casual reader can see" | What makes the name show it? | (a) the path contains the word `prototype`; (b) any name the agent finds clear | (a). **repo**: `UI.md` 21 gives this as its example |
| M7 | I18 | R6: "etc." | Are the three commands a closed list? | (a) examples; the rule is one command in the project's task runner; (b) a closed list | (a) |
| M8 | I23 | R6: "explicitly involves a database" | When does it? | (a) the Question names a database; (b) the code under prototype uses one | (a) |
| M9 | I26 | R5: "the full relevant state" | Which state is relevant? | (a) Logic: every field of the model; UI: the key and name of the current variant, which the switcher label shows (`UI.md` 73); (b) the agent chooses for each prototype | (a), as "State" |
| M10 | I28, I29, IL38, IU45, IU46 | conflict: `SKILL.md` 30 folds first and captures the answer last; `LOGIC.md` 49 and `UI.md` 91 capture the answer first | In which order do capture and fold run? | (a) answer and prototype to `scratch/<slug>` first, then fold and remove; (b) fold first, as `SKILL.md` 30 orders | (a): the end state is the same, and nothing is removed before it is committed |
| M11 | I30, I31 | R5 and no "otherwise": "the implementation issue" | Which issue, and what if there is none? | (a) the file in `docs/issues/` under which the decision is implemented; without one, the Answer goes in the commit (I31 allows "or a commit") and the final report is the pointer; (b) without one, STOP; (c) without one, create an issue | (a). **repo**: `AGENTS.md`, "Issues are markdown in `docs/issues/`" |
| M12 | I28 | no "otherwise" branch: "any validated decision" | What if the verdict validates no decision? | (a) capture the prototype and the answer, fold nothing, remove the prototype from the feature branch; (b) STOP | (a) |
| M13 | I27 | R5: "when done" | When is the prototype done? | (a) when the user gives a verdict; (b) when the prototype runs | (a). **repo**: `LOGIC.md` 49, `UI.md` 91 |
| M14 | I34 | no "otherwise" branch | What if the reply is neither a verdict nor a change request? | (a) STOP; (b) ask again | (a) |
| M15 | IL36 | R9: the change loop has no maximum, and only `LOGIC.md` states it | How many change rounds, and for which branch? | (a) both branches, 5 rounds; (b) Logic only, 5 rounds, a UI change request is a STOP; (c) both branches, 3 rounds | (a): a STOP on an ordinary change request would be a regression |
| M16 | I33 | R9: the check has a correction loop | How many corrections? | (a) 3; (b) 1; (c) none, a failed check is a STOP | (a), as in the pilot |
| M17 | IL8 | R6: "explicit so it can be checked later" | What makes the question explicit? | (a) the paragraph states it in one sentence; (b) the paragraph also states the expected answer | (a) |
| M18 | IL16 | R6: "best fits the question" | What decides the fit? | (a) the "Pick it when" column of "Core shapes", which is the text of lines 19 to 22; (b) the agent's judgment | (a) |
| M19 | IL23 | R6: "explain in plain words what's happening" | Where, and how much? | (a) one line of plain words beside each of the four parts; (b) one paragraph at the top | (a) |
| M20 | IL27 | R6: "where it helps" | When is the change called out? | (a) always: highlight each field the last click changed; (b) never; (c) only when more than one field changed | (a) |
| M21 | IL30 | R5: "the awkward cases" has no count | How many scenarios? | (a) at least three: the happy path, one edge case, one illegal attempt; (b) exactly three | (a) |
| M22 | IL31, IL32 | R6: "beautiful but restrained", "clean", "generous", "gimmicks" | What can be checked? | (a) a loose step: the goal, five criteria, and a Post on the two that a search can check (one accent colour, no animation); (b) delete the untestable words | (a). "No animations" is read to include CSS `transition` |
| M23 | IL33 | two valid actions: "send them the file, or open it" | Which one? | (a) either; (b) always send the path | (a) |
| M24 | IU7, IU8, IU11, IU14 | R6: "plausible", "genuinely", "nearby home", "a specific reason", "sensible" | When is it sub-shape B? | (a) only when no existing page holds or would hold the thing, after the second look of IU19; (b) the agent's judgment | (a), as "Host page" |
| M25 | IU21 | R5: "several" has no lower bound, and the default has no exception | What sets N? | (a) the user's number, else 3, never below 2; (b) the user's number, else 3, never below 3 | (a) |
| M26 | IU22 | no "otherwise" branch | What if the user asks for more than 5? | (a) N is 5, and the plan line says so; (b) STOP | (a) |
| M27 | IU29, IU31 | R5 and R6: "structurally different", "too similar" | When are two variants different enough? | (a) they differ in layout, in information hierarchy and in primary affordance, all three as line 45 lists them; (b) they differ in at least one of the three | (a) |
| M28 | IU31 | R9: the redo loop has no maximum | How many redos? | (a) 3, then STOP; (b) 1; (c) 3, then hand over and name the similar pair | (a) |
| M29 | IU15, IU16, IU34 | conflict: "don't invent a new top-level structure" and "the throwaway route under `/prototype/<name>`" | Where does a sub-shape B route go? | (a) where the routing convention puts a route, with `prototype` in the path; `/prototype/<name>` only where the convention allows it; (b) always `/prototype/<name>` | (a): the convention is stated twice (`SKILL.md` 25, `UI.md` 21) |
| M30 | IU27, IU37 | R6: "whatever", "etc" | Are the named libraries and routers closed lists? | (a) examples; (b) closed lists | (a) |
| M31 | IU39 | R6: "visually distinct", "subtle" | What is checked? | (a) a yes/no question: can the user see that the bar is not part of the design; the pill and shadow stay as an example; (b) a fixed style | (a) |
| M32 | IU52 | R6: "properly" | What does the rewrite have to meet? | (a) the project's rules for production code; the "No polish" line no longer applies; (b) copy the winner as it is | (a) |
| M33 | I32, IU46 to IU48 | R4: "main", "the main branch", "real code" | On which branch does the fold happen? | (a) on the feature branch that `branching` prescribes; "main" stays the name of the branch the prototype must not reach; (b) on main | (a). **repo**: `branching/SKILL.md` section 4 |
| M34 | I3, I7, I9, I11 | R4: "branch" names the Logic or UI choice and also a git branch | Which word names the choice? | (a) "Kind" for the choice, "branch" for git only; (b) "Branch" with a capital letter for the choice | (a) |
| M35 | IL9, IL10 | R4: "module" names the `<script>` block and also a module of the real code | Which word names the block? | (a) "Core" for the block and "Shell" for the page around it, "module" for real code only; (b) "Module" with a capital letter | (a) |

## Compact pass

The Definitions headings are gone; the terms sit under the title of each file.
- Written out where used: "Question", "Attended" and "Default Kind" (S1), "Marked" and "State" (S2 Post), "Answer" and "Issue" (S4).
- `LOGIC.md`: "Core shapes" is in L2.1, "Page layout" in L3.2 to L3.4, "Domain language" in L3.6, "Scenario" in L3.2.
- `UI.md`: "N" is in U2.1, "Variant" in U3.1, the section "Switcher" in U5.
- S3 Post now names a Verdict or a change request, so any other reply is STOP and does not fall through to S4.
- Carried by the loop default (3, then STOP): the corrections in S2 and the redrafts in U3. S3 keeps its own 5.

## Fresh-reader check (S8.3)

An agent that knew only the skill text found these. Corrected, unless marked open.

- a change to an older prototype went to L1, whose Pre was false
- a field named `document` failed L2
