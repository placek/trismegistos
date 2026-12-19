---
title: Which skill names Hermes has already taken, and how to check
type: finding
status: confirmed
updated: 2026-12-18
tags: [skills, hermes, slash-commands, naming]
---

# Which skill names Hermes has already taken, and how to check

`skills/README.md` has told authors since the beginning to avoid "anything Hermes owns as a
built-in command", and gave no way to find out. Three skills were named into that gap —
`review`, `status` and (on 2026-12-18) `plan`. A skill whose slug collides is **not broken**:
it loads, it fires from its description, and `skill_view` reaches it. What it loses is the
typed command, and Hermes says so in `skills list`:

```
slash command /plan unavailable — name taken by built-in; use /skill plan
```

## The predicate, exactly

`agent/skill_commands.py: skill_command_collision_note` is the single source, and it is two
questions, not one:

```python
from hermes_cli.commands import resolve_command, retired_command
taken = resolve_command(name) is not None or retired_command(name) is not None
```

- `resolve_command` covers a command **and its aliases** — which is why the list in the vendor
  docs' `slash-commands.md` is not enough: `/plan` is absent from it and taken all the same.
- **A retired name stays reserved.** Hermes keeps answering a rename notice on it, so a name
  that no command currently uses can still be unavailable.

## The check, before naming anything

```sh
HERMES_HOME=<home> <hermes-venv>/bin/python - <<'PY'
import sys; sys.path.insert(0, "<hermes-install>")
from hermes_cli.commands import resolve_command, retired_command
for n in ["your-candidate", "another"]:
    taken = resolve_command(n) is not None or retired_command(n) is not None
    print(f"/{n}: {'TAKEN' if taken else 'free'}")
PY
```

Run it against the **installed** Hermes, not the upstream clone: the clone here is shallow and
does not carry the pinned revision, so its command table can disagree with the one running.

## What it answered on 2026-12-18

Taken: `plan`, `review`, `status`. Free: `recap`, `state`, `schedule`, `intake`, `diurnus`,
`journal`, `report`, `verify`, `ship`, `method`, `audit`, `critique`, `digest`, `summary`,
`progress`, `standing`, `readback`. The three taken ones were renamed to `schedule`, `audit`
and `recap` — `audit` for the three-axis diff review and `recap` for the one that writes a
task's state back to whoever reported it, because `recap` read as a summary where a review
was meant.
