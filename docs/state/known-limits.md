---
type: state
status: current
updated: 2026-12-20
---

# Known limits

What is true about this box and this stack today. Carried over from the root
README at the docs migration (2026-12-15); runtime claims that cannot be
checked from the checkout are marked `TODO(verify)`.

## Memory

- The model is a Qwen3.8 27B at IQ3_S with an MTP head, 128k context, q4_0 KV cache, on a
  16 GB RTX 5080 (`llama/presets.ini` records the VRAM arithmetic: about 2.4 GiB free at 128k
  with q4_0). The host's other parts are in [overview.md](overview.md). Earlier text here
  described a 24 GB, GPU-less box and MTP off; that was wrong.

## Concurrency

- One active agent session at a time on the local model: llama.cpp has one slot, and a
  second concurrent session evicts the first one's KV cache.
- `delegate_task` is off in the default profile (`agent.disabled_toolsets`): there are no
  children. Big work goes to a card for `claudius` or `heavy`, which run elsewhere and add
  no pressure on the slot. Skills that once spoke of sub-agents run their passes inline when
  small and as one card when big.

## The sandbox

- The container's `/tmp` is `noexec`: venvs and scripts must live outside it
  (e.g. under the project tree). TODO(verify) per box — it is a property of
  the mount, not of the image.
- The sandbox cannot see host-only resources (systemd, the running agent's
  home). Anything host-side is reached through the Makefile targets, not
  from inside the container.

## The model

- The local model is a 27B with a 128k context: enough to plan, decide and
  make surgical edits; not enough to hold a large feature in one context.
  Work that does not fit is cut into tickets (see the architecture state
  file).
- Local models drift: re-read the task before declaring it done; reconcile
  the claim against the actual diff.

## Delegation, and what the two entrypoints cost

- **Compaction runs on the GPU slot now.** It went to OpenRouter precisely so side
  jobs would not compete with the turn; the orchestrator reads mail, the calendar
  and the journal since 2026-12-17, so it cannot. A long session pauses while it
  compacts — rarely, and at the moment you are already waiting.
- **Titling is off in the default profile**, so the conversation list carries the
  instant derived title (its first line) and nothing better.
- **Waiting on a card is polling dressed as waiting.** `kanban_await` caps at
  380 s because Hermes abandons any tool call at 420 s, so a forty-minute Claude
  run is about seven calls, each a model turn that does nothing but ask. A card
  you stop waiting for is marked and read out loud when it closes.
- **Nothing enforces who may be assigned what.** Two receivers, prose in
  `delegate` and in the worker's SOUL. `kanban.dispatch_profiles` is deliberately
  unset: it is fail-closed, and a profile added later and forgotten there would
  have cards that never run with nothing in any log to say why.
- **An approval token is state.** It is bound to the brief and the workdir, works
  once, and expires in six hours — but an abandoned card leaves one on disk until
  it does, and `claude_card` sweeps only when it mints the next one.
- **Buddy pays prefill for five tool schemas.** On a profile whose whole
  configuration is built around not carrying tools (measured there: schemas were
  73% of the prompt). To be measured after a week of use; if a voice turn gets
  noticeably slower, `mail_show` is the first candidate to drop.
- **The robot can read a mail out loud in a room with other people in it.**
  `mail_show` returns bodies. The knob is `mail.yaml` in buddy's home if that ever
  needs to be `mail_search` only.
- **Batch extraction has no profile of its own.** "Read two hundred mails and pull
  the invoices" runs in the orchestrator's own session now, against its context.

## The journal, and the key that reaches it

