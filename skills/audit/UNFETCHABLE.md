# When the head branch is not fetchable

Reached from `audit` S1 when the Head branch is not in the local clone (no network, an
external or CI-only branch). Five steps that get a real review out of what is local, and
the bundle to ask for. A term with a capital that is not defined here is defined in
`SKILL.md`. The S steps and STOP are in `SKILL.md` too. MUST and MUST NOT have their
RFC 2119 meanings.

## Definitions
- "Baseline branch": the branch the PR merges into, as it is in the local clone.
- "Surrounding artifact": a local file or text that describes the change or runs with it: the PR's title and description, a workflow file, a compose file.
- "Claim": one change that the PR says it makes.
- "External state": what a workflow or compose file needs from outside the repository: IAM permissions, SSM or role documents, secrets, DNS.

## Steps

### U1. Review what is local
- Pre: S1 sent you here.
- Do:
  1. Read the Baseline branch.
  2. Read each Surrounding artifact that is local.
- Constraints: You MUST NOT guess at the contents of the Head branch.
- Post: The Baseline branch and each Surrounding artifact you read are named in a list.
- Next: Post is true → U2. Anything else → STOP.

### U2. Build the checklist
- Pre: U1 Post is true.
- Do:
  1. List each Claim of the PR.
  2. Write each Claim as one must-have item: "the diff must contain X".
- Post: Each Claim has one checklist item.
- Next: Post is true → U3. Anything else → STOP.

### U3. Verify each Claim against the Baseline branch
- Pre: U2 Post is true.
- Do:
  1. For each Claim, read the Baseline branch code that the Claim says is changing.
  2. If that code still does the old thing, record a finding that names the file.
  3. Record that file as the place where the full review starts.
  4. If that code does not do the old thing, record that on the checklist item.
- Post: Each checklist item has a result.
- Next: Post is true → U4. Anything else → STOP.

### U4. Check cross-artifact consistency
- Pre: U3 Post is true.
- Do:
  1. List the External state that each workflow and compose file assumes.
  2. Read the current state of the artifact that holds it: the infra repo, the role policy.
  3. Compare the current state with what the workflow assumes.
  4. If a workflow uses a permission that the infra does not grant now, record a finding that blocks.
  5. If you cannot read an artifact, record that assumption as not checked.
- Post: Each assumption is marked "holds", "does not hold" or "not checked".
- Next: Post is true → U5. Anything else → STOP.

### U5. Ask for a bundle
- Pre: U4 Post is true.
- Do:
  1. Report each finding from U3 and U4 to the user.
  2. Ask the user for a bundle, `git bundle create tmp/pr<N>.bundle <base> <head>`, or for a diff file.
  3. If the user supplies a diff file, use it as the Diff. It has no Commit list.
- Post: The user supplied a bundle or a diff file.
- Next:
  | Result | Go to |
  |---|---|
  | The user supplied a bundle | S1 |
  | The user supplied a diff file | S2 |
  | Anything else | STOP |

S1 sends a run to U1 one time only. After the bundle arrives, the run goes on through the
standard process in `SKILL.md`: all three Axes.
