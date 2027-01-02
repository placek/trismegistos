# UI prototype

Reached from S1 of [SKILL](SKILL.md) when the Kind is UI. The prototype is 2 to 5 variants on
one route. The user switches between them, picks one or takes parts of several, and the rest
is thrown away. The Post lines of S2 there bind each step here.

- "Host page": an existing page in which the thing you prototype appears, or would appear once it is built.
- "Sub-shape A": the variants render on the route of the host page. Its data fetching, params and auth stay. Only the rendering changes.
- "Sub-shape B": the variants render on a new throwaway route, because no host page exists.
- "Structurally different": two variants differ in layout, in information hierarchy and in primary affordance.
- "Switcher": the floating bar of U5.

### U1. Pick the sub-shape
1. List the existing pages of the project's routes.
2. If one of them is a host page, pick sub-shape A.
3. If none is, check once more. If a listed page can embed the thing, pick sub-shape A with that page.
4. If none can, pick sub-shape B and write the reason in one sentence.
5. For sub-shape B, create the route where the routing convention puts one, with `prototype` in its path.
- MUST NOT invent a new top-level structure for the route. Use `/prototype/<name>` only where the convention allows it.
- Post: Sub-shape A names its host page, or sub-shape B has its reason.
- Next: The question is about logic or state, not about what something looks like → L1 in [LOGIC.md](LOGIC.md).

Sub-shape A is the default because a variant is easier to judge beside the real header,
sidebar, data and density. An empty route hides the design problems that a populated page
shows. A new section of the dashboard, a new card on the settings screen and a new step in an
existing flow all have a host page. An entirely new top-level surface has none.

### U2. State the plan
1. Take the number of variants the user asked for, or 3. Below 2, take 2. Above 5, take 5.
2. Write the plan in one line, in the prototype's location or in a comment at the top of the file:
   "Three variants of the settings page, switchable via `?variant=`, on the existing `/settings` route."
3. If S1 picked by assumption, write the assumption beside the plan.
- Post: The plan line names the number, the route and the `?variant=` param.

### U3. Draft the variants
1. Draft each planned variant that does not exist yet, as one exported component with a clear name (`VariantA`).
2. If S3 sent you here, apply the requested change. The number of variants stays at 5 or below.
3. Compare each pair of variants.
4. If a pair is not Structurally different, draft one again without the layout of the other, then compare again.
- Each variant MUST serve the purpose of the page and use only the data the page has.
- Each variant MUST use the project's component library and styling system (TailwindCSS, shadcn, MUI, plain CSS).
- Variants MUST NOT differ only in colour or copy.
- Variants may share a small component such as `<Header>`. They MUST NOT share a `<Layout>`: each is free to discard it.
- A variant MUST NOT call a real mutation. If it has to mutate, point it at a stub.
- Post: Each planned variant exists, and each pair is Structurally different.

### U4. Wire the variants
1. Render the variant that the `variant` search param names. The first variant is the default.
2. Render the Switcher after it.
3. Sub-shape A: keep all existing data fetching above this code. Sub-shape B: mount the same code on the throwaway route.
- Post: The route renders one variant for each `?variant=` key, and the first variant for no key.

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

### U5. Build the Switcher
1. Write it as one shared component, where the project keeps shared UI, with `prototype` in its file name.
2. Fix it as a small bar at the bottom centre of the screen, with three parts:
   - Left arrow: the previous variant, and wraps around.
   - Label: the key of the current variant, and its name if it exports one: `B (Sidebar layout)`.
   - Right arrow: the next variant, and wraps around.
3. Make a click update the search param through the framework's router (`router.replace` on Next, `navigate` on React Router).
4. Make the `←` and `→` keys do the same, but not while an `<input>`, `<textarea>` or `[contenteditable]` has the focus.
5. Make it visibly not part of the design, for example a high-contrast pill with a subtle shadow.
6. Hide it in production builds: gate on `process.env.NODE_ENV !== 'production'` or the project's equivalent check.
- Post: Each arrow and each arrow key changes `?variant=` in the URL. A reload keeps the variant. A production build hides the Switcher.
- Next: S2 in [SKILL](SKILL.md).

## Reply

Used by S3. The user switches between the variants when they have time.

- A reply that picks one variant is a Verdict. So is one that takes parts of several ("I want
  the header from B with the sidebar from C"): it names the design the user wants.
- A reply that asks for a changed or a new variant is a change request.

The Verdict that S4 writes names the variant that won and why.

## Fold

Used by S5. The winner is the design that the Verdict names.

| Sub-shape | Fold | Remove from the feature branch |
|---|---|---|
| A | Write the winner into the host page. | The variants that lost, and the Switcher. |
| B | Promote the winner to a real route. | The throwaway route, and the Switcher. |

You MUST NOT promote the prototype code directly to production. Write the winner again under
the project's rules for production code: the "No polish" line of S2 does not apply to it. The
losing variants and the Switcher stay on the `scratch/<slug>` branch, not on main.
