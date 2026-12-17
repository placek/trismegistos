# Two entrypoints, plugins instead of profiles

Status: implemented (verify on alpha: the steps under Verification)

## Problem Statement

Six profiles, three of which existed only to read something. `mail`, `calendar` and `diurnus`
held one plugin each, were reachable only by kanban card, and answered questions that take two
seconds to answer and fifteen to thirty to dispatch — a dispatcher tick plus a cold Hermes
session for "podaj treść maila".

The topology was built (decision 0006) to enforce one rule: mail and calendar tools must not be
*discoverable* from a profile with remote credentials, because a tool handler cannot see which
model is about to receive its output. That rule is real, but asked what it was protecting
against here, the answer was not a remote model reading mail. It was **the robot writing**:
buddy runs with `enable_thinking: false` to answer out loud in two seconds, and a model that
does not think was about to be handed a calendar and a journal.

And of the three plugins, **two cannot write at all** — decision 0006 recorded it itself: the
subcommand is a literal in the source and no path reaches `notmuch tag` or `gcalcli add`. The
whole fear lived in `diurnus_note`.

## Solution

Move the boundary from *who may discover a tool* to *who may call the one that writes*, which
is a switch rather than a topology.

### 1. `read_only`, per profile, for free

Each of these plugins already reads `$HERMES_HOME/<name>.yaml`, and a named profile's
`HERMES_HOME` **is** its own home — so per-profile settings exist without any new machinery.
`make profiles` drops a `diurnus.yaml` with `read_only: true` into buddy's home, and
`register` then binds `diurnus_today` and `diurnus_backlog` and nothing else. Withheld, not
guarded: a tool that is absent cannot be called by a model that misread its instructions.

### 2. The plugins move to the entrypoints

`trismegistos` carries all three with the writer; `buddy` carries all three read-only. The
three profiles and their wrappers are deleted, along with the hand-picked skill sets and the
`profile-skills` target that maintained them.

### 3. The price is paid in `auxiliary`

The orchestrator's conversation can now hold a mail body, and compaction ships the whole
conversation wherever `auxiliary` points. So `compression` goes local and `title_generation`
goes **off** — it is the only auxiliary task that fires unprompted, for a string nobody reads
twice. The measured OpenRouter pins stay in the file as comments: what they measured still
holds, the premise does not. The private extract root inverts with it: mounted into the
orchestrator (which now produces extracts), never into `heavy`.

### 4. The kanban keeps two receivers

`heavy` (Hermes on `claude-sonnet-5`, metered tokens, no file tools) and the new `claude`
profile (a leash on `claude -p`, subscription hours, its own tools in a checkout). buddy has no
board and no `kanban` toolset: it holds its capabilities and asks nobody.

A kanban worker is always a Hermes session (`_worker_argv` is hardcoded), so `claude -p` can
only be a worker's subprocess. The `claudius` profile's turn: read the card, take the token, call
`claude_task`, watch it with `claude_status`, write `RAPORT.md` into the card's workspace, close
the card with one sentence in `summary`.

### 5. Approval travels as a token

A dispatched worker has no human and the gate fails closed. `claude_card` asks in the session
where somebody IS present, mints a one-time token bound to the brief's digest and the workdir,
and puts its id in the card. `claude_task` consumes it instead of asking — and only when the
environment says it is really a worker, so a model cannot put itself on that side by passing a
flag. A card body line saying "approved" was the alternative; the model writes the body, so it
would be forgeable by inattention rather than by malice.

### 6. Waiting is a tool with a ceiling

`kanban_await(task, timeout_s=300)` blocks, polls the board through `hermes kanban … --json`
and returns the summary plus the report path. Capped at 380 s because Hermes abandons any tool
call at 420 s and a plugin cannot join the exempt frozenset; a longer run is waited for in
several calls, and on the last one the card is marked so the robot reads it out loud when it
closes. Two shapes of answer, by design: the card's `summary` for small results, `RAPORT.md` in
the workspace for `heavy` and `claudius`.

## Verification

Offline: `make test`, `make check-offline`.

On alpha, after deleting the three homes, archiving the `personal` board, `make profiles` and a
gateway restart:

1. **The robot reads and cannot write.** `make check` lists five readers for buddy and reports
   `diurnus_note` as forbidden-and-absent — the negative control for the whole change. Out
   loud: "co mam dziś" answers without a card; "zapisz, żebym kupił baterie" is refused.
2. **The orchestrator writes.** `diurnus_note` appends to BACKLOG.xit and pushes; `mail_search`
   answers; `make check` reports local auxiliary and titling off.
3. **A card for Claude.** `claude_card` asks for approval in the asking turn, the token lands in
   `escalation/approvals/`, the worker consumes it, `claude -p` runs in the card's checkout,
   `RAPORT.md` appears in the workspace, `kanban_await` returns the summary or a handle after
   300 s, and an abandoned card is read out loud when it closes.
4. **What is gone.** `hermes kanban boards` shows only `default`; `hermes profile list` has
   three profiles; `~/.local/bin` has no `mail`, `calendar` or `diurnus`.

## Settings

`$HERMES_HOME/diurnus.yaml` (`read_only`, written per profile by `make profiles`),
`escalate.yaml` (unchanged), `announce.yaml` (`cards.board: default`, `cards.title_prefix:
await:`), and `kanban.dispatch_interval_seconds: 10` in the default profile.
