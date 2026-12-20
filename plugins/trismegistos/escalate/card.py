"""The third door onto Claude Code, and the only one shaped like a card.

`claude_task` hands over work the user asked for, in the background, polled by hand. This one
hands the same work over as a **kanban card**, which buys four things the background handle
does not:

* a row you can look at, with a status, instead of a pid nobody remembers;
* a workspace to put a report in;
* a summary the announce watcher can read out loud when the run ends;
* `kanban_await`, so the asking session can actually wait for the answer.

The run itself is identical -- the `claudius` profile's worker calls `claude_task`, which is the
same launcher, the same run-lock, the same lockout. What is new is who holds the leash.

**Waiting has a ceiling and it is not ours.** Hermes abandons a sequential tool call at 420 s
(`agent/tool_executor.py: _DEFAULT_CONCURRENT_TOOL_TIMEOUT_S`) and a plugin tool cannot join the
exempt frozenset. So `kanban_await` caps at 380 s, and a longer run is
waited for in several calls rather than one. On the last one it marks the card, and the
announce watcher reads it out when it finally closes -- which is the only thing that still works
when the asking session is long gone.

**The board is read through the CLI, not the SQLite file.** `hermes kanban … --json` is a
contract Hermes maintains; `<root>/kanban/boards/*/kanban.db` is a schema that can change under
a plugin with no warning. Same choice, same reason, as `announce/cards.py`.
"""
from __future__ import annotations

import json
import logging
import subprocess
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import approval_token, runner, settings
from .approval import request_approval

logger = logging.getLogger(__name__)

#: The board this stack dispatches on. buddy has none: the robot reads its three capabilities
#: directly and asks nobody (the sixth amendment to docs/decisions/0006).
BOARD = "default"
#: The profile that executes these cards. NOT `claude`: every profile gets a wrapper in
#: ~/.local/bin, which precedes the nix profile on PATH, so a profile of that name shadows the
#: Claude Code binary itself -- `shutil.which("claude")` in `runner.resolve_bin` then returns
#: the wrapper and this rung launches Hermes.
ASSIGNEE = "claudius"
#: The fallback receiver: Hermes on Claude through the metered API. `heavy_card` is how the
#: orchestrator reaches it from every surface -- `kanban_create` lives in a toolset that the
#: `focus` posture drops on the Desktop and Telegram, while a plugin tool in `coding` stays.
HEAVY = "heavy"
#: What a card's title gets when `kanban_await` gives up waiting, so the announce watcher
#: knows this is one somebody stopped listening for.
AWAIT_PREFIX = "await:"
#: Hermes' own tool deadline is 420 s; past this a wait is abandoned mid-call and the model is
#: told the tool timed out, which reads to it as a failure rather than as "still working".
MAX_WAIT_S = 380.0
#: How often the board is asked. The dispatcher ticks every 10 s, so anything finer only
#: spends subprocesses.
POLL_S = 3.0
#: How much of the brief goes in the title. Enough to recognise the card in a list.
TITLE_CHARS = 60

CARD_SCHEMA = {
    "description": (
        "Hand a piece of work to Claude Code as a kanban card, and get a handle you can wait "
        "on. Use it for work the user asked to delegate: too big for a surgical edit here, in "
        "a checkout on this machine, worth the subscription. It asks the user first -- that "
        "approval is carried to the run as a one-time token, so it cannot be given by you.\n"
        "\n"
        "The card runs in the background. Wait for it with kanban_await, which returns the "
        "report and the summary; a long run needs several calls and says so. Prefer this over "
        "claude_task when you want to continue working with the result in this conversation; "
        "claude_task is the bare handle when nobody is going to wait."),
    "parameters": {
        "type": "object",
        "properties": {
            "brief": {
                "type": "string",
                "description": ("What must be true afterwards, where, and the exact command "
                                "that proves it. The receiver has none of this conversation."),
            },
            "workdir": {
                "type": "string",
                "description": "Absolute path to the checkout it works in.",
            },
            "max_turns": {
                "type": "integer",
                "description": "Optional cap on the receiver's turns; the plugin clamps it.",
            },
        },
        "required": ["brief", "workdir"],
    },
}

