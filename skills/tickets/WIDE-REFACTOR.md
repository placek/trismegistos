# Wide refactor: expand–contract

Reached from `tickets` S3, when the work holds a Wide refactor. It is the exception to
vertical slicing: do not force it into a Slice (a tracer bullet). Sequence it as
**expand–contract**.

## Definitions
- "Wide refactor": one mechanical change (rename a column, retype a shared symbol) that
  breaks call sites across the whole codebase in a single edit, so no Slice can land green.
- "Blast radius": the call sites that one edit breaks. For a Wide refactor it fans across
  the whole codebase: thousands of call sites at once.
- "Batch": a group of call sites sized by Blast radius: one package or one directory.
- "Green": CI passes.

## The sequence

| Order | Ticket | What it delivers | Blocked by |
|---|---|---|---|
| 1 | Expand | The new form exists beside the old form, so nothing breaks | no Ticket of this sequence |
| 2 | Migrate: one Ticket per Batch | The call sites of that Batch use the new form. CI stays Green from Batch to Batch, because the old form still exists | the Expand |
| 3 | Contract | The old form is deleted, once no caller remains | every Migrate Ticket |

## When a Batch cannot stay Green alone

Keep the sequence, and change two things:

1. The Migrate Tickets share one integration branch.
2. Every Migrate Ticket is a Blocker of one final Integrate-and-verify Ticket. Green is
   promised only at that Ticket.
