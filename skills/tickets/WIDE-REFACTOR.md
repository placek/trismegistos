# Wide refactor: expand–contract

Reached from `tickets` S3, when the work holds a wide refactor: its blast radius is thousands
of call sites at once. It is the exception to vertical slicing, so do not force it into a
Slice. Sequence it as **expand–contract**. A batch is a group of call sites sized by blast
radius: one package or one directory.

| Order | Ticket | What it delivers | Blocked by |
|---|---|---|---|
| 1 | Expand | The new form exists beside the old form, so nothing breaks | no ticket of this sequence |
| 2 | Migrate: one ticket per batch | The call sites of that batch use the new form. CI stays green from batch to batch, because the old form still exists | the Expand |
| 3 | Contract | The old form is deleted, once no caller remains | every Migrate ticket |

## When a batch cannot stay green alone

Keep the sequence, and change two things:

1. The Migrate tickets share one integration branch.
2. Every Migrate ticket is a Blocker of one final integrate-and-verify ticket. Green is
   promised only at that ticket, so it is also a Blocker of the Contract.