HEAVY_SCHEMA = {
    "description": (
        "Hand a piece of work to the `heavy` profile (Hermes on Claude, metered API billing) "
        "as a kanban card. Use it when `claudius` failed or is locked out of the subscription, "
        "or when the work is thinking over text with no checkout. It asks the user first: it "
        "spends real money. Say what claudius tried, if it did, in the brief.\n"
        "\n"
        "Wait for it with kanban_await, like any other card."),
    "parameters": {
        "type": "object",
        "properties": {
            "brief": {
                "type": "string",
                "description": ("What must be true afterwards, where, and the exact command "
                                "that proves it. The receiver has none of this conversation."),
            },
            "workdir": {
                "type": "string",
                "description": ("Absolute path to the checkout it works in. Omit for work over "
                                "text that needs no checkout."),
            },
        },
        "required": ["brief"],
    },
}

AWAIT_SCHEMA = {
    "description": (
        "Wait for a kanban card and return its result: the worker's summary, its report file "
        "if it wrote one, and why it stopped. Blocks this turn, so say what you are waiting "
        "for before you call it.\n"
        "\n"
        "A card that is still running when the wait runs out comes back with `done: false` and "
        "the same id -- call again to keep waiting, and tell the user it is still going. The "
        "card is then also marked, so the robot reads its summary out loud when it closes, "
        "which is what happens if this conversation ends first."),
    "parameters": {
        "type": "object",
        "properties": {
            "task": {"type": "string", "description": "The card id, as claude_card returned it."},
            "timeout_s": {
                "type": "integer",
                "description": ("How long to wait, in seconds. Default 300, capped at 380 — "
                                "Hermes abandons any tool call at 420 s."),
            },
        },
        "required": ["task"],
    },
}


def _json(data: Any) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False, default=str)


def _error(message: str, **extra: Any) -> str:
    return _json({"error": message, **extra})