- The default profile (all five journal tools) and the robot (the two readers) are the only
  ones with the journal's tools, and the journal's checkout is masked out of every container — but **`make check` proves the
  mask, not the filesystem**. Anything running as the operator outside a container
  (this repo's own tooling, a shell, Claude Code on the host) reads
  `/srv/data/projects/placek/diurnus-data` as a normal directory.
- **The gateway now carries `SSH_AUTH_SOCK`**, so the diurnus plugin can pull and
  push the journal. While it is set, the gateway process can reach every repository
  the operator's gpg-agent key can reach — not just this one. That is the cost of
  the pull happening host-side rather than in an air-gapped container, and it was
  accepted knowingly: the alternative was a deploy key per repository, which nobody
  would rotate.
- A failed pull does not stop a read. The answer carries `pull` and the agent is
  told to say so, but the data are then the last local state — a journal that is
  minutes old reads exactly like a current one, which is why the field exists.
- `diurnus_note` can leave work half done, and says which half: an entry committed
  but not pushed is invisible to the phone, and an entry that could not be committed
  blocks the next `git pull --rebase` until somebody looks.
- The `[x]it` parser in `plugins/private/diurnus/journal.py` is a faithful subset of
  the app's, not the app's. A format change in diurnus can make lines unreadable
  here; they are reported per line (`unread`) rather than guessed at, and a write
  that would add a parse error is rolled back.

## What the robot hears

- A clip is transcribed at the gate and a turn starts only if there were words,
  so a wake-word false firing is silent now. What that cannot catch is STT
  **inventing** words onto silence — a hallucinated "dziękuję" has a transcript
  and is therefore speech. `gate.ignore` in `stackchan.yaml` takes regexes for
  the ones this room actually produces; it is empty by default, because a list
  written without measuring is a list that refuses real sentences.
- Silence and deafness are told apart by the wording of core's own sentinel. If
  a Hermes update rewords it, the gate stops dropping anything and the robot goes
  back to answering "nie słyszę" — noisy rather than deaf, and `make check` fails
  on it.
- A dropped clip is never echoed anywhere: no turn, no chat line, no face. The
  device still perks up, because the wake word fired on the board.

## What the robot announces

- Nothing here knows whether anybody is at the desk. The only liveness the
  gateway can see is the `/commands` poll, and the poller is buddy's bridge,
  which keeps polling with the figurine unplugged — so an announcement made
  into an empty room is spoken into an empty room. It is one clip, one-shot
  and bounded; the queue drops the oldest when nobody collects.
- An announcement only reaches the robot while the gateway is up and the
  `buddy` platform is connected. A trigger that fires with the gateway down is
  told so (the POST fails) and the line is dropped, not queued: a backlog
  recited on restart would be worse than silence.
- A Claude Code run killed before it printed its `result` envelope is never
  announced. There is no evidence it finished; `claude_status` reports it.
- A run that finished more than an hour before the watcher saw it is claimed
  in silence, so a gateway that was down all afternoon does not recite
  history on the way back up.

## Claude Code and the API, the rungs off this machine

- Three things leave this machine's models, each gated or chosen on purpose: Claude Code on
  the subscription (`claude_card`, `claude_task`), `heavy` on the metered API
  (`heavy_card`), and image reading by Claude Haiku (`vision_analyze`). The first two ask
  the user before every card; vision is the one that does not, and it needs
  `ANTHROPIC_API_KEY`.
- A run is **not sandboxed**: `claude` is a subprocess on the host with the
  user's privileges, bounded by `escalate.allowed_tools` and
  `workdir_roots` — a larger blast radius than the orchestrator's own
  `terminal()`, which goes to the container.
- Hermes sees a receipt, not a trace: result, cost, turns, session id, plus
  the turns counted off the transcript while a backgrounded run is still
  going. There is no live inner view
  ([../decisions/0003-claude-code-as-a-worker.md](../decisions/0003-claude-code-as-a-worker.md)).
- The hand-off tools are only reachable from a session that was given the `coding`
  toolset. Every surface is declared in `platform_toolsets` since 2026-12-16;
  before that a Telegram session had neither door and said so
  ([../findings/toolsets-reach-a-session.md](../findings/toolsets-reach-a-session.md)).
- The outcome ledger is what calibrates the effort threshold; with mostly
  inline work the ledger stays thin and the threshold stays uncalibrated.
