"""``escalate``, ``escalation_mode``, ``escalation_status``.

The shape of the thing: a local attempt always goes first (a `delegate_task` child when
this was written; delegation is a kanban card now). When its acceptance check fails, the orchestrator parks the work and calls ``escalate`` with the
failure output. Laya is asked one question about that observed failure, the answer is put
to the **user** through Hermes' human-approval gate, and only a human yes runs
``claude -p``. Every path writes one line to the decision log.

Two deliberate choices worth not undoing:

**Synchronous handlers.** Not for the reason first assumed. The thread-local approval
callback turned out not to matter: measured, the gate prompts from a worker thread as
readily as from the main one (``_presence()`` reports no callback on either, and
``_is_interactive_cli()`` prompts on stdin directly). The real constraint is
``model_tools._run_async``, which bridges an ``is_async=True`` handler through
``future.result(timeout=300)`` — a hardcoded 300 s cap, below this plugin's own 380 s
timeout, so an async handler would be cut off before the subprocess it started. Sync also
avoids the "event loop is closed" class of bug that Hermes' own image-generation tool
documents. A test pins ``is_async is False`` so this is not quietly "fixed" by someone who
discovers the thread-local is not involved.

**The gate, not a token.** An earlier design had ``escalate`` return a proposal plus a
``sha256(brief + workdir)`` token and require it back. That is not a safeguard: the model
has a shell and can compute the hash, and even a random nonce is handed to the model in
the proposal. ``request_tool_approval`` is the same gate that guards Tier-2 dangerous
shell commands — its own docstring says the LLM cannot skip it — and it fails closed.
"""
from __future__ import annotations

import contextlib
import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

from . import judge, lockout, log, outcomes, runlock, runner, settings

MODES = ("local", "auto", "claude")

# `description` and `parameters`, not a bare JSON Schema: the registry splices this in as
# the `function` object and schema_sanitizer replaces a missing `parameters` with {}, so a
# bare schema would advertise no arguments at all. register_tool's description= kwarg never
# reaches the model -- it only feeds tool_search.
ESCALATE_SCHEMA = {
    "description": "Ask to run Claude Code on a ticket the local model already failed. Asks Laya, "
                   "then asks the user through the human-approval gate; runs nothing without a yes.",
    "parameters": {
    "type": "object",
    "properties": {
        "ticket": {"type": "string",
                   "description": "Path to the docs/issues/ ticket. It IS the brief: Claude Code reads "
                                  "it from its own working directory. Must be inside workdir."},
        "workdir": {"type": "string",
                    "description": "The project checkout. Must be under escalate.workdir_roots."},
        "failure": {"type": "string",
                    "description": "The acceptance check's output from the local attempt that just "
                                   "failed, trimmed to the lines that show the failure. Required: "
                                   "this is judged on an observed failure, not a prediction."},
        "attempt": {"type": "string",
                    "description": "One line on what the failed attempt did and why you think it failed."},
        "max_turns": {"type": "integer",
                      "description": "Override the turn cap; clamped to escalate.max_turns_ceiling."},
    },
    "required": ["ticket", "workdir", "failure"],
    },
}
MODE_SCHEMA = {
    "description": "Set or show this session's escalation policy: local never escalates, auto lets "
                   "Laya advise and you confirm, claude skips Laya and still asks you.",
    "parameters": {"type": "object",
                   "properties": {"mode": {"type": "string", "enum": list(MODES)}}},
}
STATUS_SCHEMA = {
    "description": "The session's escalation mode, and whether Claude Code is rate-limited.",
    "parameters": {"type": "object", "properties": {}},
}
RECORD_SCHEMA = {
    "description": "Record a checkable task's outcome AFTER you have run its acceptance "
                   "check yourself — your own inline work as well as a delegated attempt. "
                   "One row per task, written when the verdict is known; it joins the Laya "
                   "probability that preceded the turn so the effort and escalation "
                   "thresholds can be read, not guessed. Checkable means there is an "
                   "acceptance command to run: a conversational turn records no row. A "
                   "checkable task with no row is itself a finding.",
    "parameters": {
    "type": "object",
    "properties": {
        "ticket": {"type": "string",
                   "description": "The docs/issues/ ticket path the attempt was working."},
        "receiver": {"type": "string", "enum": list(outcomes.RECEIVERS),
                     "description": "Who did the work: 'inline' (you, directly), 'claude' (Claude "
                                    "Code: a claudius card or an escalated run), 'heavy' (a "
                                    "heavy card), or 'child' (legacy: a delegate_task child, "
                                    "no longer used)."},
        "verdict": {"type": "string", "enum": list(outcomes.VERDICTS),
                    "description": "The verdict YOUR OWN run of the acceptance check gave: "
                                   "'pass' or 'fail'. The receiver's report is not evidence."},
        "acceptance": {"type": "string",
                       "description": "The acceptance command that produced the verdict."},
        "effort": {"type": "string",
                   "description": "The reasoning-effort level the turn ran at "
                                  "(low/medium/xhigh). Best-effort: the authoritative level "
                                  "is the shim's, reached through the turn join."},
        "turn": {"type": "string",
                 "description": "The last user message of the turn the attempt answered. "
                                "Hashed to the correlation key that joins this row to the "
                                "effort decision for that turn."},
    },
    "required": ["ticket", "receiver", "verdict", "acceptance", "turn"],
    },
}


