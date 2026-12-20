# The side jobs, and the one that leaves

Every auxiliary task the orchestrator runs is a way for a conversation to reach a model
without a tool call. Where each one goes:

| task | where | why |
|---|---|---|
| `compression` | the local model (`provider: auto`) | it is handed the whole conversation, mail bodies included. Local costs a pause on the single llama.cpp slot; remote would ship everything |
| `title_generation` | off | it fires unprompted, once per session, for a string nobody reads twice |
| `vision` | Claude Haiku, through the Anthropic API | the local model has no vision, and reading an image well matters more than keeping it local. Chosen, not overlooked |

So `vision_analyze` is the one side job that leaves the machine, and it carries exactly the
image it is given. Send an image because the task needs it read; never as a way to move
content that would not be allowed on a card.

The OpenRouter pins for titles and compression stay in `config.yaml` as comments: what they
measured still holds, the premise (a profile that never holds private content) does not.
See the sixth amendment to `docs/decisions/0006`.
