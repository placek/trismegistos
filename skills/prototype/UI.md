# UI Prototype

Reached from S1 of [SKILL](SKILL.md) when the Kind is UI. The Prototype is N Variants on
one route. The user switches between them with a floating bottom bar, picks one or takes
parts of several, and the rest is thrown away.

The terms with a capital letter are in the Definitions below or in those of
[SKILL](SKILL.md). The Post lines of S2 there bind each step here. Steps U1 to U5 build the
Variants and hand back to S2.

## Definitions
- "N": the number of Variants. The default is 3, the minimum is 2, the maximum is 5.
- "Host page": an existing page in which the thing you prototype appears, or would appear once it is built.
- "Sub-shape": A or B, below. U1 picks one.
- "Sub-shape A": the Variants render on the route of the Host page. Its data fetching, params and auth stay. Only the rendering changes.
- "Sub-shape B": the Variants render on a new throwaway route, because no Host page exists.
- "Structurally different": two Variants differ in layout, in information hierarchy and in primary affordance.
- "Switcher": the floating bar of U5.

## Steps

### U1. Pick the Sub-shape
- Pre: S1 chose UI.
- Do:
  1. List the existing pages of the project's routes.
  2. If one of them is a Host page, pick Sub-shape A.
  3. If none is a Host page, check once more: can a listed page embed the thing?
  4. If one can, pick Sub-shape A with that page as the Host page.
  5. If none can, pick Sub-shape B and write the reason in one sentence.
  6. If you picked Sub-shape B, create the throwaway route where the project's routing convention puts a route.
- Constraints:
  - You MUST NOT invent a new top-level structure for the route.
  - The path or file name of a Sub-shape B route MUST contain the word `prototype`.
- Post: One Sub-shape is picked. Sub-shape A names its Host page. Sub-shape B has its reason.
- Next:
  | Result | Go to |
  |---|---|
  | The Question is about logic or state, not about what something looks like | L1 in [LOGIC.md](LOGIC.md) |
  | Post is true | U2 |
  | Anything else | STOP |

Why Sub-shape A is the default: a Variant is easier to judge beside the rest of the app (the
real header, sidebar, data and density). On an empty route each Variant looks fine, and the
design problems that a populated page would show stay hidden. A new section of the
dashboard, a new card on the settings screen and a new step in an existing flow all have a
Host page: mount the Variants inside it. An entirely new top-level surface has none.

### U2. State the plan
- Pre: U1 Post is true.
- Do:
  1. Set N to 3.
  2. If the user asked for a number of Variants, set N to that number.
  3. If N is above 5, set N to 5.
  4. If N is below 2, set N to 2.
  5. Write the plan in one line, in the Prototype's location or in a comment at the top of the file.
  6. If S1 recorded an assumption, write it beside the plan.
- Post: The plan line exists. It names N, the route and the `?variant=` param.
- Next: Post is true → U3. Anything else → STOP.

A plan line: "Three variants of the settings page, switchable via `?variant=`, on the
existing `/settings` route."

### U3. Draft the Variants
- Pre: U2 Post is true, or S3 sent you here with a change request.
- Do:
  1. Draft each Variant that does not exist yet, up to N, as one exported component with a clear name (`VariantA`).
  2. If S3 sent you here, apply the requested change to the Variants.
  3. Compare each pair of Variants.
  4. If a pair is not Structurally different, draft one of the two again without the layout of the other.
  5. After each new draft of sub-step 4, do sub-step 3 again.
- Constraints:
  - Each Variant MUST serve the purpose of the page and use only the data the page has.
  - Each Variant MUST use the component library and styling system of the project (examples: TailwindCSS, shadcn, MUI, plain CSS).
  - Variants MUST NOT differ only in colour or copy.
  - Variants MAY share a small component such as `<Header>`. They MUST NOT share a `<Layout>`: each Variant is free to discard the layout.
  - A Variant MUST NOT call a real mutation. If a Variant has to mutate, point it at a stub.
  - You MUST NOT do sub-step 4 more than 3 times.
