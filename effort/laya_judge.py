"""Laya answers the yes/no question the effort shim asks per turn.

Only imported when the shim needs it, so the fixed effort modes stay stdlib-only.

One question, asked per HTTP request:

    hard          "Does this turn need extended reasoning?" The effort shim injects
                  medium or xhigh from the answer.

It is `noul` -- the one question type Laya ships a dedicated calibration bucket for
("noul:2" in its config) -- on the `typed-decisions` checkpoint, which reads 1,024
tokens against the repository root's 512. A turn plus its instructions overruns 512
easily, and the root checkpoint scores 0.362 on typed decisions against this one's 0.766.

About the thresholds: Laya's absolute probabilities are calibrated in distribution and
this question is not in it. Upstream says as much in laya/confidence.py -- the
checkpoints are over-confident as shipped and the calibration does not transfer. So the
threshold is a knob, not a constant, every decision logs the probability it came from,
and the way to set it is to read those logs and put it where the split actually falls on
your own work. Do not trust 0.5 because it looks like the middle.

    HARD_THRESHOLD     P(hard) at or above which a turn gets xhigh      (default 0.5)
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
}
THRESHOLDS = {
    "hard": float(os.environ.get("HARD_THRESHOLD", "0.5")),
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
        # One forward pass at a time. The shim handles requests on separate threads, so
        # without this two turns can enter predict() together on the same Router -- and
        # nothing documents it as thread-safe. A call is 200-460 ms; serialising them costs
        # less than finding out the hard way.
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
