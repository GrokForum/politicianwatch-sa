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
- **(b) Platform-verified and matching.** The platform shows the account as verified (`platform_verified: true`), and the matched details include the name, the role, and the municipality, ward or party.
- **(c) Links back to an official page.** The account links to an official page that lists the person. The official page is recorded as `evidence_url`.

Each accepted account records the platform, account URL, display name, test passed, matched details, evidence URL and note, and retrieved date. When in doubt, the account is skipped.

## Label choice

Claims are labelled **Reported** and marked `self_reported: true`. The page shows "Self-reported by the person on their own account" with the verification test. A new "Self-reported" label was not added: the label set is a closed list shared by the schema, the site claim check, the method page and the updates format, and a self-reported claim is a report (by the person) rather than an official record, which is what Reported already means. The marker keeps the distinction visible without changing the shared label set.

## Scope (files changed)

- `data/sources.json`: new tier `self_reported`; linkedin.com, x.com, twitter.com, facebook.com and the personal website brettherron.co.za registered under it (proposed, owner to confirm).
- `docs/allowed-sources.md`: proposed section describing the source type and its rules.
- `pwatch/sources.py`: `self_reported` added to the known tiers.
- `schemas/profile.schema.json`: optional `social_accounts`; optional fact fields `self_reported` and `verification_test`.
- `pwatch/social.py`: gate for accounts and self-reported claims, internal skip-log check, site check.
- `pwatch/dq.py`, `pwatch/cli.py`: `pwatch dq` runs the social gate and the skip-log check.
- `pwatch/site.py`: site check runs the social gate on profiles, checks rendered markers, and fails if an internal skip log is in the output.
- `pwatch/profiles.py`, `pwatch/site_profiles.py`: markdown and HTML rendering of the self-reported marker and the accepted accounts.
- `data/profiles/cape-town-2026/geordin-gwyn-hill-lewis.json` and `brett-norton-herron.json`, with their markdown renderings: pilot data.
- `data/raw/manifest.jsonl`: fetch provenance for the pilot sources.
- `private/social-profile-skips-chg-pw-053.json`: internal pilot log with every attempt and skip reason. Not rendered and not copied into the site.
- `tests/test_social_profiles.py`: tests.
- `itil/changes/CHG-PW-053.md`, `itil/registers/change-log.md`, `STATUS.md`.

## Pilot: City of Cape Town

Sample: 30 councillors, including the mayor, deputy mayor, speaker, chief whip and the mayoral committee members on the roster. The mayoral committee member for Corporate Services is not on the gazetted Cape Town roster under that name and was not sampled.

| Result | Count |
|---|---|
| Attempted | 30 |
| Councillors with at least one accepted account | 2 |
| Accepted accounts | 3 |
| Accepted by test (a) | 0 |
| Accepted by test (b) | 1 |
| Accepted by test (c) | 2 |
| Skipped councillors | 28 |
| Skipped: account found, but not platform-verified and no official link either way | 17 |
| Skipped: no self-listed account found in public search | 11 |

Hit rate: 2 of 30 councillors (7%). No official City, party or legislature page checked linked to an individual councillor's account, so test (a) had no hits. LinkedIn public pages do not show verification status, so LinkedIn accounts can pass only (a) or (c).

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
- Skip reasons are internal and name only public accounts and public roles.

## Open questions for the owner

1. Confirm the new `self_reported` source type and the registry entries. Registry changes need the owner's confirmation, and the allowed-sources list currently excludes personal social media.
2. Test (c) for Brett Herron: his website links to the GOOD party homepage, which features him, rather than to his party profile page. Is a party homepage that names the person enough for (c)? If not, his entry is removed.
3. Test (b) treats the X verification badge as platform-verified. On X this badge is a paid subscription, not an identity check by itself; the name, role and party match carries the identity check. Confirm this reading.
4. The repository is public, so the internal skip log in `private/` is visible on GitHub although it is not on the site. Say if skip logs should be kept off the repository instead.

## Verification

- `uv run pytest -q`: 464 passed, 7 skipped (432 passed before this change; 32 new tests).
- `uv run pwatch dq`: pass, 0 failures.
- `uv run pwatch render --check`: exit 0.
- `uv run pwatch site build` and `uv run pwatch site check`: pass.

## Rollback

Leave the draft pull request unmerged, or revert the merge commit to pre-change SHA `a3671016abb6fc5ba81850a3abc92cfefffd33b3`. Git is the rollback.