- Post: N Variants exist, and each pair is Structurally different.
- Next: Post is true → U4. Anything else → STOP.

### U4. Wire the Variants
- Pre: U3 Post is true.
- Do:
  1. Read the `variant` search param on the route, with the first Variant as the default.
  2. Render the Variant that the param names.
  3. Render the Switcher after the Variant.
  4. If the Sub-shape is A, keep all existing data fetching above the code of sub-steps 1 to 3.
  5. If the Sub-shape is B, mount the same code on the throwaway route of U1.
- Post: The code of the route renders one Variant for each `?variant=` key, and the first Variant for no key.
- Next: Post is true → U5. Anything else → STOP.

Pseudo-code. Adapt it to the project's framework:

```tsx
const variant = searchParams.get('variant') ?? 'A';
return (
  <>
    {variant === 'A' && <VariantA {...data} />}
    {variant === 'B' && <VariantB {...data} />}
    {variant === 'C' && <VariantC {...data} />}
    <PrototypeSwitcher variants={['A','B','C']} current={variant} />
  </>
);
```

Where the project's routing convention allows it, a Sub-shape B route is `/prototype/<name>`.

### U5. Build the Switcher
- Pre: U4 Post is true.
- Do:
  1. Write the Switcher as one shared component, in the place where the project keeps shared UI.
  2. Give it the three parts and the four behaviours of "Switcher".
- Constraints: The file name of the Switcher MUST contain the word `prototype`.
- Post: Each arrow and each arrow key changes the `?variant=` param in the URL. A reload keeps the Variant. A production build hides the Switcher.
- Next: Post is true → S2 in [SKILL](SKILL.md). Anything else → STOP.

## Switcher

A small bar in a fixed position at the bottom centre of the screen. Both Sub-shapes use the
same component.

| Part | Function |
|---|---|
| Left arrow | Goes to the previous Variant, and wraps around. |
| Variant label | Shows the key of the current Variant. If the Variant exports a name, the label shows that name too: `B (Sidebar layout)`. |
| Right arrow | Goes to the next Variant, and wraps around. |

Behaviour:

- A click on an arrow updates the URL search param through the router of the framework
  (`router.replace` on Next, `navigate` on React Router). This makes the Variant shareable,
  and a reload keeps it.
- The `←` and `→` keys also go to the previous and next Variant. The Switcher MUST NOT take
  an arrow key while an `<input>`, a `<textarea>` or a `[contenteditable]` has the focus.
- The Switcher looks different from the page (example: a high-contrast pill with a subtle
  shadow), so the user can see that it is not part of the design.
- The Switcher is hidden in production builds: gate it on
  `process.env.NODE_ENV !== 'production'` or the equivalent check of the project. A
  Prototype that is merged by accident then cannot show the bar to users.

## Reply

Used by S3. The user switches between the Variants when they have time.

- A reply that picks one Variant is a Verdict.
- A reply that takes parts of several Variants ("I want the header from B with the sidebar
  from C") is also a Verdict. It names the design the user wants.
- A reply that asks for a changed or a new Variant is a change request. N stays at 5 or
  below.

The Answer of S4 names the Variant that won and why.

## Fold

Used by S5. The winner is the design that the Verdict names.

| Sub-shape | Fold | Remove from the feature branch |
|---|---|---|
| A | Write the winner into the Host page. | The Variants that lost, and the Switcher. |
| B | Promote the winner to a real route. | The throwaway route, and the Switcher. |

- You MUST NOT promote the Prototype code directly to production. Write the winner again as
  production code when you fold it: the rules of the project apply to it, and the "No
  polish" line of S2 does not.
- The Variants that lost and the Switcher stay on the `scratch/<slug>` branch (S4), not on
  main.
