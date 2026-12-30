# CHG-PW-057 — Neutral wording on public pages

| Field | Value |
|---|---|
| Date (SAST) | 30 December 2026 |
| Type | Normal-medium |
| Environment | DEV |
| CIs affected | Profile, coalition and weekly-update data; site pages; generated site configuration |
| Branch | dev/chg-pw-057-neutral-public-wording |
| Pre-change commit (rollback SHA) | e06a0a3708d036eec66dc563e182a910a8ae323f |

## Request

Use neutral wording in public text.

## What changes

- Profile data and rendered profile documents, including the default wording for new profiles: the contact-channel placeholder now says "not yet checked against the City's published councillor directory". The same placeholder is updated in one held profile, which remains unpublished.
- Individual profile notes, coalition notes and weekly updates: editorial notes are replaced with neutral wording or removed.
- pwatch/site.py: the privacy page removes an editorial marker after the statement of lawful basis, and the method page describes updates in plain language.
- pwatch/site.py: the comment in the generated _config.yml is neutral. All exclusions remain unchanged.
- tests/test_site.py: the privacy-page test checks that the statement of lawful basis remains and that the editorial marker is absent.
- itil/registers/change-log.md: an entry for this change.

A separate change in politicianwatch-site, CHG-PW-058-site, updates the files that are stored only in that repository.

## What stays

Facts, evidence labels, dates, quotations and source links stay unchanged. The ten privacy rules are unchanged. The placeholder "not yet found in an allowed source" is unchanged. Indexing stays off: robots.txt disallows all paths, and every page carries noindex, nofollow and the DRAFT banner. No workflow, publication setting or gate changes. Git history is unchanged.

## Testing

Run uv sync --frozen, uv run pytest -q, uv run pwatch dq, uv run pwatch render --check, uv run pwatch site build and uv run pwatch site check. Compare the rebuilt site with the previous build.

## How to revert

Leave the pull request unmerged, or revert its commit with a new forward commit.
