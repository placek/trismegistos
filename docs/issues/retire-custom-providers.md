# Move the local router off the retired `custom_providers` list

Status: ready-for-agent
Type: enhancement
Blocked by: none

## Where it stands now

`hermes doctor` on Hermes 32db22ffe3 reports:

```
⚠ Legacy custom_providers entry 'llama-router' has no providers: twin (still read
  from the retired list store; every other surface edits providers:)
```

`profile/config.yaml` declares the local lane as a `custom_providers:` list entry.
Upstream has moved to a `providers:` mapping and keeps reading the old list for
compatibility, so everything works today: `make check` confirms the router serves the
`orchestrator` preset, the shim answers, and the model replies at the configured
context length.

The cost is that every other surface — `hermes model`, the Plugins hub, the desktop's
provider editor — writes `providers:`, so a change made through any of them lands in a
key this profile does not read, and the one it does read is the one nothing else edits.
Two stores for one fact, with the agent reading the stale one.

## What to build

The same provider, declared the way the current Hermes writes it, with the retired list
entry gone rather than left beside it.

- `model.provider`, `delegation.provider` and every `fallback_providers` entry keep
  naming the same provider, so the escalation and fallback chains are unchanged.
- `scripts/stack.py` reads `custom_providers` to prove the base URLs and preset names
  agree with `llama/presets.ini`. Those rules move with the key; the test suite says
  what they are.
- A session must reach the local model after the change, not merely load: `make check`'s
  llama.cpp and effort sections both have to pass.

## Acceptance criteria

- [ ] `hermes doctor` no longer warns about a legacy `custom_providers` entry.
- [ ] `profile/config.yaml` declares the router once, under the key Hermes writes.
- [ ] `make check` passes: presets served, context agreement, shim injection.
- [ ] `make test` covers the moved rules, and fails if the two keys disagree again.
- [ ] A turn runs end to end against the orchestrator after the change.

## Out of scope

- The delegation worker's own provider (Anthropic through the API): a separate key,
  already in the current shape.
- Keeping both keys in step. One home per fact: the retired entry goes.

## Notes

Upstream still reads the list, so this is not urgent and not a `make check` failure. Do
it before a provider gets edited from the desktop, because that is the point where the
two stores silently disagree.
