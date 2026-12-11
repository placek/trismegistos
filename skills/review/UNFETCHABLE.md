# When the head branch is not fetchable

Reached from `review` when the branch under review is not in the local clone (no network,
an external or CI-only branch). Five moves that get a real review out of what is local,
and the bundle to ask for.

If the branch under review is not in the local clone (no network, external
or CI-only branch), do **not** guess at its contents. Work what is available:

1. Review the baseline branch and the surrounding artifacts that *are* local.
2. Build the review checklist from the PR's own claims: every claimed change
   becomes a must-have item ("the diff must contain X").
3. Verify each claim against the baseline: read the baseline code the claim
   says is changing. If the baseline still does the old thing, that is your
   first concrete finding — and it tells you exactly which file the diff must
   touch, so the full review can start there.
4. Check cross-artifact consistency: workflows and compose files assume
   external state (IAM permissions, SSM/role documents, secrets, DNS) that the
   PR description will not restate. Check that external artifact's *current*
   state (infra repo, role policy) against what the workflow assumes. A
   permission the workflow still uses that the infra no longer grants is a
   hard blocker no amount of PR text will mention.
5. Ask the user for a bundle to finish the review:
   `git bundle create tmp/pr<N>.bundle <base> <head>` (or a diff file). Then
   run the standard two-axis process on it.
