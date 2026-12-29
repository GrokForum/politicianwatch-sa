# CHG-PW-052 — Weekly updates window on the draft site

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner request of 28 December 2026: the weekly coalition briefs are interesting news and should be visible on the site, not kept only as research drafts; the watch sites should open a window and build the view. Draft pull request requested for review. |
| Type | Normal-medium (new data format, fail-closed validation, new draft pages, tests, docs) |
| Environment | DEV. Draft pull request only. No merge, publish, or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-052-weekly-updates` from `origin/main` `4014fcfe56b6f5ec673c7387fcf71ffa50762f1e` |
| Pre-change commit (rollback SHA) | `4014fcfe56b6f5ec673c7387fcf71ffa50762f1e` |
| Numbering | `CHG-PW-052`: next free number. 050 is the City of Ekurhuleni roster (merged) and 051 is the eThekwini roster (draft pull request #44). |

## Goal

Add a public "Weekly updates" window to the draft site: an index at `/updates/` (newest first) and one page per weekly coalition check, seeded with the weekly checks of 14, 21 and 28 December 2026. Every item shows its evidence label, date, area and dated source links. The data format, validation and rendering are documented so other watch sites can adopt the same pattern.

## Scope (files changed)

- `data/updates/2026-12-14-coalitions.json`, `data/updates/2026-12-21-coalitions.json`, `data/updates/2026-12-28-coalitions.json`: the three weekly coalition checks, 18 items in total, with every label and every source link carried over.
- `schemas/weekly-updates.schema.json`: the data format.
- `pwatch/updates.py`: loading and fail-closed validation.
- `pwatch/site_updates.py`: rendering of the index and week pages, and page checks.
- `pwatch/site.py`: builds the updates pages; footer link on every page; `/updates/` in `llms.txt` and required in `sitemap.xml`; `updates` summary in `manifest.json`; site check validates the updates data, claims and coverage; the build stops on invalid updates data.
- `pwatch/site_profiles.py`: home page link to `/updates/`.
- `pwatch/cli.py`: `pwatch dq` validates the weekly updates and reports `updates_weeks` and `updates_items`; `pwatch site build` exits 2 with the failures when the updates data is invalid.
- `tests/test_updates.py`, `tests/test_updates_gates.py`: tests for the format, validation (good and bad cases), rendering and site checks.
- `tests/test_live_check.py`, `tests/test_site_coalitions.py`: expected live page count and footer navigation order updated for the new pages and footer link.
- `docs/weekly-updates-pattern.md`: reusable-pattern note.
- `itil/changes/CHG-PW-052.md` and `itil/registers/change-log.md`: this record and register row.

## Content carried over

- 14 December 2026 (covers 7 to 14 December): 8 items. 21 December 2026 (14 to 21 December): 5 items. 28 December 2026 (21 to 28 December): 5 items.
- Every source URL in the three briefs is in the data and on the pages (14, 11 and 5 distinct URLs).
- Mixed labels are kept with `also_labelled`: for example the Buffalo City bypassing claim (Alleged), the Rustenburg vote figures (Alleged), the Ulundi expected successor (Alleged) and successor date (Unknown), the Emfuleni tabling dispute (Disputed), and the Mandeni procedural claims (Alleged) and outcome (Unknown).
- News24 items read only by headline or summary keep that limit in the label note and source note.
- "Checked, nothing new found" and gaps / open questions are carried over as lists.
- Internal-only notes are left out: status banners, method lines about fetches, and references to working files.
- The 28 December Ulundi follow-up had no source of its own (it referred to the 21 December check). It links the two IOL reports of the resignation from that check, with a note that no newer report of a successor election was found.

## Review round 1 fixes

- Removed BloemNews Express from the 14 December Mangaung item: the source registry allows `novanews.co.za` only under `/peexpress/`. OFM supports the item; its label note is now "tier 2".
- `pwatch/updates.py` now checks every source URL, including sources on open questions and "checked, nothing new" entries, against `data/sources.json`. Disallowed, out-of-scope and unregistered sources fail, as does an unreadable registry. No outlet was added to the registry.
- Removed both Beloud summary links (14 and 21 December checks) because they return HTTP 404. The paired News24 links remain, and the 21 December Gauteng accord item now states only what the News24 page itself shows.
- Unregistered outlets: Afropages (14 December) and News24 on Pulse (28 December) were dropped; News24 supports the remaining Buffalo City wording, and a Sunday Times report of 20 November 2026 now supports the Mbalula demand in the 28 December Gauteng item. Grocott's Mail, Inside Politics and Journal News had no registered replacement for their items, so three items were removed: Sarah Baartman District (14 December), the Inside Politics analysis (28 December) and Fezile Dabi District (28 December). The Fezile Dabi open question and the mention in the 28 December summary were removed with it.
- Remaining content: 3 weeks, 15 items (7, 5 and 3). 23 distinct source URLs were checked on 29 December 2026: 19 returned HTTP 200 and 4 IOL links returned HTTP 403. News24 returned HTTP 200 but shows a paywall after the headline and summary; those items remain marked accordingly.
- Emfuleni wording now states that the agenda item proposed vehicles for the mayor, the deputy mayor and the Speaker.
- The Daily Maverick Mistra article is now dated 18 December 2026: its publication timestamp, 2026-12-17T22:09:48Z, is 18 December 00:09 SAST. The article page and URL show 17 December. This matches the SAST convention already used for the M&G article of 11 December.
- Added `tests/test_updates_gates.py`: registry checks and tests that fail if the data-quality hook, item-body escaping, or either site-check hook is removed.
- Also made validation reject malformed URLs, duplicate JSON keys, unexpected directory entries and non-text secondary-label notes, and made the site check return normal failures for malformed weekly data.

## What stays untouched

- Profile data, CoalitionWatch data (`data/coalitions/`), the council scorecard, rosters.
- The privacy notice and the ten watch-site privacy rules; the method page.
- Site indexing controls (`robots.txt` `Disallow: /`, `noindex, nofollow`, DRAFT banner, CSP).
- Workflows, `itil/changes/` history and existing change records.

## Privacy and POPIA check

- The ten shared watch-site privacy rules were applied. People named are public office holders or public figures in their public role: mayors, deputy mayors, speakers, chief whips, MMCs, councillors, party leaders and spokespeople, a provincial legislature member, a municipal manager in his role, a Constitutional Court justice, researchers and journalists named as authors.
- One place was reduced to town level: the Fezile Dabi District meeting place is given as Sasolburg only (the brief also named the township).
- No home addresses, ID numbers, personal phone numbers or emails, private family members, or health information.
- Source link text is always "<outlet>, <date>"; every source URL is kept exactly.
- Allegations stay labelled Alleged.

## Verification

- `uv run pytest -q`: 426 passed, 7 skipped (after review round 1; 399 passed before it).
- `uv run pwatch dq`: pass, 0 failures, 3 updates weeks, 15 updates items, 2 known scorecard warnings.
- `uv run pwatch render --check`: exit 0.
- `uv run pwatch site build` and `uv run pwatch site check`: pass, 951 HTML pages, including `/updates/` and the three week pages.
- review kit clean (exit 0).

## Rollback

Leave the draft pull request unmerged, or revert the merge commit to pre-change SHA `4014fcfe56b6f5ec673c7387fcf71ffa50762f1e`. Git is the rollback.
