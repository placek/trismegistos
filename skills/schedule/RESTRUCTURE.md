# Restructure

Reached from S5 of [`SKILL.md`](SKILL.md), which defines the terms, STOP and DONE.

Each call is its own commit, and that commit is its only undo (`diurnus`). `diurnus_drop`
destroys something Paweł wrote.

### S6. Carry out each accepted Restructure
- Pre: the Yes names the items of each Restructure.
1. Call `diurnus_backlog(limit=50)` again: an identifier can move (`diurnus`).
2. For a category, call `diurnus_edit` with the item's `id`, `expect` and `category`.
3. For a split, call `diurnus_edit` with the new text of the original item.
4. Then call `diurnus_note` once with the rest of the split.
5. For a merge, call `diurnus_edit` on the item that stays.
6. Then call `diurnus_drop` once for each other item of the merge.
7. After each `diurnus_note` or `diurnus_drop`, repeat sub-step 1 before the next call.
8. If a tool refuses a call, record the refusal and do not repeat the call.
- MUST NOT call `diurnus_drop` on an item that the Yes does not name.
- MUST NOT write into a day file.
- Post: no tool refused a call.
