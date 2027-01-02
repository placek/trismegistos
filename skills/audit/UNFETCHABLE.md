# When the head branch is not fetchable

Reached from `audit` S1 when the head branch is not in the local clone (no network, an external
or CI-only branch). Five steps that get a real review out of what is local, and the bundle to
ask for. The S steps, "Diff" and "Commit list" are in `SKILL.md`. Numbered steps; `method` holds
the defaults.

- "Baseline branch": the branch the PR merges into, as it is in the local clone.

### U1. Review what is local
1. Read the Baseline branch.
2. Read each local artifact that describes the change or runs with it: the PR's title and description, workflow files, compose files.
- MUST NOT guess at the contents of the head branch.
- Post: the Baseline branch and each artifact you read are named in a list.

### U2. Build the checklist
1. Write each change that the PR claims as one must-have item: "the diff must contain X".
- Post: each claim has one checklist item.

### U3. Verify each claim against the Baseline branch
1. For each claim, read the Baseline branch code that it says is changing.
2. If that code still does the old thing, record a finding that names the file. The full review starts there.
3. If it does not, record that on the checklist item.
- Post: each checklist item has a result.

### U4. Check cross-artifact consistency
1. List what each workflow and compose file assumes outside the repository: IAM permissions, SSM or role documents, secrets, DNS.
2. Read the current state of the artifact that holds it: the infra repo, the role policy.
3. If a workflow uses a permission that the infra does not grant now, record a finding that blocks.
4. If you cannot read an artifact, record that assumption as not checked.
- Post: each assumption is marked "holds", "does not hold" or "not checked".

### U5. Ask for a bundle
1. Report each finding from U3 and U4 to the user.
2. Ask for a bundle, `mkdir -p tmp && git bundle create tmp/pr<N>.bundle <base>..<head>`, or for a diff file.
3. From a bundle, run `git fetch <bundle> <head>`. The Head is what `git rev-parse FETCH_HEAD` prints.
- Post: the user supplied a bundle or a diff file.
- Next: the user supplied a bundle → S1, then the whole process: all three axes.
- Next: the user supplied a diff file → S2. The file is the Diff, and there is no Commit list.
