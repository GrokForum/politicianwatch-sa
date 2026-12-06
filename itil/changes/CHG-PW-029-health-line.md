# CHG-PW-029 — Site-wide data-refresh health line

**Status:** DRAFT (branch `rfc/CHG-PW-029-health-line`; merge and deploy gated)
**Environment:** DEV — public repository, branch `rfc/CHG-PW-029-health-line`, cut from `origin/main` at `3e25a0c5cd3e568810f0beba527091e2df276317`. Does not point at a production host, database, mailbox or DNS. Merging to `main` and any later publish stay gated until a named owner GO on a reviewed head.
**Pre-change SHA:** `3e25a0c5cd3e568810f0beba527091e2df276317` (`origin/main` when this RFC started).
**Date:** 5 Dec 2026 (Africa/Johannesburg)
**Owner ask:** a visible "last updated" health line so readers can see when the site's data last refreshed, and so stale data is obvious when the expected cadence is missed. The time must come from the build or the data, not the deploy clock, in SAST. Indexing stays off. No new trackers.
**Related:** Companion change in the published site repository, recorded in that repository's `changes/` folder.

Rollback is git: leave this branch unmerged, or revert the merge, or check out `3e25a0c5cd3e568810f0beba527091e2df276317`. The live site is unchanged until a named deploy GO.

## Goal

Add one site-wide health line, on every generated HTML page, that shows the real data-refresh time and turns amber when that time is past the expected nightly cadence. A later publish must leave the site repository's `changes/` folder in place.

## Cadence checked

The documented nightly run starts at 01:30 UTC (03:30 SAST). The health line uses the recorded data-refresh time in `data/refresh.json` (the last data publish's `generated_at_sast`, `2026-12-05T11:19:42+02:00`), not `datetime.now()` of a chrome rebuild and not the site-repository commit time. A nightly site build must not set `PW_DATA_REFRESHED` to the build clock; the stamp stays in `data/refresh.json` until a data refresh actually succeeds. `PW_DATA_REFRESHED` remains available for that case only. The line is stale 24 hours plus six hours' grace after the stamp (30 hours).

## Exact files

- `data/refresh.json` — recorded refresh time, cadence `nightly`, grace 6 hours. Update when data is refreshed, not when chrome is rebuilt.
- `pwatch/health_line.py` — load the stamp (env override or the file), format SAST, emit markup. Fail closed on a missing or unusable record.
- `pwatch/site.py` — health line under the DRAFT banner; `script-src 'self'`; copy `/assets/health-line.js`; record `data_refreshed_sast` in the manifest; site check requires the line and allows only that script; Jekyll `_config.yml` excludes `changes/`; `.js` is an allowed site file type; privacy page describes the script.
- `pwatch/site_assets/health-line.js` and `pwatch/site_assets/site.css`.
- `.github/workflows/nightly.yml` — do not set `PW_DATA_REFRESHED` to the build clock (the health line reads `data/refresh.json`); rsync `--exclude changes/` in addition to the existing licence, `CNAME`, `README.md` and `.git` excludes; do not add `--delete-excluded`.
- Tests, this RFC, `STATUS.md`, `itil/registers/change-log.md`.

## What stays

- No merge, no deploy, no Pages, no change to CNAME or robots. Indexing stays off (`noindex`, `Disallow: /`). `PW_PUBLISH_ENABLED` is unchanged.
- No new tracker. GoatCounter remains the existing home-page pixel and badge only.
- Profile and coalition content is unchanged.

## Deploy and `changes/`

The nightly publish uses `rsync -a --delete`. It must exclude `changes/` so RFC files already on `politicianwatch-site` are not deleted. `--delete-excluded` must stay absent. The generated `_config.yml` excludes `changes/` so those files are not served as pages.

## Success

- Every built HTML page shows "Data last refreshed" with the recorded SAST time from `data/refresh.json`, which stays put when the site is rebuilt with a different `now` or on a chrome-only nightly.
- The default test build's `generated_at_sast` and `data_refreshed_sast` differ.
- `pytest -q` passes in a clean environment, including the live rsync test that `changes/` survives `--delete`.
- Indexing remains off.

## Rollback

Git. Leave the branch unmerged, or revert the merge, or check out `3e25a0c5cd3e568810f0beba527091e2df276317`. No live bytes change until a later, named deploy GO.

## Seen, not touched

- STATUS still describes CHG-PW-028 as PENDING REVIEW after it merged; left as found.
- Publish remains gated on `PW_PUBLISH_ENABLED` and the site-publish environment.

## Sign-off

Merge to `main`, and any later publish, each require a named owner GO on a reviewed head. This RFC does not itself grant either.

## Follow-up (6 Dec 2026)

Owner ruling: leave the health-line script for now if use stays limited. Visitor-facing wording is: one self-hosted script that only shows how fresh the page is; it makes no network calls and sets no cookies or storage; the date shows without it. Tests fail if a second JS file is added (except CrimeWatch's existing map and daily-sweep scripts), if the script makes network calls or sets cookies or storage, or if the stamped date is not visible as plain text with JS off. A later RFC will describe a server-side heartbeat that can retire the script.


## Follow-up (6 Dec 2026, wording typo)

The privacy sentence had a double period after "without it". It now uses a single period. Tests fail if the typo returns.

## Follow-up (6 Dec 2026, script pin)

Tests now pin the sha256 of `health-line.js` (`13b0de885e0c6d225c07789da19987e960b9334fb62203344ffebf167d85c7e4`) so any change to the script fails the tests.