class Cards:
    """The two handlers. The board and the gate are injected, so the policy can be tested
    against a dictionary instead of a dispatcher."""

    def __init__(self, approver: Callable = request_approval,
                 kanban: Optional[Callable[[List[str]], Any]] = None,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self._approve = approver
        self._kanban = kanban or _hermes_kanban
        self._clock = clock
        self._sleep = sleep

    # -- the door ---------------------------------------------------------------

    def create(self, args: Dict[str, Any], **kwargs: Any) -> str:
        cfg = settings.load()
        if not cfg["enabled"]:
            return _json({"status": "off",
                          "next": "Claude Code is switched off in escalate.yaml."})
        brief = " ".join(str(args.get("brief") or "").split())
        if not brief:
            return _error("brief is required: the receiver has none of this conversation.")
        brief = brief[: int(cfg["brief_chars"])]
        try:
            workdir = runner.check_dir(str(args.get("workdir") or ""), cfg["workdir_roots"])
        except runner.EscalateError as exc:
            return _error(str(exc))

        reason = (f"Hand work to Claude Code on the Max subscription as a card, running in "
                  f"{workdir}. It gets an unsandboxed shell there and runs until it is done. "
                  f"The brief: {brief[:220]}")
        try:
            gate = self._approve("claude_card", reason, f"claude_task:{workdir}")
        except Exception as exc:                            # noqa: BLE001 - a broken gate
            return _error(f"the approval gate could not be reached: {type(exc).__name__}: {exc}")
        if not bool(gate.get("allowed", gate.get("approved", False))):
            return _json({"status": "refused", "reason": gate.get("reason") or "user declined",
                          "next": "The user said no. Do not ask again in this turn and do not "
                                  "fall back to claude_task — it is the same spend behind the "
                                  "same gate."})

        try:
            token = approval_token.mint(brief, str(workdir))
        except OSError as exc:
            return _error(f"could not record the approval, so no card was created: {exc}")

        title = f"claude: {brief[:TITLE_CHARS]}"
        body = _body(brief, workdir, token, args.get("max_turns"))
        created = self._kanban(["create", title, "--assignee", ASSIGNEE, "--body", body,
                                "--workspace", str(workdir)])
        card = _card_id(created)
        if not card:
            return _error("the card could not be created; the approval token was minted and "
                          "will expire unused", kanban=created)
        logger.info("escalate: card %s for claude in %s", card, workdir)
        return _json({
            "status": "queued", "task": card, "workdir": str(workdir),
            "next": "The dispatcher picks it up on its next tick (10 s). Wait for it with "
                    "kanban_await(task) and tell the user you are waiting; do not launch "
                    "claude_task for the same work.",
        })

    def create_heavy(self, args: Dict[str, Any], **kwargs: Any) -> str:
        """A card for `heavy`. No token: it is a Hermes worker on the API, not `claude -p`,
        so the user's yes is the gate here and nothing needs to travel with the card."""
        cfg = settings.load()
        if not cfg["enabled"]:
            return _json({"status": "off", "next": "Hand-offs are switched off in escalate.yaml."})
        brief = " ".join(str(args.get("brief") or "").split())
        if not brief:
            return _error("brief is required: the receiver has none of this conversation.")
        brief = brief[: int(cfg["brief_chars"])]
        workdir: Optional[Path] = None
        if args.get("workdir"):
            try:
                workdir = runner.check_dir(str(args["workdir"]), cfg["workdir_roots"])
            except runner.EscalateError as exc:
                return _error(str(exc))
        where = f"in {workdir}" if workdir else "over text, with no checkout"
        reason = (f"Hand work to the heavy profile as a card, {where}. It runs on the metered "
                  f"Anthropic API and bills per turn. The brief: {brief[:220]}")
        try:
            gate = self._approve("heavy_card", reason, f"heavy_card:{workdir or '-'}")
        except Exception as exc:                            # noqa: BLE001 - a broken gate
            return _error(f"the approval gate could not be reached: {type(exc).__name__}: {exc}")
        if not bool(gate.get("allowed", gate.get("approved", False))):
            return _json({"status": "refused", "reason": gate.get("reason") or "user declined",
                          "next": "The user said no. Do not ask again in this turn."})
        body = brief + (f"\n\nworkdir: {workdir}" if workdir else "")
        argv = ["create", f"heavy: {brief[:TITLE_CHARS]}", "--assignee", HEAVY, "--body", body]
        if workdir:
            argv += ["--workspace", str(workdir)]
        card = _card_id(self._kanban(argv))
        if not card:
            return _error("the card could not be created.")
        logger.info("escalate: card %s for heavy %s", card, where)
        return _json({"status": "queued", "task": card,
                      "workdir": str(workdir) if workdir else None,
                      "next": "The dispatcher picks it up on its next tick (10 s). Wait for it "
                              "with kanban_await(task) and tell the user you are waiting."})

    # -- the wait ----------------------------------------------------------------

    def wait(self, args: Dict[str, Any], **kwargs: Any) -> str:
        card = "".join(ch for ch in str(args.get("task") or "") if ch.isalnum() or ch in "-_")
        if not card:
            return _error("task is required: the card id kanban_card returned.")
        try:
            budget = min(float(args.get("timeout_s") or 300), MAX_WAIT_S)
        except (TypeError, ValueError):
            budget = 300.0
        deadline = self._clock() + budget

        row: Dict[str, Any] = {}
        while True:
            row = self._show(card)
            if not row:
                return _error(f"no card {card} on the {BOARD} board.")
            status = str(row.get("status") or "")
            if status in ("done", "blocked", "archived"):
                return _json({"done": True, "task": card, "status": status, **_result(row)})
            if self._clock() >= deadline:
                break
            self._sleep(POLL_S)

        self._mark(card, row)
        return _json({
            "done": False, "task": card, "status": str(row.get("status") or "unknown"),
            "waited_s": round(budget),
            "next": "Still working. Tell the user it is running and call kanban_await again, or "
                    "leave it: the card is marked, so the robot reads its summary out loud "
                    "when it closes.",
        })

    def _show(self, card: str) -> Dict[str, Any]:
        row = self._kanban(["show", card])
        if isinstance(row, dict):
            return row.get("task") if isinstance(row.get("task"), dict) else row
        return {}

    def _mark(self, card: str, row: Dict[str, Any]) -> None:
        """Title-prefix the card so the announce watcher reads it out when it closes.

        A retitle rather than a new field: the watcher already keys on the title, the board UI
        shows it, and a human scanning the board can see which cards nobody is waiting on.
        """
        title = str(row.get("title") or "")
        if title.startswith(AWAIT_PREFIX):
            return
        self._kanban(["edit", card, "--title", f"{AWAIT_PREFIX} {title}".strip()])


def _result(row: Dict[str, Any]) -> Dict[str, Any]:
    """What the caller gets from a finished card: the words, and where the long version is."""
    runs = row.get("runs") if isinstance(row.get("runs"), list) else []
    summary = ""
    for run in reversed(runs):
        if isinstance(run, dict) and str(run.get("summary") or "").strip():
            summary = str(run["summary"]).strip()
            break
    out: Dict[str, Any] = {
        "summary": summary or str(row.get("result") or "").strip() or None,
        "assignee": row.get("assignee"),
    }
    workspace = str(row.get("workspace_path") or "")
    if workspace:
        out["workspace"] = workspace
        report = Path(workspace) / "RAPORT.md"
        # Named only when it is really there: a path to a file that does not exist sends the
        # model to read nothing and report that the worker wrote nothing.
        if report.is_file():
            out["report"] = str(report)
    if row.get("last_failure_error"):
        out["failure"] = row["last_failure_error"]
    return out


def _body(brief: str, workdir: Path, token: str, max_turns: Any) -> str:
    """The card the worker reads. One shape, because the worker only has to forward it."""
    lines = [
        brief,
        "",
        f"workdir: {workdir}",
        f"approval-token: {token}",
    ]
    if max_turns:
        lines.append(f"max-turns: {max_turns}")
    lines += [
        "",
        "Uruchom to przez claude_task z tym tokenem, pilnuj biegu przez claude_status, zapisz "
        "RAPORT.md w workspace karty i zamknij kartę jednym zdaniem w summary.",
    ]
    return "\n".join(lines)


def _card_id(created: Any) -> str:
    if isinstance(created, dict):
        for key in ("id", "task_id"):
            if created.get(key):
                return str(created[key])
        task = created.get("task")
        if isinstance(task, dict) and task.get("id"):
            return str(task["id"])
    return ""


def _hermes_kanban(args: List[str]) -> Any:
    """`hermes kanban --board default … --json`. Returns None when the CLI said nothing."""
    cmd = ["hermes", "kanban", "--board", BOARD, *args, "--json"]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("escalate: %s failed: %s", " ".join(args[:2]), exc)
        return None
    if done.returncode != 0:
        logger.warning("escalate: hermes kanban %s exited %d: %s",
                       " ".join(args[:2]), done.returncode, done.stderr.strip()[:300])
        return None
    try:
        return json.loads(done.stdout or "null")
    except ValueError:
        return None


def register(ctx, cards: Optional[Cards] = None) -> Cards:
    cards = cards or Cards()
    ctx.register_tool(name="claude_card", toolset="coding", schema=CARD_SCHEMA,
                      handler=cards.create,
                      description="Hand work to Claude Code as a card you can wait on.",
                      emoji="🗂️")
    ctx.register_tool(name="heavy_card", toolset="coding", schema=HEAVY_SCHEMA,
                      handler=cards.create_heavy,
                      description="Hand work to the heavy profile as a card you can wait on.",
                      emoji="🏋️")
    ctx.register_tool(name="kanban_await", toolset="coding", schema=AWAIT_SCHEMA,
                      handler=cards.wait,
                      description="Wait for a card and return its result.", emoji="⏳")
    return cards
