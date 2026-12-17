---
type: log
status: done
updated: 2026-12-17
---

# 2026-12-17 — the robot stops answering the door

The operator's report: a dozen spoken "nie słyszę" replies an hour, each one
also a message in the chat, with nobody in the room talking.

## What changed

- `plugins/private/stackchan/heard.py` — the clip gate: transcribe first, start
  a turn only if there were words. `judge` is pure and classifies into three
  answers (speak / drop / deaf); `at_the_gate` wires it to core's gate-time
  transcriber inside the routed profile's scope.
- `plugins/private/stackchan/adapter.py` — `_handle_clip` asks the gate before
  it builds a `MessageEvent`, removes the cached clip on a drop, and releases
  the turn window.
- `plugins/private/stackchan/settings.py` — a `gate` block (`enabled`,
  `ignore`).
- `scripts/check.py` — a rule that core still says what the gate matches.

## What was learned

**The reply was core's instruction, not the model's invention.** `transcribe_one_clip`
replaces an empty transcript with a sentinel that says, in as many words, "ask
the user to resend or type it out" (`run_inbound_transcription.py`, #41603). The
model was obeying it exactly. Nothing was wrong with the prompt, the profile or
the wake word — the turn should never have started.

**Hermes already has the mechanism for a platform that transcribes for its own
gate.** `remember_gate_transcript` / `_take_gate_transcript` exist so a clip
checked at the gate is not transcribed twice; the group wake-word gate
(`spoken_mention_clips`) is the existing user. So the gate costs one STT call per
clip, which is what the turn would have spent anyway — no added latency on a real
sentence.

**`pre_gateway_dispatch` was the obvious hook and the wrong one.** It fires in
`_hm_admit_event`, before authorization and well before transcription, so a hook
there cannot see the text. The decision has to live where the clip is, which is
the adapter.

**Silence and deafness arrive as the same value.** Core returns `(None, note)`
for both an empty transcript and a failed one. Dropping both would mean a broken
transcriber makes the robot quietly ignore everything said to it — the failure
this stack keeps finding in other guises. They are told apart by the sentinel's
own words, and the match is pinned by `make check`: if upstream rewords it the
gate stops dropping anything, which is noisy rather than deaf.

**The window is the part a gate breaks.** `_on_turn` takes the turn window
before the clip is handled, so a drop that forgets `finish()` answers 409 to
every later clip for `turn_ttl_s` — 180 seconds of a deaf robot per cough. It is
the oldest bug in this plugin and it was one `return` away from coming back.

## What is not covered

STT inventing words onto silence. A hallucinated "dziękuję" has a transcript and
is speech as far as this gate is concerned. `gate.ignore` takes regexes for the
ones this room actually produces, and is empty until somebody reads the log — a
list written from imagination refuses real sentences.
