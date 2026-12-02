"""Laya answers yes/no questions about the work in front of the orchestrator.

Only imported when the shim needs it, so the fixed effort modes stay stdlib-only.

Two questions, one Router. They are asked at different scopes and that is the whole
reason this file is shared rather than duplicated:

    hard          per HTTP request. "Does this turn need extended reasoning?" The
                  effort shim injects medium or xhigh from the answer.
    beyond_local  per task, over loopback via POST /judge. "The local model already
                  failed this; is the task beyond it, or was the brief loose?" The
                  escalation plugin asks before proposing Claude Code.

Both are `noul` -- the one question type Laya ships a dedicated calibration bucket for
("noul:2" in its config) -- on the `typed-decisions` checkpoint, which reads 1,024
tokens against the repository root's 512. A brief plus its instructions overruns 512
easily, and the root checkpoint scores 0.362 on typed decisions against this one's 0.766.

About the thresholds: Laya's absolute probabilities are calibrated in distribution and
neither of these questions is in it. Upstream says as much in laya/confidence.py -- the
checkpoints are over-confident as shipped and the calibration does not transfer. So both
thresholds are knobs, not constants, every decision logs the probability it came from,
and the way to set one is to read those logs and put it where the split actually falls on
your own work. Do not trust 0.5 because it looks like the middle.

`beyond_local` is asked *after* a real local failure on purpose. Predicting failure from
a brief is what the judge we deleted tried to do and never calibrated; judging an
observed failure is a much easier question, and its answer only ever reaches the user as
a proposal.

    HARD_THRESHOLD     P(hard) at or above which a turn gets xhigh      (default 0.5)
    BEYOND_THRESHOLD   P(beyond) at or above which escalation is advised (default 0.5)
    LAYA_CHECKPOINT    the checkpoint to ask                            (default typed-decisions)
"""
from __future__ import annotations

import os
import threading

# Described outcomes, not the bare words: decision models of this family score described
# options markedly better: 0.805 against 0.652 on the one published ablation of exactly
# this (Supersonic Labs' Julia-1, same question types).
QUESTIONS = {
    "hard": {
        "type": "noul",
        "instructions": (
            "The text is a turn given to a 27B local coding model that can read files, edit "
            "them and run tests, with no human help.\n"
            "Does this turn need careful, extended reasoning to get right?"
        ),
        "criteria": {
            "false": "routine: a small or mechanical change, an obvious next step, or a question with a direct answer",
            "true": "demanding: design judgement, several files, an unfamiliar API, or a debugging trace to follow",
        },
    },
    "beyond_local": {
        "type": "noul",
        "instructions": (
            "The text is a coding task that a 27B local model, with a 128k context and no "
            "human help, has already attempted and failed its acceptance check on.\n"
            "Is the task itself beyond that model, rather than a brief that needed tightening?"
        ),
        "criteria": {
            "false": "within reach: a tighter brief, a smaller slice, or a corrected acceptance "
                     "command would land it locally on a second attempt",
            "true": "beyond it: a wide refactor, a long debugging trace, or more design judgement "
                    "and code than one context can hold at once",
        },
    },
}
THRESHOLDS = {
    "hard": float(os.environ.get("HARD_THRESHOLD", "0.5")),
    "beyond_local": float(os.environ.get("BEYOND_THRESHOLD", "0.5")),
}
CHECKPOINT = os.environ.get("LAYA_CHECKPOINT", "typed-decisions")
# Laya reads 1,024 tokens on this checkpoint. Trimming to the tail keeps the ask inside
# the budget without the server refusing a long conversation or a long brief.
TAIL_CHARS = 3000


class LayaJudge:
    def __init__(self) -> None:
        from laya import Router
        # device="cpu" is not a preference, it is required. The wheel is a CUDA build
        # and torch.cuda.is_available() is true here, so the default would put a 421M
        # fp32 model on the card that Qwen already fills to within ~1.8 GB. The CPU is
        # the right home anyway: a dense 27B leaves no experts there to compete with.
        #
        # preload: a cold build is seconds, and with max_loaded=1 a switch costs a 7.4s
        # median reload on CPU. The orchestrator is waiting on every one of these.
        self.router = Router(preload=True, device="cpu")
        # One forward pass at a time. The shim serves /judge and the effort path from
        # different threads, so without this a task-scoped question and a per-turn one can
        # enter predict() together on the same Router -- and nothing documents it as
        # thread-safe. A judge call is 200-460 ms; serialising them costs less than finding
        # out the hard way. (The deleted Julia-1 server took the same lock, for the same
        # reason, in julia/server.py.)
        self._lock = threading.Lock()

    def ask(self, name: str, state: str) -> float:
        """P(true) for one named question.

        One question per call, even though Laya scores a whole request in a single
        forward pass: the two questions here take different states (a conversation turn
        against a task brief), so batching them would hand one of them text written for
        the other.
        """
        if name not in QUESTIONS:
            raise KeyError(f"no such question: {name!r}; have {', '.join(sorted(QUESTIONS))}")
        with self._lock:
            result = self.router.predict(state.strip()[-TAIL_CHARS:], {name: QUESTIONS[name]},
                                         model=CHECKPOINT)
        return float(result["answers"][name]["noul"])

    def state(self, messages) -> str:
        """The last user turn, which is what the effort applies to."""
        for message in reversed(messages):
            if message.get("role") != "user":
                continue
            content = message.get("content")
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):   # the content-parts shape
                text = "\n".join(p.get("text", "") for p in content if isinstance(p, dict))
            else:
                continue
            if text.strip():
                return text.strip()[-TAIL_CHARS:]
        return ""

    def effort(self, messages) -> tuple[str, str]:
        state = self.state(messages)
        if not state:
            return "xhigh", "no user turn to judge"
        p, threshold = self.ask("hard", state), THRESHOLDS["hard"]
        over = p >= threshold
        return ("xhigh" if over else "medium",
                f"P(hard)={p:.3f} {'>=' if over else '<'} {threshold}")
