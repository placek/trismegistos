---
name: routing-mode
description: Switch this session's escalation policy between local, auto and claude.
---

# Routing mode

The escalation policy for this session: whether a failed ticket may be proposed to Claude
Code, and whether Laya is consulted first. The tool is `escalation_mode`; the skill keeps
its old name because `/routing-mode` is what the user types.

The argument is the mode: `auto`, `claude` or `local`.

1. With a mode, call `escalation_mode(mode=<mode>)`. With no argument, call
   `escalation_mode()` to read the current one.
2. Tell the user the session's mode in one line, with what it means for the next failed
   ticket:
   - `auto` — Laya reads the failure and advises, then the user confirms. Every session
     starts here.
   - `claude` — Laya is not consulted; the user is still asked. "Always escalate" means
     "stop asking the classifier", never "stop asking the user".
   - `local` — never escalate. A ticket that fails its check comes back to you, and
     `escalate` refuses before Laya is even asked.

**No mode spends quota without the user's say-so.** The confirmation is a gate outside this
session's control, not a step the mode can switch off. What the mode changes is whether
Laya is asked and whether the proposal is made at all.

Use `local` when you want the model to stop offering: a long session of small tickets, or
work you would rather have done locally and slowly. Use `claude` when you already know the
next failure is going to be worth escalating and the advice is noise.

The mode lasts until this session ends, keyed to the conversation so compression does not
reset it. A new session starts in `auto`. It changes nothing else: keep delegating through
the `delegate` skill.
