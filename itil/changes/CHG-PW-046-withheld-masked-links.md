# CHG-PW-046 — Withheld (POPIA) items keep their source link, with masked outlet-and-date link text (Option A)

| Field | Value |
|---|---|
| Change ID | CHG-PW-046 |
| Date | 2026-12-19 (SAST) |
| Type | Normal-medium (renderer, gates, schema, profile data, docs, tests) |
| Environment | DEV (`dev/chg-pw-046-withheld-masked-links`); TEST and PROD only on the owner's named GO |
| Pre-change commit | `3cff5b0019fd78f45e3eb29cae3b6432aaeb9966` (`origin/main`) |
| Approval | Owner GO (t1357u, 19 December 2026): "GO on CHG-PW-046. We have to be reasonable here; public data is public data. Viewers must be able to read source articles, while we take care not to show private details." Option A selected. |
| Follows | CHG-PW-044 (PR #38): the ten watch-site privacy rules in the privacy notice, where rule 8 supersedes the 19 November 2026 no-link rule for Withheld (POPIA) items. |

## Summary

Implements watch-site privacy rule 8 for `Withheld (POPIA)` facts using **Option A**:

1. **Public profile schema and data (Option A).** Adds a validated `outlet` field (non-empty, max 60 chars, no URL/domain, no e-mail, no phone/ID) to `schemas/profile.schema.json` (on facts and `also_sourced` items). Populates `source_url`, `source_date`, `retrieved_at`, `outlet`, and `also_sourced` on the two existing Withheld facts (`career` and `education` on `lubabalo-cecil-magwentshu`) while keeping `value: null` and non-adverse. Adds `outlet` to the matching entries in `private/withheld-sources.json`.
2. **Renderer (`pwatch/site_profiles.py`, `pwatch/profiles.py`).** `_source_html` renders Withheld facts as `Source: <a class="src-link" href="..." rel="noopener noreferrer">outlet</a>, <time datetime="date">date</time>` (and the same masked treatment for `also_sourced` entries). Visible link text is outlet and date only; headlines/titles and `retrieved_at` are never shown. `Unknown` facts stay without a link. Markdown rendering (`pwatch render`) emits matching masked `[outlet](url), date` links.
3. **Gates (`pwatch/settings.py`, `pwatch/schema.py`, `pwatch/withheld.py`, `pwatch/site_profiles.py`, `pwatch/site.py`, `pwatch/cli.py`).**
   - `SOURCELESS_LABELS` now contains `("Unknown",)` only.
   - `check_claims` requires every Withheld claim to have valid http(s) link(s), matching `YYYY-MM-DD` `<time>` date(s), validated masked outlet link text, and `<span class="src">` visible text strictly equal to `Source: outlet, date` (plus `; also outlet, date` when `also_sourced` is present).
   - `check_withheld_facts` (`pwatch dq`) allows `source_url` on Withheld facts, requires `value: null`, non-adverse, valid `source_url`, `source_date`, `retrieved_at`, and validated `outlet` (including on `also_sourced`). Builds and checks succeed without `private/withheld-sources.json` per Option A; when the private register is present, entries are checked for consistency and no outlet may repeat a private register title.
   - `check_tree_for_withheld_urls` allows a withheld-source URL only as the `href` of `<a class="src-link">` inside its own `Withheld (POPIA)` claim on its own profile page. It still fails if the URL appears in visible text, in an HTML comment, on any other page or claim, or if a register title appears anywhere. `private/` remains excluded from site output.
4. **Wording and docs.** Replaces the interim "no link today" text and "except an Unknown or Withheld (POPIA) one" wording on the privacy page (section 2), method page (section 3), DRAFT banner, profile and index notes, `WITHHELD_PUBLIC_TEXT`, `docs/allowed-sources.md`, `docs/profiles-joburg-2026-batch-2.md`, and `docs/FRESH-REPO-PLAN.md`. Indexing remains off (`noindex, nofollow`, `robots.txt` `Disallow: /`).

## Privacy review (rule 10)

Checked all 4 entries in `private/withheld-sources.json` (2 unique URLs, each supporting `career` and `education` on `lubabalo-cecil-magwentshu`):

- **URL 1 (news interview, dated 2023-06-17, outlet "The Citizen"):** URL slug contains only the public office-bearer's name and public role (permitted under rule 1). No private person's name, child, school, sub-town place, or contact/ID detail appears in the URL, register title, or outlet. Result: **PASS**.
- **URL 2 (municipal executive page, dated 2026-11-19, outlet "City of Johannesburg"):** URL path contains only official municipal portfolio hierarchy. No private person's name, child, school, sub-town place, or contact/ID detail appears in the URL, register title, or outlet. Result: **PASS**.
- Fact values remain `null` and hidden; no personal details from either source are reproduced anywhere in the repository or built site.

## Files

- `pwatch/settings.py`: remove `WITHHELD_LABEL` from `SOURCELESS_LABELS`; update `WITHHELD_PUBLIC_TEXT`.
- `pwatch/schema.py`: require source fields on Withheld facts while keeping `value: null`.
- `pwatch/withheld.py`: add `validate_outlet`; update `check_withheld_facts` for Option A (sidecar-free builds + consistency check when register is present); scope `check_tree_for_withheld_urls` to allow withheld URLs only in the `href` of their own masked Withheld claim.
- `pwatch/site_profiles.py`: masked `outlet, date` rendering in `_source_html`; strict masked-link checks in `check_claims`; update profile/index wording.
- `pwatch/profiles.py`: masked `[outlet](url), date` Markdown rendering for Withheld facts.
- `pwatch/site.py`, `pwatch/cli.py`, `pwatch/dq.py`: update DRAFT banner, privacy page, method page, and pass profiles to `check_tree_for_withheld_urls`.
- `schemas/profile.schema.json`: add `outlet` property on facts and `also_sourced` items.
- `data/profiles/joburg-2026/lubabalo-cecil-magwentshu.json` and `.md`: populate Option A Withheld fields and re-render Markdown.
- `private/withheld-sources.json`: add `outlet` to existing entries.
- `docs/allowed-sources.md`, `docs/profiles-joburg-2026-batch-2.md`, `docs/FRESH-REPO-PLAN.md`: update documentation for CHG-PW-046 Option A.
- `tests/test_site.py`, `tests/test_site_profiles.py`, `tests/test_dq.py`, `tests/test_withheld.py`: update pinned wording tests and add Option A, masked-link, gate, and URL-scoping unit tests.
- `itil/changes/CHG-PW-046-withheld-masked-links.md` and `itil/registers/change-log.md`: this change record and log row.

## Risk

Medium. Changes the profile renderer, claim/DQ/leak gates, and one profile's Withheld fields. Mitigated by strict masked-link validation in `check_claims`, claim-scoped URL checks in `check_tree_for_withheld_urls`, privacy review of every Withheld URL/title/outlet before rendering, and keeping `noindex` and `private/` exclusion intact.

## Rollback

Leave the pull request unmerged, or `git revert` the merge commit back to `3cff5b0019fd78f45e3eb29cae3b6432aaeb9966`. All code, gate, data, and doc changes revert atomically in git.

## Review fix (19 December 2026)

Review of head `30c7c9d0f41c4bfb902c63bcac4b19ea2214357a` found that the City of Johannesburg `also_sourced` link on the Withheld `career` and `education` facts (`https://joburg.org.za/about_/government/Pages/Executive/MMCs/MMC-Community-Development.aspx`) redirects (HTTP 308) to `www.joburg.org.za` and returns HTTP 404 (re-checked 19 December 2026). Its date `2026-11-19` was the date the page was checked under CHG-PW-011, not a publication date.

- The Wayback Machine availability index lists a capture dated 2026-07-15, but the capture itself could not be opened from the build environment (HTTP 429, or the connection failed), so it could not be confirmed as live or confirmed to contain the MMC profile page. No archived capture was therefore used.
- The dead `also_sourced` City link is removed from `career` and `education` in `data/profiles/joburg-2026/lubabalo-cecil-magwentshu.json`, and the Markdown profile is re-rendered. Both facts keep the working primary Withheld source link, The Citizen, 2023-06-17 (HTTP 200 on 19 December 2026), with the masked `outlet, date` link text. `value` stays `null`.
- `private/withheld-sources.json` is unchanged: it keeps the City page entries as private references, so the leak check still bans that page's URL and title from site output.
- `tests/test_dq.py`: the Magwentshu test now asserts that the Withheld facts carry no `also_sourced` and that the City page URL is absent from the public profile.
- Open follow-up: if a working archived capture of the City page is later verified (HTTP 200 and the MMC profile page present), it can be added back as a masked `also_sourced` link with its capture date, in a separate reviewed change.
