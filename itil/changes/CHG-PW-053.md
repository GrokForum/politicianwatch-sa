# CHG-PW-053 — Self-listed social profile enrichment (RFC and Cape Town pilot)

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner request of 29 December 2026: "We can surely use LinkedIn and other social media where they list themselves, to populate this data. Only for verifiable 1:1 person:account data; can be no fake accounts or such". |
| Type | Normal-medium (new source type, schema fields, fail-closed gate, rendering, pilot data, tests, docs) |
| Environment | DEV. Draft pull request only. No merge, publish or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-053-social-profiles` from `origin/main` `a3671016abb6fc5ba81850a3abc92cfefffd33b3` |
| Pre-change commit (rollback SHA) | `a3671016abb6fc5ba81850a3abc92cfefffd33b3` |
| Numbering | `CHG-PW-053`: next free number after CHG-PW-052 (weekly updates window, merged). |

## Goal

Fill profile gaps (Positions, Career, Education, CV) from accounts the person lists themselves, only where the account is verifiably the same person, and record how each account was verified.

## Verification rule (as implemented)

An account is accepted only if the account name matches the person and at least one test holds:

- **(a) Linked from an official source.** A municipality or council page, party page, Parliament or legislature page, or the IEC links to the account. The official page is recorded as `evidence_url`.
- **(b) Identity- or affiliation-verified and matching.** The platform shows an identity- or affiliation-verified mark (`platform_verified: true` and `verification_badge`), and the matched details include the name, the role, and the municipality, ward or party. Only an X grey (government) badge, an X gold (organisation-affiliated) badge, or LinkedIn's verified identity badge when publicly visible counts. A paid X blue badge does not count.
- **(c) Links back to an official page.** The account links to an official party, council or legislature profile or people page (`evidence_page_type`) that names the person in their role. A homepage that merely features the person does not count. The official page is recorded as `evidence_url`.

Each accepted account records the platform, account URL, display name, test passed, matched details, evidence URL and note, and retrieved date. When in doubt, the account is skipped.

## Label choice

Claims are labelled **Reported** and marked `self_reported: true`. The page shows "Self-reported by the person on their own account" with the verification test. A new "Self-reported" label was not added: the label set is a closed list shared by the schema, the site claim check, the method page and the updates format, and a self-reported claim is a report (by the person) rather than an official record, which is what Reported already means. The marker keeps the distinction visible without changing the shared label set.

## Scope (files changed)

- `data/sources.json`: confirmed tier `self_reported`; linkedin.com, x.com, twitter.com and facebook.com registered under it. The individual registration of Brett Herron's personal website was removed with his entry.
- `docs/allowed-sources.md`: section describing the source type and its rules.
- `pwatch/sources.py`: `self_reported` added to the known tiers.
- `schemas/profile.schema.json`: optional `social_accounts`; optional fact fields `self_reported` and `verification_test`.
- `pwatch/social.py`: gate for accounts and self-reported claims, internal skip-log validation, repository check against tracked skip logs, site check.
- `pwatch/dq.py`, `pwatch/cli.py`: `pwatch dq` and `pwatch site build` run the relevant social gates, including the repository check.
- `pwatch/site.py`: site check runs the social gate on profiles, checks rendered markers, fails if a skip log is tracked in the repository, and fails if an internal skip log is in the output.
- `pwatch/profiles.py`, `pwatch/site_profiles.py`: markdown and HTML rendering of the self-reported marker and the accepted accounts.
- `.gitignore`: social profile skip logs.
- Pilot profiles, fetch provenance and skip log: the initial commit added these; the fix round restored both profiles and the fetch provenance to their previous state and removed the skip log from the repository.
- `tests/test_social_profiles.py`: tests, using an in-memory synthetic fixture.
- `itil/changes/CHG-PW-053.md`, `itil/registers/change-log.md`, `STATUS.md`.

## Pilot: City of Cape Town

Sample: 30 councillors, including the mayor, deputy mayor, speaker, chief whip and the mayoral committee members on the roster. The mayoral committee member for Corporate Services is not on the gazetted Cape Town roster under that name and was not sampled.

Final results after the fix round of 29 December 2026:

| Result | Count |
|---|---|
| Attempted | 30 |
| Councillors with at least one accepted account | 0 |
| Accepted accounts | 0 |
| Accepted by test (a) | 0 |
| Accepted by test (b) | 0 |
| Accepted by test (c) | 0 |
| Skipped councillors | 30 |
| Skipped: account found, but no verification test passed | 19 |
| Skipped: no self-listed account found in public search | 11 |

Hit rate: 0 of 30 councillors (0%). The initial pass accepted 2 councillors (3 accounts); none of those 3 accounts meets the rules decided on 29 December 2026. No official City, party or legislature page checked linked to an accepted account, so test (a) had no hits.

Access: public pages only, no login. LinkedIn public profile pages were read without login; experience titles are masked on the public view, while the headline, current organisation and education institution are visible. X profile pages were read through their public preview.

## What stays untouched

- All other profiles, rosters, CoalitionWatch, scorecard and updates data.
- The label set, the privacy notice and the ten watch-site privacy rules.
- Site indexing controls (`robots.txt` `Disallow: /`, `noindex, nofollow`, DRAFT banner).
- Workflows and earlier change records.

## Privacy and POPIA check

- Only public-role facts are stored: positions, career and education. Family references in profile headlines ("Husband and Father") were not copied.
- No phone numbers, emails, home or office addresses, photos or ID numbers. A link hub that lists a phone number was not recorded.
- The people named are elected councillors in their public role.
- Skip reasons are internal and name only public accounts and public roles. The skip log is kept outside the repository.

## Decisions (decided 29 December 2026)

1. **Decided, 29 December 2026: source tier confirmed.** The `self_reported` source tier is confirmed. The owner asked for LinkedIn and other self-listed social media to be used. The proposal marker was removed, and `docs/allowed-sources.md` now says this tier is allowed only under the three verification tests.
2. **Decided, 29 December 2026: test (c) needs a profile or people page.** Test (c) needs an official page that names the person in their role: a party, council or legislature profile or people page. A homepage that merely features someone doesn't count. Brett Herron was re-checked: his website links only to the GOOD party homepage, its donation and volunteer pages, and two GOOD-hosted PDF documents, which are not profile or people pages. The GOOD party team, candidate and other checked pages, and the Western Cape Provincial Parliament member pages, do not link to his website. No qualifying page was found, so his entry was removed. Geordin Hill-Lewis's LinkedIn entry also relied on a party homepage; no qualifying official link was found for it either, and it was removed under the same rule.
3. **Decided, 29 December 2026: paid badges are not identity verification.** A paid X blue badge is not identity verification. Test (b) counts only identity- or affiliation-verified marks: X grey (government) or gold (organisation-affiliated) badges, and LinkedIn's verified identity badge when it is publicly visible. Geordin Hill-Lewis's X account was re-checked and has a blue badge. No qualifying link for test (a) or (c) was found, so the entry was removed. `pwatch/social.py` enforces this, with tests.
4. **Decided, 29 December 2026: no skip logs in the public repository.** The skip log pairs people with unverified accounts. It was removed from the branch in a forward commit and is kept outside the repository. `pwatch dq`, the site build and check, and a test fail if any skip log is tracked in the repository. The skip log remains in the earlier commit `ef8c710aff658ba31624079c1a379a9749939805` on this unmerged branch; the pull request must be squash-merged, so that commit will not reach `main`.

## Verification

- `uv run pytest -q`: 497 passed, 7 skipped (432 passed before this change; 65 new tests).
- `uv run pwatch dq`: pass, 0 failures.
- `uv run pwatch render --check`: exit 0.
- `uv run pwatch site build` and `uv run pwatch site check`: pass.

## Rollback

Leave the draft pull request unmerged, or revert the squash merge commit to pre-change SHA `a3671016abb6fc5ba81850a3abc92cfefffd33b3`. Git is the rollback.

## Round 3: extended test (a), 29 December 2026

Under the strict rules the pilot accepted 0 of 30 Cape Town councillors. The owner wants the Unknown fields filled wherever the 1:1 match is provable, so test (a) was widened without lowering the bar.

**New definition of test (a).** An official source names the person and points to the account. Official sources are:

- a web page of a municipality, council, party, Parliament, legislature or the IEC (`evidence_kind: official_page`), including a party's per-person page, such as a DA, ANC, EFF or GOOD profile or "our councillors" page that links the account;
- a post by the official, long-standing social account of the municipality, a party, or Parliament or a legislature (`evidence_kind: official_social_post`), for example @CityofCT on X, where that post names the person and tags, mentions or links the person's own handle or page.

The official post or page is recorded as `evidence_url`. A repost does not count; the official account must itself name the person and point to the account. Tests (b) and (c) and the earlier decisions stay as they are: a paid X blue badge is not verification; test (c) needs an official page naming the person in their role; skip logs stay outside the repository.

**Enforcement.** `pwatch/social.py` requires, for test (a), `evidence_kind` (`official_page` or `official_social_post`), `evidence_names_person: true` and `evidence_points_to_account: true`. For `official_page`, `evidence_url` must be on an official web host. For `official_social_post`, `evidence_url` must be a post URL of a listed official social account (for example `x.com/CityofCT/status/...`, `instagram.com/cityofct/p/...`, `facebook.com/CityofCT/posts/...`, `linkedin.com/posts/cityofct_...`), and `evidence_is_repost` must be `false`. Whether the post names the person and points to the account is recorded by the researcher in those fields and checked by reviewers against the post; the gate enforces that the fields are present and true. `schemas/profile.schema.json` adds the four fields. `docs/allowed-sources.md` and the profile page note use the new wording.

**Pilot rerun, same 30 councillors.** Public pages only, no login. Checked: the City of Cape Town official X posts, including the December 2026 "Meet Councillor ..." / "Meet Alderman ..." series and their images, the City's Instagram and LinkedIn "Meet" posts, other City of Cape Town posts that mention councillor handles, the City website council and mayoral committee pages, DA people and ward pages, GOOD, FF Plus and Al Jama-ah pages, and the Western Cape Provincial Parliament member page for Brett Herron.

| Result | Count |
|---|---|
| Attempted | 30 |
| Councillors with at least one accepted account | 0 |
| Accepted accounts | 0 |
| Accepted by test (a), `official_page` | 0 |
| Accepted by test (a), `official_social_post` | 0 |
| Accepted by test (b) | 0 |
| Accepted by test (c) | 0 |
| Skipped councillors | 30 |
| Skipped: account found, but no verification test passed | 19 |
| Skipped: no self-listed account found in public search | 11 |

Hit rate: 0 of 30 councillors (0%). Why the extended test (a) found no match:

- The City's "Meet" posts on X, Instagram and LinkedIn name each mayoral committee member and their portfolio, and the images show the name and portfolio, but none of them tags, mentions or links the person's own handle or page. They name the person but do not point to the account.
- Other City of Cape Town posts do mention councillor handles, for example "Councillor @RobQuintas", "Alderman @GrantTwigg", "Alderman @AndrewsEddie", "Mayor @geordinhl" and "Alderman @VosJames", but those posts identify the person by handle and role only and do not write the person's name. They point to the account but do not name the person. No City post was found that does both.
- The City website pages checked link only the City's own social accounts. The DA people and ward pages, and the GOOD, FF Plus and Al Jama-ah pages checked, link only the party's own accounts. No party per-person page linking a councillor's own account was found.

The per-person skip reasons are kept outside the repository.

**Verification, round 3.** `uv run pytest -q`: 518 passed, 7 skipped (21 new tests for the extended test (a)). `pwatch dq`: pass. `pwatch render --check`: exit 0. Site build and site check: pass.

