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
