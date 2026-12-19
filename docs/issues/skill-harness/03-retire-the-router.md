# 03: Retire the grill router

Status: done
Type: enhancement
Blocked by: 02

## Where it stands now

`grill-docs` is a two-line skill that loads `grill` and `domain` together. It holds no
order, no gates and no state, so under the categories it is not an orchestrator; and as a
procedure it is a second entry point to two procedures that already exist. `grill-me`,
the same shape over `grill` alone, was removed earlier for the same reason.

## What to build

Remove `skills/grill-docs/`, and let a grilling session that needs the domain model reach
`domain` the way every other skill does.

- Both indexes lose the row.
- The curator's `skills/.usage.json` loses the stale key.
- `grill` and `wayfinder` already name `domain` where the pairing matters; check that the
  path from a grilling session to the glossary is still stated somewhere.

## Acceptance criteria

- [x] `skills/grill-docs/` is gone and no file references it
- [x] 33 skill directories, both indexes matching, `make test` passes
- [x] reaching `domain` from a grilling session is stated in `grill` or `method`

## Out of scope

- Any change to `grill` or `domain` beyond that one sentence.
