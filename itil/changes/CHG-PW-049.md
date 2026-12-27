# CHG-PW-049 — City of Tshwane 2026 councillor roster

| Field | Value |
|---|---|
| Requested by / date (SAST) | Build mandate for the next metro expansion, 27 December 2026, following the owner's GO t1357u (19 December 2026) to extend the site beyond Johannesburg, other metros first. Named change per metro. |
| Type | Normal-low (data addition on the existing multi-metro pipeline: City of Tshwane 2026 councillor roster and 214 gazette-only draft profiles, tests) |
| Environment | DEV. Draft pull request only. No merge, publish, or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-049-tshwane-roster` from `origin/main` `59e38294923b547432d7a98efee2d3aa15d99b4c` |
| Pre-change commit (rollback SHA) | `59e38294923b547432d7a98efee2d3aa15d99b4c` |
| Numbering | `CHG-PW-049`: next free number after 046, 047 and 048 (all merged). 045 stays reserved for the #37 follow-ups. The CHG-PW-047 rollout table listed Tshwane as CHG-PW-048, but 048 was used for the Wave 2 shared groundwork, so Tshwane takes 049. |

## Goal

Add the next metropolitan municipality on the existing multi-metro pipeline: **City of Tshwane (TSH)**, from Government Gazette 55741 (13 November 2026, Notice 8183, pages 47–50; PDF SHA-256 `cd544faf2a703a81eb4466bbfcd3618f5ade03c7b456538116b385c266058798`): 214 councillors (107 ward seats, 107 PR seats; 0 parse errors, 0 missing wards, 0 duplicate slugs, 0 slug collisions with Johannesburg or Cape Town).

Seats by party, as gazetted: Democratic Alliance 74, ActionSA 48, African National Congress 44, Vryheidsfront Plus / Freedom Front Plus 17, Economic Freedom Fighters 13, uMkhonto weSizwe Party 4, South African Communist Party 3, Patriotic Alliance 2, and one seat each for the African Christian Democratic Party, African Independent Congress, African Transformation Movement, Afrika Mayibuye Movement, Build One South Africa, Rise Mzansi, Security Personnel Party of South Africa, Service Delivery Party and United Africans Transformation. No party reached the 108-seat majority, so the council JSON records the council as hung (Confirmed, from the gazette).

## Scope (files changed)

- `pwatch/settings.py`: `ACTIVE_METROS = ("joburg-2026", "cape-town-2026", "tshwane-2026")`.
- `data/roster/tshwane-2026.csv`: 214 TSH councillors parsed from Gazette 55741, same columns and format as the Cape Town roster.
- `data/roster/tshwane-2026-council.json`: council metadata with the Wave 2 geo fields (`mdb_code: "TSH"`, `mdb_vintage: "2021"`, `province_code: "GP"`). Executive mayor Unknown (gazette-only seed).
- `data/profiles/tshwane-2026/*.json` and `*.md`: 214 gazette-only draft CV profiles (`change: "CHG-PW-049"`, geo-tagged `TSH` / `2021` / `GP`) and their rendered markdown.
- `pwatch/site.py`: Method section 1 scope sentence now names the City of Tshwane alongside Johannesburg and Cape Town.
- `tests/test_tshwane.py`: new tests for the Tshwane roster, council JSON, geo fields, profile keys, slug uniqueness across metros, site build and the duplicate-slug gate.
- `tests/test_multi_metro.py`, `tests/test_profiles.py`, `tests/test_groundwork.py`: committed-data counts updated from 505 roster rows / 504 active profiles to 719 / 718; geo-tag test accepts `TSH`.
- `itil/changes/CHG-PW-049.md` and `itil/registers/change-log.md`: this change record and register row.

## What stays untouched

- All Johannesburg profiles (269 active, 1 on hold) and all 235 Cape Town profiles.
- CoalitionWatch data (`data/coalitions/`) and the council scorecard.
- `geo-ref.lock.json`, schemas, and the geo validation code.
- Privacy notice (`/privacy/`) and the ten watch-site privacy rules.
- Site indexing controls (`noindex, nofollow`, `robots.txt` `Disallow: /`, DRAFT banner, CSP).
- Workflows, `itil/changes/` history and existing change records.

## Privacy and POPIA check

- All 214 City of Tshwane records contain only public official seat data published in Government Gazette 55741 (gazetted name, party, seat type, ward number/ID or PR list rank, council, and gazette page number).
- Public figures in their public elected role are named in full under watch-site privacy rule 1.
- No home addresses, ID numbers, personal phone numbers or emails, private family members, or health information are recorded. No adverse, court or scandal items are recorded.

## Verification

- `uv run pytest -q`
- `uv run pwatch dq`
- `uv run pwatch render --check`
- `uv run pwatch site build` and `uv run pwatch site check`
- review kit clean (exit 0)

## Rollback

Leave the draft pull request unmerged, or revert the merge commit to pre-change SHA `59e38294923b547432d7a98efee2d3aa15d99b4c`. Git is the rollback.