def _json(data: Any) -> str:
    return json.dumps(data, indent=1, default=str)


def _error(message: str) -> str:
    return _json({"error": message})


def conversation_root(session_id: str) -> str:
    """The session's lineage root in Hermes' session DB. Compression rotates a session id;
    the root stays, so a mode keyed by it survives compression mid-task."""
    try:
        from hermes_state import SessionDB
    except ImportError:
        return session_id
    db = None
    try:
        db = SessionDB(read_only=True)
        return db.get_conversation_root(session_id) or session_id
    except Exception:  # noqa: BLE001 - a mode is not worth failing a call over
        return session_id
    finally:
        close = getattr(db, "close", None)
        if callable(close):
            with contextlib.suppress(Exception):
                close()


def request_approval(tool_name: str, reason: str, rule_key: str) -> dict:
    """Hermes' human-approval gate. Imported here so the plugin loads outside Hermes and
    so a test can replace this one function."""
    from tools.approval import request_tool_approval
    return request_tool_approval(tool_name, reason, rule_key=rule_key)


class Escalator:
    def __init__(self, approver=request_approval, judger=judge.ask, runner_fn=runner.run,
                 clock=time.time) -> None:
        self._modes: Dict[str, str] = {}
        self._roots: Dict[str, str] = {}
        self._approve = approver
        self._judge = judger
        self._run = runner_fn
        self.clock = clock

    # -- session mode ---------------------------------------------------------------

    def _conversation(self, kwargs: Dict[str, Any]) -> str:
        sid = str(kwargs.get("session_id") or "")
        if not sid:
            return ""
        if sid not in self._roots:
            root = conversation_root(sid) or sid
            if root == sid:
                return sid
            self._roots[sid] = root
        return self._roots[sid]

    def _mode(self, kwargs: Dict[str, Any]) -> str:
        return self._modes.get(self._conversation(kwargs), "auto")

    def mode_for(self, kwargs: Dict[str, Any]) -> str:
        """This conversation's mode, for the other door onto the same rung (handoff.py).

        The mode is per-conversation state held in this instance, and `local` means the
        whole rung is off -- not just the failure-driven path -- so the hand-off tools have
        to be able to read it without owning a second copy of it.
        """
        return self._mode(kwargs)

    def mode(self, args: Dict[str, Any], **kwargs: Any) -> str:
        wanted = args.get("mode")
        if wanted is None:
            return _json({"mode": self._mode(kwargs)})
        if wanted not in MODES:
            return _error(f"mode must be one of {list(MODES)}")
        self._modes[self._conversation(kwargs)] = wanted
        return _json({"mode": wanted, "means": {
            "local": "escalation refuses before Laya is even asked",
            "auto": "Laya advises, you confirm",
            "claude": "Laya is skipped, you still confirm",
        }[wanted]})

    def status(self, args: Dict[str, Any], **kwargs: Any) -> str:
        cfg = settings.load()
        lock = lockout.read(self.clock())
        running = runlock.holder()
        return _json({
            "mode": self._mode(kwargs),
            "enabled": bool(cfg["enabled"]),
            "locked_out": lock is not None,
            "until": runner.when(lock.until, cfg["timezone"]) if lock else None,
            "reset_source": lock.source if lock else None,
            # A run in flight is the other reason escalate refuses, and without it here the
            # refusal reads as a bug rather than as something already happening.
            "in_flight": running.waiting() if running else None,
            "judge_url": cfg["judge_url"],
        })

    # -- the outcome ledger -----------------------------------------------------------

    def record(self, args: Dict[str, Any], **kwargs: Any) -> str:
        """One ledger row per delegated attempt, written by the orchestrator after it has
        run the acceptance check itself. The verdict is the caller's, not the receiver's:
        this exists so the two thresholds stop being guesses (see outcomes.py)."""
        receiver = str(args.get("receiver") or "").strip()
        verdict = str(args.get("verdict") or "").strip()
        ticket = str(args.get("ticket") or "").strip()
        acceptance = str(args.get("acceptance") or "").strip()
        effort = str(args.get("effort") or "").strip()
        turn = str(args.get("turn") or "")

        if receiver not in outcomes.RECEIVERS:
            return _error(f"receiver must be one of {list(outcomes.RECEIVERS)}")
        if verdict not in outcomes.VERDICTS:
            return _error(f"verdict must be one of {list(outcomes.VERDICTS)}")
        if not ticket:
            return _error("ticket is required: the docs/issues/ path the attempt worked")
        if not acceptance:
            return _error("acceptance is required: the command that produced the verdict")
        if not turn.strip():
            return _error("turn is required: the last user message, so the row joins to "
                          "the effort decision for that turn")

        key = outcomes.turn_key(turn)
        outcomes.append(ticket=ticket, receiver=receiver, verdict=verdict,
                        acceptance=acceptance, effort=effort, turn_key=key,
                        session_id=kwargs.get("session_id"))
        return _json({"status": "recorded", "verdict": verdict, "receiver": receiver,
                      "turn_key": key})

    # -- escalation -----------------------------------------------------------------

    def escalate(self, args: Dict[str, Any], **kwargs: Any) -> str:
        cfg = settings.load()
        mode = self._mode(kwargs)
        now = self.clock()
        common = {"mode": mode, "session_id": kwargs.get("session_id")}

        if not cfg["enabled"]:
            log.append("off", **common)
            return _json({"status": "off",
                          "next": "Escalation is disabled in escalate.yaml. Do the work locally "
                                  "or hand the task back to the user."})
        if mode == "local":
            log.append("disabled_mode", **common)
            return _json({"status": "refused", "mode": mode,
                          "next": "This session is in /routing-mode local, so nothing was asked "
                                  "and no quota is at stake. Retry with a tighter brief or do the "
                                  "work inline, and say which."})

        failure = str(args.get("failure") or "").strip()
        if not failure:
            log.append("bad_input", **common)
            return _error("failure is required: this is judged on an observed local failure, not "
                          "a prediction. Run the acceptance check, then pass its output.")
        try:
            workdir = runner.check_dir(str(args.get("workdir") or ""), cfg["workdir_roots"])
            ticket = runner.check_ticket(str(args.get("ticket") or ""), workdir)
        except runner.EscalateError as exc:
            log.append("bad_input", **common, detail=str(exc))
            return _error(str(exc))

        rel = ticket.relative_to(workdir)
        lock = lockout.read(now)
        if lock:
            until = runner.when(lock.until, cfg["timezone"])
            log.append("locked_out", **common, ticket=str(rel), until=lock.until)
            return _json({"status": "locked_out", "until": until, "reset_source": lock.source,
                          "next": f"Claude Code is rate-limited until {until}. Tell the user, and "
                                  "continue locally or stop — calling again before then refuses."})

        # The lock is taken before the gate, not just around the run: a second session
        # should not be proposing the same escalation while this one waits on an answer.
        # Everything from here is wrapped so no exit path leaves it held.
        held = runlock.acquire(str(rel))
        if held is not None:
            log.append("in_flight", **common, ticket=str(rel), holder=held.waiting())
            return _json({"status": "in_flight", "holder": held.waiting(),
                          "next": "An escalated run is already in flight, in this session or "
                                  "another. Two claude processes in one checkout turn a "
                                  "half-applied change into an unreadable one. Wait for it, or "
                                  "tell the user what is running."})
        try:
            return self._propose_and_run(cfg, args, kwargs, common, mode, now,
                                         workdir, ticket, rel, failure)
        finally:
            runlock.release()

    def _propose_and_run(self, cfg, args, kwargs, common, mode, now,
                         workdir: Path, ticket: Path, rel: Path, failure: str) -> str:
        sha, dirty = runner.git_state(workdir)
        state = self._judge_state(cfg, ticket, failure)
        verdict = judge.Verdict(None, None, None, "skipped: this session is in /routing-mode claude") \
            if mode == "claude" else self._judge(cfg, "beyond_local", state)

        approved, gate = self._ask_user(cfg, rel, verdict, failure, dirty)
        row = {**common, "ticket": str(rel), "workdir": str(workdir),
               "p_beyond": verdict.p, "threshold": verdict.threshold,
               "judge_error": verdict.error, "commit_sha": sha, "dirty": dirty,
               "gate": gate.get("reason") or gate.get("action")}
        if not approved:
            decision = "blocked_no_human" if gate.get("blocked_no_human") else "refused"
            log.append(decision, **row)
            return _json({"status": "refused", "mode": mode, "judge": verdict.sentence(),
                          "gate": gate,
                          "next": "Not approved, so nothing ran and no quota was spent. Retry with "
                                  "a tighter brief or a smaller slice, or do the work inline — and "
                                  "say which. Do not ask again for this ticket."})

        brief = self._brief(rel, failure, str(args.get("attempt") or ""))
        try:
            result = self._run(cfg, brief, workdir, args.get("max_turns"))
        except runner.EscalateError as exc:
            log.append("failed_to_start", **row, detail=str(exc))
            return _error(f"Claude Code could not be started: {exc}")

        until = None
        if result.limit_hit:
            stated = runner.reset_time(result.result, now, cfg["timezone"])
            lock = lockout.Lockout(stated or now + float(cfg["limit_fallback_s"]),
                                   "stated" if stated else "fallback", result.result)
            lockout.write(lock)
            until = runner.when(lock.until, cfg["timezone"])

        log.append("ran", **row, ok=result.ok, limit_hit=result.limit_hit, cost=result.cost,
                   turns=result.turns, duration_s=result.duration_s,
                   claude_session_id=result.session_id)
        out = {"status": "ran", "ok": result.ok, "mode": mode, "judge": verdict.sentence(),
               "run": result.as_dict(int(cfg["result_chars"]))}
        if result.limit_hit:
            out["limit_hit"] = True
            out["until"] = until
            out["next"] = (f"Claude Code hit a limit before finishing; nothing it did counts. Park "
                           f"whatever it left (git stash push -m \"escalate {rel}\"), tell the user "
                           f"it is locked out until {until}, and continue locally or stop. Calling "
                           "again before then refuses.")
        else:
            out["next"] = ("Run the ticket's acceptance command yourself and read git diff --stat. "
                           "The report is a claim; only your own run is evidence.")
        return _json(out)

    # -- the pieces the flow leans on -----------------------------------------------

    def _judge_state(self, cfg: dict, ticket: Path, failure: str) -> str:
        """Ticket then failure, each pre-trimmed.

        laya_judge.ask keeps the TAIL of whatever it is handed, so leaving the trimming to
        it would silently drop the ticket and judge the failure alone. Budget both halves
        here and that slice becomes a no-op.
        """
        try:
            body = ticket.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            body = f"(the ticket could not be read: {exc})"
        head = body.strip()[: int(cfg["ticket_chars"])]
        tail = failure.strip()[-int(cfg["failure_chars"]):]
        return f"{head}\n\n--- the local attempt failed its acceptance check: ---\n{tail}"

    def _ask_user(self, cfg: dict, rel: Path, verdict: judge.Verdict, failure: str,
                  dirty: Optional[int]) -> tuple:
        """Put it to the user. The reason names the ticket, because the gate remembers an
        [a]lways answer per rule_key — a constant key would let one "always" disable
        confirmation for every future escalation."""
        last = failure.strip().splitlines()[-1][:160] if failure.strip() else "(none)"
        # The dirty count belongs in the prompt, not only the log. Hermes' checkpoints
        # cover edits Hermes makes and not a subprocess's, so "this run is about to work on
        # top of uncommitted changes" is something to know at the moment of consent.
        tree = (f" The checkout has {dirty} uncommitted change(s) it may edit on top of."
                if dirty else "")
        reason = (f"Run Claude Code on the Max subscription for ticket {rel}, which the local "
                  f"model already failed. It gets an unsandboxed shell in that checkout. "
                  f"{verdict.sentence()}{tree} Failing check: {last}")
        try:
            gate = self._approve("escalate", reason, f"escalate:{rel}")
        except Exception as exc:  # noqa: BLE001 - a broken gate must not become an escalation
            return False, {"action": "error", "reason": f"{type(exc).__name__}: {exc}"}
        allowed = bool(gate.get("allowed", gate.get("approved", False)))
        if not allowed and "no interactive user" in str(gate.get("reason") or ""):
            gate["blocked_no_human"] = True
        return allowed, gate

    def _brief(self, rel: Path, failure: str, attempt: str) -> str:
        """A pointer, not a copy. The ticket is on disk in the run's own cwd and was written
        to be read cold; the only thing Claude Code cannot find there is why the last
        attempt failed. Nothing from the orchestrator's conversation goes in."""
        lines = [
            f"Read {rel} and implement it. It is a ticket written to be worked from cold: "
            "it states what to build, its acceptance criteria and what is out of scope.",
            "",
            "Run the acceptance command the ticket names, and do not finish until it passes.",
            "Touch nothing the ticket's scope does not cover.",
            "",
            "A local model already attempted this and failed. Its failing check output:",
            failure.strip()[-2000:],
        ]
        if attempt.strip():
            lines += ["", f"What that attempt did: {attempt.strip()[:400]}"]
        return "\n".join(lines)


