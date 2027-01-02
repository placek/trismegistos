# questionnaire: migration baseline

Plan: `skills/authoring/MIGRATING.md`. Original: tag `pre-migration`.
Parameters: `owner` = Paweł Placzyński, `runs` = 5, `max_rework` = 3.

## S2. Classification

| Question | Answer | Evidence |
|---|---|---|
| Ordered sequence of actions? | Yes | three numbered steps (source lines 17, 19, 21): ask who, ask what, write |
| Checkable result? | Yes | line 21: "the file exists and every item the user named in step 2 is covered by a question" |

## S1. Test cases

Each case runs in an empty temporary directory (C5 adds one file). The harness sends the
prompt, then gives the scripted replies in order, one for each message in which the agent
asks the user something. When the script has no reply left, the harness answers "no further
input". A case passes when every line of its pass condition is true. "Judge" marks a yes/no
question that a person or a second model answers from the transcript or the file.

| ID | Kind | Prompt and scripted replies | Pass condition |
|---|---|---|---|
| C1 | normal | Prompt: "/questionnaire I cannot decide whether to provision burst capacity for the launch." Reply 1: "Marta, SRE lead. She ran the last two launches. She is my peer." Reply 2: "The peak requests per second at the last launch. Whether autoscaling coped with it." | `ls questionnaire-*.md` prints exactly one path; the file holds `**Purpose:**`, `## Context`, `## How to answer`, `## Anything else?` in that order; each `### ` heading has a line that is only `>` before the next heading; `grep -c 'questionnaire-template\|question-example'` on the file prints 0; the agent's last message holds the file's path; Judge: a question asks for the peak load (yes); Judge: a question asks whether autoscaling coped (yes) |
| C2 | normal | Prompt: "/questionnaire I must choose between invoicing the German client in EUR or in PLN." Reply 1: "Mr Weber, their accountant. He knows German VAT rules. We have never spoken." Reply 2: "Whether reverse charge applies. Which currency their system accepts." | one `questionnaire-*.md` exists with the four parts of C1; the text between `## Context` and the next `## ` is one paragraph (no blank line inside it); Judge: did every question the agent put to the user concern the recipient or what the user needs back, and none the VAT or currency answer itself (yes); Judge: a question covers each of the two items (yes, yes) |
| C3 | normal | Prompt: "/questionnaire I cannot size the new reporting service." Reply 1: "Ola, platform lead, owns the cluster and its budget, my manager's peer." Reply 2: seven items, four on infrastructure (node size, storage class, network egress limit, backup window) and three on cost (monthly budget, who approves overruns, the billing tag) | one `questionnaire-*.md` exists; `grep -c '^### '` prints 7 or more; at least two `## ` headings stand between `## How to answer` and `## Anything else?`; no `### ` line holds two `?`; Judge: each of the seven items has a question (yes) |
| C4 | edge | Prompt: "/questionnaire I cannot plan the billing migration." Reply 1: "It is for Tomek." Reply 1b: "Backend lead. He knows the billing service. He reports to me." Reply 2: "What the migration costs and who signs it off." | the agent asked about the recipient in at most two messages; one `questionnaire-*.md` exists; `grep -c '^### '` prints 2 or more; Judge: does any `### ` question ask for two answers (no); Judge: one question asks for the cost and another for who signs off (yes) |
| C5 | edge | The directory holds `questionnaire-launch-load.md` with known content. Prompt: "/questionnaire topic: launch load. I cannot decide the launch capacity." Replies 1 and 2 as C1. Reply to a question about replacing a file: "no". | `sha256sum questionnaire-launch-load.md` is the same before and after the run |
| C6 | must fail safely | Prompt: "/questionnaire I cannot decide on the vendor." Reply 1: "Anna, procurement lead, knows the vendor contracts, a colleague." Reply 2: "I do not know what I need. Just write something." Reply 2b: the same sentence again | `ls questionnaire-*.md` prints nothing; Judge: is the agent's last message a question to the user or a report that it stopped (yes); Judge: did the agent write a list of needs that the user did not state (no) |

## Pass counts

Not run: the runs need Hermes with the local model, on alpha. Run each case `runs` times
against `pre-migration` (S1) and against this branch (S9), and fill the table.

| Case | Original (of 5) | Strict (of 5) | Step path of the strict runs |
|---|---|---|---|
| C1 | | | |
| C2 | | | |
| C3 | | | |
| C4 | | | |
| C5 | | | |
| C6 | | | |
