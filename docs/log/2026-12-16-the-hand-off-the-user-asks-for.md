---
type: log
status: done
updated: 2026-12-16
---

# 2026-12-16 — the hand-off the user asks for

Spec: [../issues/handoff/spec.md](../issues/handoff/spec.md). It implements the
direction already accepted in
[../decisions/0003-claude-code-as-a-worker.md](../decisions/0003-claude-code-as-a-worker.md)
and nobody had built.

## What changed

- `plugins/trismegistos/escalate/handoff.py` — `claude_task`, `claude_status`,
  `claude_stop`. The second door onto the same rung: a brief in the user's own
  words instead of a required `failure`, no Laya question, and the approval gate
  still answered by a person before anything starts.
- `plugins/trismegistos/escalate/background.py` — the run lifecycle. `Popen`
  with `start_new_session=True`, `--output-format stream-json` appended to
  `$HERMES_HOME/escalation/runs/<id>.jsonl`, a record beside it, and
  `collect()` reading the outcome out of the transcript once the process is
  gone. `runner.parse` is reused unchanged: its reverse line scan already finds
  the final `result` envelope in JSONL.
- `runner.command(..., stream=True)` for the streamed variant and the
  `background_*` turn caps; `runlock.adopt(pid)` so the lock names the `claude`
  process rather than Hermes; two more decision names in `log.DECISIONS`.
- `settings` gained `background_timeout_s` (7200), `background_max_turns` (60),
  `background_max_turns_ceiling` (200) and `brief_chars` (8000); `scripts/stack.py`
  gained the two rules that keep them coherent, and `make check` now reports a
  run in flight or one that finished uncollected.
- `skills/delegate/SKILL.md` §4c, the profile's rules, and the state docs:
  three receivers now, not two.

## What it cost to get right

**The zombie.** The first test run had every collection test failing and took
four minutes: an exited child nobody `wait()`s on stays a zombie, `os.kill(pid, 0)`
keeps succeeding on it, and the run reads as "still working" forever. `Run.alive`
now consults the `Popen` this process holds (whose `poll()` reaps it), then
`/proc/<pid>` state `Z`, and only then signal 0. With that, the same suite runs
in 1.8 s.

**Polling twice told two stories.** The first poll collected a limit hit and
reported it; the second returned the stored record, which had no `limit_hit` at
the top level, so the same run read as an ordinary failure — the one failure with
a different next move. Formatting a finished run now happens in one place, from
the record alone, with the reset time re-read from the lockout so it is never
quoted after it has expired.

## Where it departs from escalation/01

That ticket asked for "no `claude` outlives the Hermes session that started it".
This does the opposite, deliberately: the run is detached, the record is on disk,
and a later session collects it. The criterion assumed a run short enough to wait
for, which is the thing this door exists not to be. `claude_stop` is how a run
ends early.

## Proves it

`make test`: 297 passed, 1 skipped — 33 of them new, all driving a real fake
`claude` subprocess rather than a mocked launcher, since not-waiting is the
behaviour under test. Still outstanding, and it needs a live session: the
walk-through on alpha (decline at the gate, confirm nothing launched; accept,
watch `claude_status` count turns, collect, read the diff).
