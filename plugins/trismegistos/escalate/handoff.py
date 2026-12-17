"""``claude_task``, ``claude_status``, ``claude_stop``: the door the user opens.

``escalate`` is for work the local model *tried and failed*: Laya weighs the observed
failure, the user confirms, and the run is waited on. This door is for work the user asked
to hand over in the first place. Three things follow from that, and they are the whole
difference:

- **No failure, no judge.** There is nothing to observe and nothing to predict. Asking Laya
  "is this beyond the local model" when the user has already said "give it to Claude Code"
  is a question with no consumer.
- **A brief, not necessarily a ticket.** What the user dictated is the brief, passed
  through to the receiver. A ticket path still works and is still read by Claude Code from
  its own cwd, as in ``escalate`` -- but requiring one would mean no hand-off can start
  until a file has been written for it.
- **Backgrounded.** Work handed over whole takes longer than Hermes' tool deadline, so the
  run is launched and polled rather than waited on. ``background.py`` owns that mechanics.

What does **not** change: the approval gate fires before anything is launched, the
environment is stripped so the subscription pays, the workdir must be inside
``workdir_roots``, one Claude Code run at a time, a limit hit still writes the lockout, and
every decision still lands in the same log.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from . import background, lockout, log, runlock, runner, settings
from . import approval_token
from .tool import request_approval

# How much of the brief the gate prompt shows. Consent to hand work over is consent to
# *this* work: a prompt that named only the directory would be asking about the blast
# radius while hiding the instruction.
_BRIEF_IN_PROMPT = 300

#: What `gateway/session_kanban.py` stamps on a dispatched worker's environment. Its presence
#: is how this tool knows there is no human in front of it.
WORKER_MARKER = "kanban"

TASK_SCHEMA = {
    "description": "Hand a piece of work to Claude Code on the Max subscription: it runs natively "
                   "on this machine, in `workdir`, in the background, and reports back. For work "
                   "the USER asked to hand over — no failed check needed. Asks the user through "
                   "the approval gate; launches nothing without a yes.",
    "parameters": {
    "type": "object",
    "properties": {
        "brief": {"type": "string",
                  "description": "The work, in the user's terms: what must be true afterwards, "
                                 "where, and the exact command that proves it. This is all the "
                                 "receiver gets — it has none of this conversation."},
        "workdir": {"type": "string",
                    "description": "The project checkout it works in. Must be under "
                                   "escalate.workdir_roots."},
        "ticket": {"type": "string",
                   "description": "Optional docs/issues/ ticket inside workdir. When given, the "
                                  "receiver is told to read it; nothing is inlined."},
        "max_turns": {"type": "integer",
                      "description": "Override the turn cap; clamped to "
                                     "escalate.background_max_turns_ceiling."},
        "approval_token": {
            "type": "string",
            "description": ("Only when you are running a kanban card: the `approval-token` "
                            "line from the card body. It is the operator's yes, minted where "
                            "somebody was present to give it, and it works once. In an "
                            "ordinary session leave it out — the gate asks the user instead, "
                            "and a token you made up is refused."),
        },
    },
    "required": ["brief", "workdir"],
    },
}
STATUS_SCHEMA = {
    "description": "How a handed-off Claude Code run is doing: turns taken and the tool it is in "
                   "while it runs, the outcome once it has finished. No argument means the run in "
                   "flight, or the last one.",
    "parameters": {"type": "object",
                   "properties": {"run": {"type": "string",
                                          "description": "The run id from claude_task. Omit for "
                                                         "the current or most recent run."}}},
}
STOP_SCHEMA = {
    "description": "Kill a handed-off Claude Code run and collect whatever it had done. Only when "
                   "the user asks for it to be stopped.",
    "parameters": {"type": "object",
                   "properties": {"run": {"type": "string",
                                          "description": "The run id. Omit for the one in flight."}}},
}

_NEXT_AFTER_FINISH = ("Run the acceptance command yourself and read git diff --stat: the report is "
                      "a claim, not evidence. Then record_outcome(receiver='claude', ...) with the "
                      "verdict YOUR run gave, and make the commits yourself.")


def _json(data: Any) -> str:
    return json.dumps(data, indent=1, default=str)


def _error(message: str) -> str:
    return _json({"error": message})


class Handoff:
    """The three handlers. Dependencies are injected so the tests never need Hermes, and
    so the gate and the launcher can be replaced without replacing the policy around them.
    """

    def __init__(self, approver: Callable = request_approval,
                 launcher: Callable = background.launch,
                 mode_of: Optional[Callable[[Dict[str, Any]], str]] = None,
                 clock: Callable[[], float] = time.time) -> None:
        self._approve = approver
        self._launch = launcher
        self._mode_of = mode_of or (lambda kwargs: "auto")
        self.clock = clock

    # -- launching --------------------------------------------------------------------

    def task(self, args: Dict[str, Any], **kwargs: Any) -> str:
        cfg = settings.load()
        mode = self._mode_of(kwargs)
        common = {"door": "claude_task", "mode": mode, "session_id": kwargs.get("session_id")}

        if not cfg["enabled"]:
            log.append("off", **common)
            return _json({"status": "off",
                          "next": "Claude Code is switched off in escalate.yaml. Do the work "
                                  "locally or hand the task back to the user."})
        if mode == "local":
            log.append("disabled_mode", **common)
            return _json({"status": "refused", "mode": mode,
                          "next": "This session's escalation mode is 'local', so the whole rung is "
                                  "off and nothing was asked. Tell the user it is off and that "
                                  "escalation_mode(mode='auto') turns it back on; do not flip it "
                                  "for them."})

        brief = str(args.get("brief") or "").strip()
        if not brief:
            log.append("bad_input", **common)
            return _error("brief is required: the receiver has none of this conversation, so the "
                          "brief must say what must be true afterwards, where, and the exact "
                          "command that proves it.")
        brief = brief[: int(cfg["brief_chars"])]
        try:
            workdir = runner.check_dir(str(args.get("workdir") or ""), cfg["workdir_roots"])
            ticket = runner.check_ticket(str(args["ticket"]), workdir) \
                if str(args.get("ticket") or "").strip() else None
        except runner.EscalateError as exc:
            log.append("bad_input", **common, detail=str(exc))
            return _error(str(exc))

        now = self.clock()
        lock = lockout.read(now)
        if lock:
            until = runner.when(lock.until, cfg["timezone"])
            log.append("locked_out", **common, until=lock.until)
            return _json({"status": "locked_out", "until": until, "reset_source": lock.source,
                          "next": f"Claude Code is rate-limited until {until}. Tell the user, and "
                                  "continue locally or stop — calling again before then refuses."})

        # A finished run nobody has read is not a free slot. Collecting it is one call, and
        # launching over it would drop an outcome that was never reported or recorded.
        stale = background.latest()
        if stale is not None and not stale.collected and not stale.alive:
            log.append("in_flight", **common, run=stale.id)
            return _json({"status": "uncollected", "run": stale.id,
                          "next": f"The previous run {stale.id} has finished and nobody has read "
                                  "its outcome. Call claude_status first, report it, then hand "
                                  "this one over."})

        held = runlock.acquire(str(ticket.name if ticket else Path(workdir).name))
        if held is not None:
            log.append("in_flight", **common, holder=held.waiting())
            return _json({"status": "in_flight", "holder": held.waiting(),
                          "next": "A Claude Code run is already going, in this session or another. "
                                  "Two of them in one checkout turn a half-applied change into an "
                                  "unreadable one. Wait for it (claude_status), or tell the user "
                                  "what is running."})
        try:
            return self._confirm_and_launch(cfg, args, kwargs, common, workdir, ticket, brief)
        except Exception:
            runlock.release()
            raise

    def _confirm_and_launch(self, cfg: dict, args: Dict[str, Any], kwargs: Dict[str, Any],
                            common: dict, workdir: Path, ticket: Optional[Path],
                            brief: str) -> str:
        sha, dirty = runner.git_state(workdir)
        approved, gate = self._authorise(args, workdir, ticket, brief, dirty)
        row = {**common, "workdir": str(workdir), "commit_sha": sha, "dirty": dirty,
               "ticket": str(ticket.relative_to(workdir)) if ticket else None,
               "gate": gate.get("reason") or gate.get("action")}
        if not approved:
            runlock.release()
            decision = "blocked_no_human" if gate.get("blocked_no_human") else "refused"
            log.append(decision, **row)
            return _json({"status": "refused", "gate": gate,
                          "next": "Not approved, so nothing launched and no quota was spent. Say so "
                                  "plainly and take the work on locally, or hand it back to the "
                                  "user. Do not ask again for the same work."})
        try:
            run = self._launch(cfg, self._brief(brief, ticket, workdir), workdir, ticket=ticket,
                               max_turns=args.get("max_turns"),
                               session_id=kwargs.get("session_id"), commit_sha=sha, dirty=dirty)
        except runner.EscalateError as exc:
            runlock.release()
            log.append("failed_to_start", **row, detail=str(exc))
            return _error(f"Claude Code could not be started: {exc}")

        log.append("launched", **row, run=run.id, pid=run.pid, max_turns=run.max_turns)
        return _json({
            "status": "running", "run": run.id, "pid": run.pid, "workdir": str(workdir),
            "max_turns": run.max_turns,
            "timeout_s": int(cfg["background_timeout_s"]),
            "next": "It is working in the background — this call did not wait for it, and nothing "
                    "else is blocked. Tell the user it started, in which directory, and that you "
                    "will report when it is done. Call claude_status when they next write or ask; "
                    "do not launch a second one, and do not edit that checkout while it runs.",
        })

    def _authorise(self, args: Dict[str, Any], workdir: Path, ticket: Optional[Path],
                   brief: str, dirty: Optional[int]) -> tuple:
        """The yes, from whichever side of the fence this call is on.

        In an interactive session it is the gate, asked now. In a dispatched worker there is
        nobody to ask -- the gate fails closed and would simply refuse -- so the yes is the
        one-time token the card carries, minted by `claude_card` in the session where a human
        WAS present. Consuming it here is what makes one approval authorise exactly one run.

        The branch is on the environment, not on an argument: a model cannot put itself on
        the worker side of it by passing a flag.
        """
        if os.environ.get("HERMES_SESSION_SOURCE") != WORKER_MARKER:
            return self._ask_user(workdir, ticket, brief, dirty)
        ok, why = approval_token.consume(str(args.get("approval_token") or ""),
                                         brief, str(workdir))
        if ok:
            return True, {"action": "token", "reason": "approval carried from the card"}
        return False, {"action": "no_token", "reason": why, "blocked_no_human": True}

    def _ask_user(self, workdir: Path, ticket: Optional[Path], brief: str,
                  dirty: Optional[int]) -> tuple:
        """Put it to the user before anything starts.

        The rule_key is per workdir: the gate remembers an [a]lways answer per key, and the
        scope a person can reason about here is "hand work to Claude Code in this
        project" — there is no ticket to key it to when the task is a brief.
        """
        head = " ".join(brief.split())[:_BRIEF_IN_PROMPT]
        tree = (f" The checkout has {dirty} uncommitted change(s) it may edit on top of."
                if dirty else "")
        where = f" Ticket: {ticket.relative_to(workdir)}." if ticket else ""
        reason = (f"Hand work to Claude Code on the Max subscription, running in {workdir}. "
                  f"It gets an unsandboxed shell there and runs in the background until it is "
                  f"done.{where}{tree} The brief: {head}")
        try:
            gate = self._approve("claude_task", reason, f"claude_task:{workdir}")
        except Exception as exc:  # noqa: BLE001 - a broken gate must not become a hand-off
            return False, {"action": "error", "reason": f"{type(exc).__name__}: {exc}"}
        allowed = bool(gate.get("allowed", gate.get("approved", False)))
        if not allowed and "no interactive user" in str(gate.get("reason") or ""):
            gate["blocked_no_human"] = True
        return allowed, gate

    def _brief(self, brief: str, ticket: Optional[Path], workdir: Path) -> str:
        """What the receiver is told. The user's words first, because they are the task.

        A ticket is named, not inlined: it is on disk in the run's own cwd and was written
        to be read cold. Nothing else from this conversation goes in.
        """
        lines = [brief]
        if ticket is not None:
            lines += ["", f"The ticket for this work is {ticket.relative_to(workdir)}. Read it: it "
                          "states the acceptance criteria and what is out of scope."]
        lines += ["", "Finish by running the acceptance command this names, and do not report done "
                      "until it passes. Touch nothing the task does not cover. Leave the work "
                      "uncommitted unless the task says otherwise."]
        return "\n".join(lines)

    # -- polling ----------------------------------------------------------------------

    def status(self, args: Dict[str, Any], **kwargs: Any) -> str:
        cfg = settings.load()
        run = self._resolve(args)
        if run is None:
            asked = str(args.get("run") or "").strip()
            return _json({"status": "idle", "run": asked or None,
                          "next": f"No run with id {asked}." if asked else
                                  "No Claude Code run has been handed off from this machine yet."})
        common = {"door": "claude_status", "run": run.id, "workdir": run.workdir,
                  "session_id": kwargs.get("session_id")}

        if run.collected:
            # Idempotent on purpose: polling twice must not write a second outcome line,
            # and the model does poll twice. It must also not tell a different story the
            # second time -- a limit hit reported once and then dropped would read as an
            # ordinary failure, which is the one failure with a different next move.
            return _json({**self._report(cfg, run, run.outcome), "collected": True})

        result = background.collect(cfg, run, self.clock())
        if result is None:
            seen = background.progress(run)
            return _json({"status": "running", "run": run.id, "pid": run.pid,
                          "workdir": run.workdir, "elapsed_s": run.elapsed(self.clock()),
                          "turns": seen["turns"], "last_tool": seen["last_tool"],
                          "max_turns": run.max_turns,
                          "next": "Still working. Tell the user how long it has been and what it "
                                  "last did, and get on with something else; do not relaunch and "
                                  "do not edit that checkout. Poll again when they ask."})
        return _json(self._finish(cfg, run, result, common))

    def stop(self, args: Dict[str, Any], **kwargs: Any) -> str:
        cfg = settings.load()
        run = self._resolve(args)
        if run is None:
            return _json({"status": "idle", "next": "There is no run to stop."})
        if not run.alive and run.collected:
            return _json({"status": "finished", "run": run.id, "ok": bool(run.outcome.get("ok")),
                          "run_result": run.outcome,
                          "next": "It had already finished, so nothing was killed. " +
                                  _NEXT_AFTER_FINISH})
        background.stop(run)
        result = background.collect(cfg, run, self.clock())
        out = self._finish(cfg, run, result, {"door": "claude_stop", "run": run.id,
                                              "workdir": run.workdir,
                                              "session_id": kwargs.get("session_id")},
                           decision="stopped")
        out["status"] = "stopped"
        out["next"] = ("It was killed. Whatever it had already changed is still in that checkout, "
                       "uncommitted: read git status and git diff there before anything else, and "
                       "tell the user what state it was left in.")
        return _json(out)

    def _resolve(self, args: Dict[str, Any]) -> Optional[background.Run]:
        asked = str(args.get("run") or "").strip()
        return background.read(asked) if asked else background.latest()

    def _finish(self, cfg: dict, run: background.Run, result: Optional[runner.RunResult],
                common: dict, decision: str = "ran") -> Dict[str, Any]:
        """The one place a finished run becomes a lockout and a log line."""
        if result is None:  # stop() raced the process finishing on its own
            return self._report(cfg, run, run.outcome)
        if result.limit_hit:
            stated = runner.reset_time(result.result, self.clock(), cfg["timezone"])
            lock = lockout.Lockout(stated or self.clock() + float(cfg["limit_fallback_s"]),
                                   "stated" if stated else "fallback", result.result)
            lockout.write(lock)
        log.append(decision, **common, ok=result.ok, limit_hit=result.limit_hit, cost=result.cost,
                   turns=result.turns, duration_s=result.duration_s, subtype=result.subtype,
                   claude_session_id=result.session_id)
        return self._report(cfg, run, result.as_dict(int(cfg["result_chars"])))

    def _report(self, cfg: dict, run: background.Run, outcome: Dict[str, Any]) -> Dict[str, Any]:
        """How a finished run reads, from the record alone -- so the first poll and the
        tenth say the same thing. The reset time is re-read from the lockout rather than
        kept in the record: by the tenth poll it may have expired, and "locked out until a
        time that has passed" is worse than not mentioning it."""
        out: Dict[str, Any] = {"status": "finished", "run": run.id,
                               "ok": bool(outcome.get("ok")), "run_result": outcome,
                               "next": _NEXT_AFTER_FINISH}
        if outcome.get("limit_hit"):
            lock = lockout.read(self.clock())
            until = runner.when(lock.until, cfg["timezone"]) if lock else None
            out["limit_hit"] = True
            out["until"] = until
            out["next"] = (f"Claude Code hit a limit before finishing; nothing it did counts as "
                           f"done. Read git status in {run.workdir}, tell the user it is locked "
                           + (f"out until {until}" if until else "out") +
                           ", and continue locally or stop.")
        return out


