---
name: journal
description: "Use when Paweł dictates: zapisz, zanotuj, dopisz. Write it into the diurnus backlog, read the list back first."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Journal

MUST, MUST NOT, SHOULD and MAY have their RFC 2119 meanings.

A write into Paweł's journal **cannot be reviewed**: no diff, no test. So: two origins, two gates.

| Origin | Gate |
|---|---|
| He dictated it | Read the List back and wait for a Yes. Only here is a mishearing catchable |
| Extracted from material | `intake`'s job: the candidates go to the `Skrzynka` inbox unconfirmed, and his review in the app is the gate |

The journal's model is `diurnus`'s: the shape of an Item, the category table, what the app refuses, what the Writer accepts.

## Definitions
- "Dictation": what Paweł said to write down, in this conversation. A transcript, a mail or a pasted conversation is material.
- "Item": one backlog line to write, with only the term, repeat rule, category, description and steps that the Dictation said.
- "Entry": a line that is already in the journal.
- "Project item": an Item that asks for a change to the files of a repository.
- "List": all Items of one Dictation, in the order said.
- "Batch": the Items of one kind (`task` or `note`) that one call carries: at most 12. `kind` applies to the whole call.
- "Yes": „tak" or another plain affirmative from Paweł, after he saw the List.
- "Writer": `diurnus_note`. It appends to the backlog, commits and pushes; a minute later the Items are on his phone.
- "State": what one Writer answer reports. "Written and pushed": on his phone. "Written and not pushed": in the repository, not on the phone. "Not committed": nowhere, and the next pull will break on it.

## Steps

### S1. Check the request
- Pre: Paweł asked for a write („zapisz to", „dopisz do zadań", „zanotuj").
- Do:
  1. Load `diurnus`.
  2. If the words to write come from material, load `intake` in place of this skill.
- Constraints: You MUST NOT start this skill on your own initiative.
- Post: The conversation holds a Dictation.
- Next:
  | Result | Go to |
  |---|---|
  | The words to write come from material | DONE |
  | Post is true | S2 |
  | Anything else | STOP |

### S2. Compose the List
- Pre: S1 Post is true.
- Do:
  1. Write one short Item for each thing he said, the way he would have written it (shape: `diurnus`).
  2. Replace each Project item with one general line that points at the ticket ("projekt X: zadanie o Y").
  3. Mark each Item that is not a thing to do `note`, and every other Item `task`.
  4. Split the List into Batches.
- Constraints:
  - You MUST NOT add a detail, a date or a category that he did not say: a missing detail stays missing.
  - You MUST NOT put a ticket's contents in an Item. A Project item is written out in full in that repository's `docs/issues/` (`issues`, `tickets`).
  - You MUST NOT change or remove an Entry: `diurnus_edit` and `diurnus_drop` need a separate request.
  - You MUST NOT tick an Entry off or put an Item into today: the tools cannot, so say so (`diurnus`).
- Post: No Item holds a detail that the Dictation did not say, and no Batch has more than 12 Items.
- Next:
  | Result | Go to |
  |---|---|
  | Post is true and the session has the Writer | S3 |
  | Post is true and the session has no Writer | DONE |
  | Anything else | STOP |

### S3. Read the List back
- Pre: S2 sent you here.
- Do:
  1. If the List has more than one Item, show Paweł the List exactly as it will go, Batch by Batch.
  2. If the List is one Item, repeat that Item in the confirming sentence.
  3. Wait for his answer.
  4. If he corrects the List, apply only his correction.
  5. After a correction, do sub-steps 1 to 3 again.
- Constraints:
  - You MUST NOT call the Writer in this step.
  - You MUST NOT do sub-step 5 more than 3 times.
- Post: Paweł gave a Yes to the List as last shown.
- Next: Post is true → S4. Anything else → STOP.

### S4. Write the Batches
- Pre: S3 Post is true.
- Do:
  1. Call the Writer once for each Batch, with `items` and `kind`.
  2. If he said one category for the whole Batch, add `category` to the call.
  3. If an Item carries more than its text, pass it as an object, not a string (`diurnus`).
  4. Read each answer before the next call.
  5. If an answer is an error or has the State "Not committed", make no more calls.
- Constraints: You MUST NOT reach the journal with `terminal()`. The `diurnus_*` tools are the only way in: they pull first and roll back an unparseable write (`diurnus`).
- Post: Each Batch has a Writer answer with the State "Written and pushed" or "Written and not pushed".
- Next: Post is true → DONE. Anything else → STOP.

One call:

```
diurnus_note(items=["Kupić baterie do wagi", "Oddzwonić do przychodni"],
             kind="task",          # or "note"
             category="zakupy")    # leave it out when no category was said
```

## STOP
1. Report the step ID, the last call and its answer, and the State of each Batch already written.
2. Do not try another approach. Write nothing more.
3. Wait for Paweł.

## DONE
Report one outcome. "Saved" without the Writer's answer is a claim without evidence (`verify`).
- The Writer answered: for each Batch, say what it returned: its `spoken_confirmation` and its State.
- The session has no Writer (a profile that reads the journal read-only, as the robot does): say so, and hand the List back in your answer, so he can write it himself.
- Material: say that `intake` took it.
