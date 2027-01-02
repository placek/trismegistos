# Restructure

Reached from S5 of [`SKILL.md`](SKILL.md) when the Accepted list holds a Restructure. The
terms are the ones `SKILL.md` defines, and the step IDs continue from it.

## Facts
- A split is the original item edited, plus `diurnus_note` for the rest.
- A merge is one item edited, and the other items dropped.
- Each call is its own commit, and that commit is its only undo (`diurnus`).
- `diurnus_drop` destroys something Paweł wrote.

## Steps

### S6. Carry out each accepted Restructure
- Pre: S5 sent you here, and the Yes names the items of each Restructure.
- Do:
  1. Call `diurnus_backlog(limit=50)` again: an identifier can move (`diurnus`).
  2. If the Restructure is a category, call `diurnus_edit` with the item's `id`, `expect` and `category`.
  3. If the Restructure is a split, call `diurnus_edit` with the new text of the original item.
  4. If the Restructure is a split, call `diurnus_note` once with the rest.
  5. If the Restructure is a merge, call `diurnus_edit` on the item that stays.
  6. If the Restructure is a merge, call `diurnus_drop` once for each other item.
  7. After each `diurnus_note` or `diurnus_drop`, call `diurnus_backlog(limit=50)` again before the next call.
  8. If a tool refuses a call, record the refusal and do not repeat the call.
- Constraints:
  - You MUST NOT call `diurnus_drop` on an item that the Yes does not name.
  - You MUST NOT write into a day file.
- Post: No tool refused a call.
- Next: Post is true → DONE. Anything else → STOP.

STOP and DONE are the sections of `SKILL.md`.
