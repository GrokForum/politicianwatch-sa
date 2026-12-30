# CHG-PW-055 — Build and test pull requests from a fresh checkout

| Field | Value |
|---|---|
| Date (SAST) | 30 December 2026 |
| Type | Normal-medium |
| Environment | DEV |
| CIs affected | Pull-request workflow, repository ownership file, site publication exclusions |
| Branch | dev/chg-pw-055-pull-request-check |
| Pre-change commit (rollback SHA) | e06a0a3708d036eec66dc563e182a910a8ae323f |

## Request

Add a read-only build and test check for pull requests to main, and prepare repository protection.

## What changes

- .github/workflows/pr-check.yml: new check on pull requests to main and on manual dispatch. It checks out the repository without persisted credentials, fails on local-only files, and runs the same pinned install, tests, data-quality, render, build and site checks as the scheduled publishing workflow.
- .github/CODEOWNERS: GrokForum owns /.github/.
- .github/workflows/nightly.yml: the publishing copy excludes .github/, so that it preserves the site repository's workflow and ownership files. Publish conditions and destination are unchanged.
- pwatch/site.py: generated _config.yml also excludes .github/ from the served site.
- tests/test_pr_check.py and tests/test_nightly_workflow.py: tests for the new check and for preservation during publishing.
- itil/changes/CHG-PW-055.md and itil/registers/change-log.md: this record and its change-log entry.

## What stays

Profile data, page content and existing change records stay unchanged. Change records remain in the repository and are not published on the site. Indexing stays off: robots.txt disallows all paths, and every page carries noindex, nofollow and the DRAFT banner. The new workflow reads contents only, never deploys and uploads no artifacts.

## Repository settings

At the time of this change, main has no classic branch protection and no rulesets. Fork pull-request workflow approval is first_time_contributors. The default workflow token has read permission and cannot approve pull requests.

After this change reaches main and the check has run, the following repository settings are to be applied:

- An active branch ruleset named main-protection for the default branch: required status check pr-check / build-and-test from GitHub Actions (integration 15368), with no requirement that the branch be up to date; block force pushes and block deletion.
- Bypass for the repository administrator role, so that the existing administrative account can recover from a failed check. No pull-request approval requirement, because there is a single repository account.
- Fork pull-request workflow approval: all_external_contributors.
- Default workflow permissions remain read-only.

Read the settings back through the repository API to verify them.

## Risks

The guard is case-insensitive and fails if the checkout cannot be read. Existing private/ and drafts/ files that the repository already tracks are not classed as local-only; the generated site must still contain neither.

## Testing

Run the test suite, including tests that execute the local-only file check against clean and prohibited files, lint the workflow, and verify indexing settings. Results are recorded in the pull request.

## Implementation plan

Merge only after the required approval of the exact head. This change should reach main before CHG-PW-056-site in politicianwatch-site, so that publishing preserves that repository's .github/ files.

## How to revert

Leave the pull request unmerged, or revert its commits with a new forward commit. If the check has become required, remove or disable the main-protection ruleset first, then restore the previous fork approval policy first_time_contributors.

## Approval

Merging requires two independent passing reviews of the exact head commit.

## Seen, not touched

Required status checks apply to direct updates of main. The weekly refresh also updates main directly; it will need to go through a pull request or an administrator bypass.
