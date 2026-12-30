# CHG-PW-059 — Publish and refresh through pull requests

| Field | Value |
|---|---|
| Date (SAST) | 30 December 2026 |
| Type | Normal-medium |
| Environment | DEV |
| CIs affected | Publishing workflow, weekly data refresh path, pull-request check guard |
| Branch | dev/chg-pw-059-site-publisher-path |
| Pre-change commit (rollback SHA) | 997c4902c8ea08816d8f767caa567194354a6e97 (main after #49) |

## Request

Allow GrokForum/politicianwatch-site to make its pull-request check a required status check on main without blocking publishing, and allow GrokForum/politicianwatch-sa to do the same without blocking the weekly data refresh.

## Options considered

- (a) Pull requests. The publishing commit is pushed to a publishing branch, a pull request to main is opened, the required check runs on that commit, and main is updated only to that checked commit. Chosen.
- (b) A ruleset bypass limited to the publishing deploy key. Rejected: a deploy-key bypass applies to every deploy key on the repository, cannot be limited to pull requests, and would let publishing reach main without the check.

## What changes

- .github/workflows/nightly.yml: the publish job no longer pushes main directly. It checks out this repository's scripts without credentials, refuses any built path named .github in any letter case, and runs scripts/publish-site.sh. The job may read check runs (actions: read) and still has no write permission in this repository. Its timeout is 30 minutes so it can wait for the site check.
- scripts/publish-site.sh: pushes the publishing commit to publish/<run id>-<attempt> in the site repository with the existing deploy key; waits until the site repository's pull-request check has completed with success for exactly that commit from a push run; waits until an open pull request from that branch to main has exactly that commit as its head; checks that the site's main has not moved and that .github/ is unchanged; then merges the pull request by fast-forwarding main to exactly that checked commit. Never forced. The push uses the deploy key, so the GitHub Pages build starts; a merge made with a workflow token would not start it.
- scripts/refresh-pr.sh: lands a weekly data refresh through a pull request. It pushes the refresh branch, opens a pull request to main, waits until the pull-request check has succeeded on exactly the branch head, and squash-merges with --match-head-commit. It never pushes main and never uses a bypass.
- .github/workflows/pr-check.yml: the local-only file guard also rejects ENV.production, .envrc and .envrc.* files.
- tests/test_publish_site.py, tests/test_refresh_pr.py, tests/test_nightly_workflow.py, tests/test_pr_check.py: tests for the new paths and guards.
- itil/changes/CHG-PW-059.md and itil/registers/change-log.md: this record and its change-log entry.

The matching site change, CHG-PW-059-site, runs the site check on pushes to publish/* and opens the pull request from each publishing branch.

## What stays

Publish conditions (main only, PW_PUBLISH_ENABLED exactly 'true', the site-publish environment and the deploy key) stay unchanged. The deploy key stays the only credential used to write to the site repository; no new secret, key or token is added. Preserved site files (CNAME, README, licence files, changes/, tests/, .github/) stay preserved. Profile data and page content are unchanged. Indexing stays off.

## Fail-closed behaviour

A failed, cancelled, skipped, missing or timed-out check, a missing pull request, a moved main, a changed .github/, an unexpected remote, or missing run identifiers stops publishing before the site's main is updated. The refresh script likewise stops before merging when the check has not succeeded or the pull request head changed.

## Temporary exception to the repository CI rule

One temporary exception to item 2 of the repository CI rule (the pull-request check is a required status check on main) covers GrokForum/politicianwatch-sa and GrokForum/politicianwatch-site together: the required check is not yet set on either repository, because direct pushes from the publisher and from the weekly data refresh would be blocked. The exception ends when this change lands.

## Settings to apply after review and approval

No repository settings are changed by this pull request. After this change and CHG-PW-059-site are on main, and after one publishing run has gone through a pull request:

- GrokForum/politicianwatch-site, Actions settings: allow GitHub Actions to create pull requests (can_approve_pull_request_reviews: true), so the publishing-branch workflow can open pull requests. Default workflow permissions stay read.
- Both repositories: an active branch ruleset main-protection on the default branch with required status check pr-check / build-and-test from GitHub Actions (integration 15368), strict policy off, block force pushes, block deletion. No bypass actor for the publisher or any deploy key.
- Fork pull-request workflow approval: all_external_contributors.

Read the settings back through the repository API.

## Merge order

1. #49 and site #6 are already on main.
2. CHG-PW-059-site in the site repository, so publishing branches are checked and pull requests are opened.
3. This change.
4. The settings above.

If this change reached main before CHG-PW-059-site, publishing would wait for a check that never runs and stop without updating the site.

## How to revert

Leave the pull request unmerged, or revert its merge with a forward commit. If the required check is set at that time, remove it before reverting, because the earlier publisher pushes main directly.

## Seen, not touched

- The rsync exclude keeps files already in the site repository's .github/ that are no longer wanted there. Publishing through pull requests does not remove them either; removing such a file needs its own change.
- Publishing branches in the site repository are kept; they are not deleted.
