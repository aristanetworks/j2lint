# Merge queue

Merge the workflow changes into `devel` before enabling the queue. Required
checks must run on `merge_group` events, which validate GitHub's temporary
combination of the target branch and queued changes.

In the ruleset targeting `devel`, configure:

- Require merge queue, with **Squash** as its merge method.
- Keep the existing required checks and one approving review.
- Disable **Require branches to be up to date before merging**; the queue
  validates against the latest target branch instead.
- Keep dismissal of stale approvals and approval of the most recent push
  disabled, as they are currently configured.
- Start with one PR per merge group to make failures straightforward to diagnose.

After approval and successful PR checks, select **Merge when ready** to enqueue
the PR. GitHub runs CI on the merge group and squash merges passing changes.
An initial review remains required; the queue does not approve PRs.

The required lint job checks the temporary queue commit but never attempts to
push fixes to it. If linting fails or produces fixes, the hook step fails immediately. Fix the
PR branch and enqueue it again; test and hook output is available in the CI logs.

After enabling the rule, enqueue a small approved PR and confirm that both
required checks run on `merge_group` and that GitHub squash merges it. Live queue
behavior cannot be verified before these workflows are on `devel` and the rule
is enabled.
