# The Pass briefs

Reached from `audit` S4 (the Standards brief) and S5 (the Spec brief). Each brief is the
text a Pass gets in its prompt, word for word.

## Standards brief

Used in S4 only.

> Report, per file/hunk where relevant, (a) every place the diff violates a documented
> standard: cite the standard (file + the rule); and (b) any baseline smell you spot: name
> it and quote the hunk. Documented-standard breaches can be hard; baseline smells are
> judgement calls. Skip anything tooling enforces. Under 400 words.

## Spec brief

Used in S5 only.

> Report: (a) requirements the spec asked for that are missing or partial; (b) behaviour in
> the diff that wasn't asked for (scope creep); (c) requirements that look implemented but
> where the implementation looks wrong. Quote the spec line for each finding. Under 400
> words.