def register(ctx, escalator: Optional[Escalator] = None) -> Escalator:
    """Register into the ``coding`` toolset: under ``agent.coding_context: focus`` Hermes
    collapses the tool list to that toolset, so a tool anywhere else silently disappears.

    None of these is async, on purpose — see the module docstring. A test pins it.
    """
    escalator = escalator or Escalator()
    ctx.register_tool(name="escalate", toolset="coding", schema=ESCALATE_SCHEMA,
                      handler=escalator.escalate,
                      description="Ask to run Claude Code on a ticket the local model failed. "
                                  "Asks Laya, then asks the user; runs nothing without a yes.",
                      emoji="🚀")
    ctx.register_tool(name="escalation_mode", toolset="coding", schema=MODE_SCHEMA,
                      handler=escalator.mode,
                      description="Set or show this session's escalation policy (local/auto/claude).",
                      emoji="🔀")
    ctx.register_tool(name="escalation_status", toolset="coding", schema=STATUS_SCHEMA,
                      handler=escalator.status,
                      description="Escalation mode, and whether Claude Code is rate-limited.",
                      emoji="📊")
    ctx.register_tool(name="record_outcome", toolset="coding", schema=RECORD_SCHEMA,
                      handler=escalator.record,
                      description="Record a checkable task's pass/fail after you ran its "
                                  "acceptance check, inline or delegated; joins the Laya "
                                  "probability that preceded it.",
                      emoji="📒")
    return escalator