def register(ctx, handoff: Optional[Handoff] = None,
             mode_of: Optional[Callable[[Dict[str, Any]], str]] = None) -> Handoff:
    """Into the ``coding`` toolset, like everything else here: under
    ``agent.coding_context: focus`` Hermes collapses the tool list to that toolset, so a
    tool registered anywhere else silently vanishes.

    Synchronous handlers, same as ``tool.py`` — but for a different reason. There the 300 s
    ``_run_async`` cap would abandon a 380 s subprocess; here nothing is waited on at all,
    so there is nothing an async handler would buy.
    """
    handoff = handoff or Handoff(mode_of=mode_of)
    ctx.register_tool(name="claude_task", toolset="coding", schema=TASK_SCHEMA,
                      handler=handoff.task,
                      description="Hand work to Claude Code on this machine, in the background, "
                                  "after the user confirms. For work the user asked to hand over.",
                      emoji="🤝")
    ctx.register_tool(name="claude_status", toolset="coding", schema=STATUS_SCHEMA,
                      handler=handoff.status,
                      description="Progress or outcome of a handed-off Claude Code run.",
                      emoji="📡")
    ctx.register_tool(name="claude_stop", toolset="coding", schema=STOP_SCHEMA,
                      handler=handoff.stop,
                      description="Kill a handed-off Claude Code run and collect what it did.",
                      emoji="🛑")
    return handoff
