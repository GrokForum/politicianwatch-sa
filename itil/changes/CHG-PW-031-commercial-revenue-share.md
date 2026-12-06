# CHG-PW-031 — Closed-use licence: revenue share or fixed fee

**Status:** DRAFT. Pull request open for review. Not merged. Merge needs two plain PASS verdicts on the same head and the owner's GO.
**Environment:** DEV. Documentation only. Companion record: politicianwatch-site CHG-PW-031-site. Does not point at a production host, database, mailbox or DNS.
**Pre-change SHA (rollback base):** `edecbdd0a5f2a26afbb01bd82d17d3c9ff8c8e2d` (`origin/main` when this change started, 6 Dec 2026, Africa/Johannesburg).
**Date:** 6 Dec 2026 (Africa/Johannesburg)
**Repo:** https://github.com/GrokForum/politicianwatch-sa
**Owner decision:** 6 Dec 2026. Resolve the revenue-share wording in `COMMERCIAL.md`.

## Goal

State, in plain language, how a separate closed-use licence works, without limiting the AGPL-3.0 or CC BY-SA 4.0 rights that already allow commercial use on their own terms.

## Change

Files changed:

- `COMMERCIAL.md`
- `itil/changes/CHG-PW-031-commercial-revenue-share.md`
- `STATUS.md`

`COMMERCIAL.md` now says:

- the open licences already allow commercial use on their terms, with credit to grokforum.site, and this file does not limit those rights
- a closed or proprietary licence, outside those terms, is available only by written agreement
- any such agreement includes a share of revenue with the project, or a fixed fee where revenue cannot be measured
- the rate is set in that written agreement, not in this file
- credit to grokforum.site is required
- requests go to privacy@grokforum.site

No percentage is stated. This is an offer of a separate licence, not a restriction on the open licences.

## What stays

`LICENSE`, `LICENSE-DATA`, `README.md`, code, data, tests, workflows, indexing and `robots.txt` are untouched. Existing change records stay as history. Indexing stays off. `changes/` is kept.

## How success is proven

1. `COMMERCIAL.md` carries the clause above and does not set a rate.
2. The review kit runs clean on the diff (output in the pull request).

## Rollback

Git is the rollback. Leave the branch unmerged, or revert, or check out `edecbdd0a5f2a26afbb01bd82d17d3c9ff8c8e2d`. No data, host or setting is changed.

## Seen, not touched

The README licence section already points to `COMMERCIAL.md` for closed or proprietary use and is left as it is.

