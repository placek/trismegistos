---
name: journal
description: "Use when Paweł dictates: zapisz, zanotuj, dopisz. Write it into the diurnus backlog, read the list back first."
metadata:
  author: Paweł Placzyński
  hermes:
    tags: [procedure]
---

# Journal

Numbered steps; `method` holds the defaults.

A write into Paweł's journal **cannot be reviewed**: no diff, no test. So: two origins, two gates (`diurnus`). What he dictated waits for his yes, the only place a mishearing is catchable. What was extracted from material is `intake`'s job: it goes to the `Skrzynka` inbox unconfirmed, and his review in the app is the gate.

- "Batch": at most 12 items of one kind (`task` or `note`), written by one call. `kind` applies to the whole call.
- "State": what the answer to one call reports:
  - written and pushed: on his phone a minute later;
  - written and not pushed: in the repository, not on the phone;
  - not committed: nowhere, and the next pull will break on it.

### S1. Check the request
- Pre: Paweł asked for a write („zapisz to", „dopisz do zadań", „zanotuj"). Never start on your own initiative.
1. Load `diurnus`: it owns the journal's model.
2. If the words come from a transcript, a mail or a pasted conversation, load `intake` in place of this skill.
- Post: the conversation holds words that Paweł dictated.
- Next: `intake` took the request → DONE.

### S2. Compose the list
1. Write one short item for each thing he said, the way he would have written it (`diurnus`).
2. If an item asks for a change to a repository's files, write one general line that points at the ticket ("projekt X: zadanie o Y"), and offer to write the ticket itself after this run.
3. Mark an item that is not a thing to do `note`, and every other item `task`.
4. Split the list into batches.
- MUST NOT add a detail, a date or a category he did not say: a missing detail stays missing.
- MUST NOT put a ticket's contents in an item: they go in full in that repository's `docs/issues/` (`issues`, `tickets`).
- MUST NOT change or remove an existing entry: `diurnus_edit` and `diurnus_drop` need a separate request.
- MUST NOT promise to tick an entry off or to put one into today: the tools cannot, so say so.
- Post: no item holds a detail he did not say, and no batch has more than 12 items.
- Next: Post is true, and the session has no `diurnus_note` → DONE.

### S3. Read the list back
1. Show the list exactly as it will go, batch by batch. Repeat a single item in the confirming sentence.
2. Wait for his answer.
3. If he corrects the list, apply only his correction and do this step again.
- MUST NOT call `diurnus_note` in this step.
- Post: he answered „tak", or another plain affirmative, to the list as last shown.

### S4. Write the batches
1. Call `diurnus_note` once for each batch:
   ```
   diurnus_note(items=["Kupić baterie do wagi", "Oddzwonić do przychodni"],
                kind="task",          # or "note"
                category="zakupy")    # only when he said one for the whole batch
   ```
2. If an item carries more than its text, pass it as an object, not a string (`diurnus`).
3. Read each answer before the next call.
4. If an answer is an error or "not committed", make no more calls.
- MUST NOT reach the journal with `terminal()`: the `diurnus_*` tools are the only way in.
- Post: the state of every batch is "written and pushed" or "written and not pushed".

## STOP
Report the state of each batch already written. Write nothing more.

## DONE
Report one outcome. "Saved" without the tool's answer is a claim without evidence (`verify`).
- Written: for each batch, its `spoken_confirmation` and its state.
- No `diurnus_note` in the session (a profile that reads the journal read-only, as the robot does): say so, and hand the list back in your answer, so he can write it himself.
- Material: say that `intake` took it.
