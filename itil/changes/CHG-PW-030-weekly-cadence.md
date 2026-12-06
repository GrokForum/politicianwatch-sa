# CHG-PW-030 — Weekly health-line cadence (Monday, 8-day amber)

**Status:** DRAFT (branch `rfc/CHG-PW-030-weekly-cadence`; merge and deploy gated)
**Environment:** DEV. Merge and deploy stay gated.
**Pre-change SHA:** `97f576150c4844f19693fbf41e9e9a33c0aad1a9`.
**Date:** 6 Dec 2026 (Africa/Johannesburg)
**Owner decision:** PoliticianWatch gets a weekly update, Monday ~11:00 SAST (09:00 UTC), after Ronald's Monday ~10:00 run. The health line stays green unless a weekly update is missed, with one day of grace, so it goes amber after 8 days.

Rollback is git: leave this branch unmerged, or revert, or check out `97f576150c4844f19693fbf41e9e9a33c0aad1a9`.

## Goal

Set the health-line cadence to weekly with a 24-hour grace (amber after 8 days). Schedule the existing GitHub Actions workflow for Monday 09:00 UTC. Use the owner-GO'd noreply identity on publish and nightly-log commits.

## What changes

- `pwatch/health_line.py` and `data/refresh.json`: cadence `weekly`, grace 24 hours, visitor text "Expected every Monday."
- `pwatch/site_assets/health-line.js`: weekly deadline is the stamp plus 7 days plus grace.
- `.github/workflows/nightly.yml`: cron `0 9 * * 1`; publisher email `319833888+GrokForum@users.noreply.github.com`.
- `scripts/record-nightly.sh`: the same email.
- Method-page wording, tests, this RFC, `STATUS.md`.

The workflow filename stays `nightly.yml`. The recorded stamp in `data/refresh.json` is not moved; a scheduled site build still must not set `PW_DATA_REFRESHED` to the build clock.

## What stays

Indexing off. No deploy in this PR. Data in the profiles and coalitions files is unchanged.

## Success

- Built pages carry `data-cadence="weekly"` and `data-grace-hours="24"`.
- Tests show the line is still green 8 days after the stamp minus one second, and amber at 8 days.
- `pytest -q` passes.

## Sign-off

Merge and deploy each need a named owner GO on a reviewed head.
