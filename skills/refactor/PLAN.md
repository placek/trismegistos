# Plan formats and red lines

Reached from `refactor` S5, when you write the plan and look for Red lines, and from S6,
when you state an Operation and write its commit subject.

## Formats

The plan (S5) is a numbered list with one Operation on each line, Blockers first:

```
1. Extract calculateDiscount() from processOrder()
2. Extract applyTaxes() from processOrder()
3. Rename processOrder() -> placeOrder() (12 call sites)
```

An Operation, stated before you apply it (S6), is the Technique, then the place:

```
Extract Function: lines 67-89 of `processOrder` into `calculateDiscount`
```

A commit subject (S6) is the Technique in the imperative, with no `refactor:` prefix:

```
Extract calculateDiscount from processOrder
```

## Red lines

An Operation crosses a Red line when it changes one of these. Ask the user to confirm the
Operation before it enters the plan.

- a public or exported signature, name, or module path
- a serialised shape: JSON keys, DB schema, wire format, file format, env var names
- concurrency: lock order, async boundaries, where side effects sit relative to awaits
- the error contract: what is thrown or returned, and when
- a symbol whose callers you have not fully mapped. Run a grep for the symbol first. A
  dynamic call and a call from an external package do not show up in a grep, so a symbol
  that either can reach is not fully mapped.
