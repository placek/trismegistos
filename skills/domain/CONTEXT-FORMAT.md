# CONTEXT.md Format

## Structure

```md
# {Context Name}

{One or two sentence description of what this context is and why it exists.}

## Language

**Order**:
{A one or two sentence description of the term}
_Avoid_: Purchase, transaction

**Invoice**:
A request for payment sent to a customer after delivery.
_Avoid_: Bill, payment request

**Customer**:
A person or organization that places orders.
_Avoid_: Client, buyer, account
```

## Rules

- **Be opinionated.** When multiple words exist for the same concept, pick the best one and list the others under `_Avoid_`.
- **Keep definitions tight.** One or two sentences max. Define what it IS, not what it does.
- **Only include terms specific to this project's context.** General programming concepts (timeouts, error types, utility patterns) don't belong even if the project uses them extensively. Before adding a term, ask: is this a concept unique to this context, or a general programming concept? Only the former belongs.
- **Group terms under subheadings** when natural clusters emerge. If all terms belong to a single cohesive area, a flat list is fine.

## Single vs multi-context repos

**Single context (most repos):** One `CONTEXT.md` at the repo root.

```
/
├── CONTEXT.md
└── docs/decisions/0001-event-sourced-orders.md
```

**Multiple contexts:** If a `CONTEXT-MAP.md` exists at the root, the repo has multiple contexts. The map lists the contexts, where they live, and how they relate to each other:

```
/
├── CONTEXT-MAP.md
├── docs/decisions/                   ← system-wide decisions
└── src/ordering/
    ├── CONTEXT.md
    └── docs/decisions/               ← context-specific decisions
```

The map itself:

```md
# Context Map

## Contexts

- [Ordering](./src/ordering/CONTEXT.md): receives and tracks customer orders
- [Billing](./src/billing/CONTEXT.md): generates invoices and processes payments
- [Fulfillment](./src/fulfillment/CONTEXT.md): manages warehouse picking and shipping

## Relationships

- **Ordering → Fulfillment**: Ordering emits `OrderPlaced` events; Fulfillment consumes them to start picking
- **Fulfillment → Billing**: Fulfillment emits `ShipmentDispatched` events; Billing consumes them to generate invoices
- **Ordering ↔ Billing**: Shared types for `CustomerId` and `Money`
```

Which structure a repo has (the steps that act on it are S1 and S3 of [SKILL.md](./SKILL.md)):

- `CONTEXT-MAP.md` exists: multiple contexts, and the map lists them.
- Only a root `CONTEXT.md` exists: a single context.
- Neither exists: a single context with no glossary yet. The root `CONTEXT.md` is created when the first term is resolved, not before.

In a repo with multiple contexts, a term belongs to the context that the current topic relates to.
