# CHG-PW-050 — City of Ekurhuleni 2026 councillor roster

| Field | Value |
|---|---|
| Requested by / date (SAST) | Build mandate for the next metro expansion, 28 December 2026, following the owner's GO t1357u (19 December 2026) to extend the site beyond Johannesburg, other metros first, and the owner's instruction of 28 December 2026 to keep going with the roadmap. Named change per metro. |
| Type | Normal-low (data addition on the existing multi-metro pipeline: City of Ekurhuleni 2026 councillor roster and 224 gazette-only draft profiles, tests) |
| Environment | DEV. Draft pull request only. No merge, publish, or deploy without the owner's named GO on the exact head. |
| Branch | `rfc/CHG-PW-050-ekurhuleni-roster` from `origin/main` `bf9084021843ee7ad30dd4a0c73d26588d474b03` |
| Pre-change commit (rollback SHA) | `bf9084021843ee7ad30dd4a0c73d26588d474b03` |
| Numbering | `CHG-PW-050`: next free number after 049 (merged). 045 stays reserved for the #37 follow-ups. The CHG-PW-047 rollout table listed Ekurhuleni as CHG-PW-049, but 049 was used for the City of Tshwane roster, so Ekurhuleni takes 050. |

## Goal

Add the next metropolitan municipality on the existing multi-metro pipeline: **City of Ekurhuleni (EKU)**, from Government Gazette 55741 (13 November 2026, Notice 8183, pages 40–43; PDF SHA-256 `cd544faf2a703a81eb4466bbfcd3618f5ade03c7b456538116b385c266058798`): 224 councillors (112 ward seats, 112 PR seats; 0 parse errors, 0 missing wards, 0 duplicate slugs, 0 slug collisions with Johannesburg, Cape Town or Tshwane). The PDF was re-downloaded on 28 December 2026 (HTTP 200) and its SHA-256 matches the committed checksum.

Seats by party, as gazetted: Democratic Alliance 66, African National Congress 59, ActionSA 40, uMkhonto weSizwe Party 15, Economic Freedom Fighters 14, Vryheidsfront Plus / Freedom Front Plus 11, Inkatha Freedom Party 3, Patriotic Alliance 3, African Transformation Movement 2, Rise Mzansi 2, South African Communist Party 2, and one seat each for the African Christian Democratic Party, African Independent Congress, Afrika Mayibuye Movement, Build One South Africa, Pan Africanist Congress of Azania, The Movement for Social Justice and United Africans Transformation. No party reached the 113-seat majority, so the council JSON records the council as hung (Confirmed, from the gazette).

Cross-checks (28 December 2026, SAST):

- IEC Seat Calculation Detail for EKU (`https://results.elections.org.za/home/LGEPublicReports/1887/Seat%20Calculation%20Detail/GP/EKU.pdf`, HTTP 200, SHA-256 `5af0646ace670407f0878f951edcfaa4361c1738dbaf29a09c6ebf1f29cdf3f7`): 224 seats, 112 ward and 112 PR; party totals agree with the gazetted roster (Democratic Alliance 66, African National Congress 59, ActionSA 40, uMkhonto weSizwe Party 15, Economic Freedom Fighters 14, Vryheidsfront Plus / Freedom Front Plus 11). Used as a check only; every roster row cites the gazette.
- City of Ekurhuleni website (`https://www.ekurhuleni.gov.za/`): a plain HTTPS request fails certificate verification because the server does not send its intermediate certificate (curl error 60, unable to get local issuer certificate). With certificate verification turned off for this reachability check only, the homepage and `https://www.ekurhuleni.gov.za/my-council/council/` return HTTP 200. The Council page states that Ekurhuleni has 112 wards and 224 councillors (112 ward and 112 PR) but does not list councillor names, so it confirms the seat count only. `ekurhuleni.gov.za` is not in the allowed-source registry, and no fact is sourced from it.
- Coverage: all 224 gazetted seats are recorded. No gap. Each of the 224 roster rows was re-matched to its gazette line (name, party, ward ID or PR rank, page).

## Scope (files changed)

- `pwatch/settings.py`: `ACTIVE_METROS = ("joburg-2026", "cape-town-2026", "tshwane-2026", "ekurhuleni-2026")`.
- `data/roster/ekurhuleni-2026.csv`: 224 EKU councillors parsed from Gazette 55741, same columns and format as the Tshwane roster.
- `data/roster/ekurhuleni-2026-council.json`: council metadata with the Wave 2 geo fields (`mdb_code: "EKU"`, `mdb_vintage: "2021"`, `province_code: "GP"`). Executive mayor Unknown (gazette-only seed).
- `data/profiles/ekurhuleni-2026/*.json` and `*.md`: 224 gazette-only draft CV profiles (`change: "CHG-PW-050"`, geo-tagged `EKU` / `2021` / `GP`) and their rendered markdown.
- `pwatch/site.py`: Method section 1 scope sentence now names the City of Ekurhuleni alongside Johannesburg, Cape Town and Tshwane.
- `tests/test_ekurhuleni.py`: new tests for the Ekurhuleni roster, council JSON, party counts, geo fields, profile keys, slug uniqueness across metros, site build and the duplicate-slug gate.
- `tests/test_multi_metro.py`, `tests/test_profiles.py`, `tests/test_groundwork.py`, `tests/test_tshwane.py`: committed-data counts updated from 719 roster rows / 718 active profiles to 943 / 942; geo-tag test accepts `EKU`.
- `itil/changes/CHG-PW-050.md` and `itil/registers/change-log.md`: this change record and register row.

## What stays untouched

- All Johannesburg profiles (269 active, 1 on hold), all 235 Cape Town profiles and all 214 Tshwane profiles.
- CoalitionWatch data (`data/coalitions/`) and the council scorecard.
- `geo-ref.lock.json`, schemas, and the geo validation code.
- Privacy notice (`/privacy/`) and the ten watch-site privacy rules.
- Site indexing controls (`noindex, nofollow`, `robots.txt` `Disallow: /`, DRAFT banner, CSP).
- Workflows, `itil/changes/` history and existing change records.

## Privacy and POPIA check

- All 224 City of Ekurhuleni records contain only public official seat data published in Government Gazette 55741 (gazetted name, party, seat type, ward number/ID or PR list rank, council, and gazette page number).
- Public figures in their public elected role are named in full under watch-site privacy rule 1.
- No home addresses, ID numbers, personal phone numbers or emails, private family members, or health information are recorded. No adverse, court or scandal items are recorded.

## Verification

- `uv run pytest -q`
- `uv run pwatch dq`
- `uv run pwatch render --check`
- `uv run pwatch site build` and `uv run pwatch site check`
- review kit clean (exit 0)

## Rollback

Leave the draft pull request unmerged, or revert the merge commit to pre-change SHA `bf9084021843ee7ad30dd4a0c73d26588d474b03`. Git is the rollback.
