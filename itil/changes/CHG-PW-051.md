# CHG-PW-051 — eThekwini Municipality 2026 councillor roster

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner's build GO (29 December 2026, 02:12 SAST) for the next PoliticianWatch SA roadmap milestone: the eThekwini (ETH, KZN) 2026 councillor roster. Named change per metro. |
| Type | Normal-low (data addition on the existing multi-metro pipeline: eThekwini Municipality 2026 councillor roster and 223 gazette-only draft profiles, tests) |
| Environment | DEV. Draft pull request only. No merge, publish, or deploy without the owner's named GO on the exact head. |
| Branch | `rfc/CHG-PW-051-ethekwini-roster` from `origin/main` `4014fcfe56b6f5ec673c7387fcf71ffa50762f1e` |
| Pre-change commit (rollback SHA) | `4014fcfe56b6f5ec673c7387fcf71ffa50762f1e` |
| Numbering | `CHG-PW-051`: next free number after 050 (merged). 045 stays reserved for the #37 follow-ups. The CHG-PW-047 rollout table listed eThekwini as CHG-PW-050, but 050 was used for the City of Ekurhuleni roster, so eThekwini takes 051. |

## Goal

Add the next metropolitan municipality on the existing multi-metro pipeline, modelled on CHG-PW-050 (City of Ekurhuleni): **eThekwini Municipality (ETH)**, from Government Gazette 55741 (13 November 2026, Notice 8183, pages 75–78; PDF SHA-256 `cd544faf2a703a81eb4466bbfcd3618f5ade03c7b456538116b385c266058798`): 223 councillors (112 ward seats, 111 PR seats; 0 parse errors, 0 missing wards, 0 duplicate slugs, 0 slug collisions with Johannesburg, Cape Town, Tshwane or Ekurhuleni). The PDF was re-downloaded on 29 December 2026 (HTTP 200) and its SHA-256 matches the committed checksum.

Seats by party, as gazetted: uMkhonto weSizwe Party 86, Democratic Alliance 57, African National Congress 37, Inkatha Freedom Party 15, ActionSA 7, Economic Freedom Fighters 4, African Transformation Movement 2, eThekwini Ratepayers Political Movement 2, Vryheidsfront Plus / Freedom Front Plus 2, and one seat each for the 1860NIC Congress, African Christian Democratic Party, African Independent Congress, Al Jama-ah, Democratic Liberal Congress, Independent People's Party, Minority Front, Patriotic Alliance, People's Freedom Party, People's Revolutionary Movement and South African Communist Party (20 parties). No party reached the 112-seat majority, so the council JSON records the council as hung (Confirmed, from the gazette).

Cross-checks (29 December 2026, SAST):

- IEC Seat Calculation Detail for ETH (`https://results.elections.org.za/home/LGEPublicReports/1887/Seat%20Calculation%20Detail/KN/ETH.pdf`, HTTP 200, SHA-256 `1087e8f07b5fe3012968a0d2c90d025e33a9eb903fc74d786f7e06a7031cbfa2`): 223 seats, 112 ward and 111 PR, 0 independent ward councillors. Party totals and the ward/PR split per party agree with the gazetted roster for all 20 parties (uMkhonto weSizwe Party 86 = 73 ward + 13 PR; Democratic Alliance 57 = 33 + 24; African National Congress 37 = 2 + 35; Inkatha Freedom Party 15 = 4 + 11; ActionSA 7 PR; Economic Freedom Fighters 4 PR). Used as a check only; every roster row cites the gazette.
- eThekwini Municipality website, Council page (`https://www.durban.gov.za/page/council`, HTTP 200): the page states "The Council has 222 councillors" and its party breakdown totals 222 seats (111 ward, 111 PR) with the African National Congress on 96 seats. Those figures are the 2021–2026 council, not the 4 November 2026 result, so the page does not confirm the 2026 seat count and lists no 2026 councillor names. No fact is sourced from it.
- Coverage: all 223 gazetted seats are recorded. No gap. Each of the 223 roster rows was re-matched exactly (party, ward ID or PR rank, surname, given names, seat kind) to one of the 223 `ETH - eThekwini` lines in the gazette text; wards 1–112 each appear once, and PR list ranks are consecutive within each party.

## Scope (files changed)

- `pwatch/settings.py`: `ACTIVE_METROS = ("joburg-2026", "cape-town-2026", "tshwane-2026", "ekurhuleni-2026", "ethekwini-2026")`.
- `data/roster/ethekwini-2026.csv`: 223 ETH councillors parsed from Gazette 55741, same columns and format as the Ekurhuleni roster.
- `data/roster/ethekwini-2026-council.json`: council metadata with the Wave 2 geo fields (`mdb_code: "ETH"`, `mdb_vintage: "2021"`, `province_code: "KZN"`). Executive mayor Unknown (gazette-only seed).
- `data/profiles/ethekwini-2026/*.json` and `*.md`: 223 gazette-only draft CV profiles (`change: "CHG-PW-051"`, geo-tagged `ETH` / `2021` / `KZN`) and their rendered markdown.
- `pwatch/site.py`: Method section 1 scope sentence now names eThekwini Municipality alongside Johannesburg, Cape Town, Tshwane and Ekurhuleni.
- `tests/test_ethekwini.py`: new tests for the eThekwini roster, council JSON, party counts, geo fields, profile keys, slug uniqueness across metros, site build and the duplicate-slug gate.
- `tests/test_multi_metro.py`, `tests/test_profiles.py`, `tests/test_groundwork.py`, `tests/test_tshwane.py`, `tests/test_ekurhuleni.py`: committed-data counts updated from 943 roster rows / 942 active profiles to 1166 / 1165; geo-tag test accepts `ETH`.
- `itil/changes/CHG-PW-051.md` and `itil/registers/change-log.md`: this change record and register row.

## What stays untouched

- All Johannesburg profiles (269 active, 1 on hold), all 235 Cape Town profiles, all 214 Tshwane profiles and all 224 Ekurhuleni profiles.
- CoalitionWatch data (`data/coalitions/`) and the council scorecard.
- `geo-ref.lock.json`, schemas, and the geo validation code.
- Privacy notice (`/privacy/`) and the ten watch-site privacy rules.
- Site indexing controls (`noindex, nofollow`, `robots.txt` `Disallow: /`, DRAFT banner, CSP).
- Workflows, `itil/changes/` history and existing change records.

## Privacy and POPIA check

- All 223 eThekwini Municipality records contain only public official seat data published in Government Gazette 55741 (gazetted name, party, seat type, ward number/ID or PR list rank, council, and gazette page number).
- Public figures in their public elected role are named in full under watch-site privacy rule 1.
- No home addresses, ID numbers, personal phone numbers or emails, private family members, or health information are recorded. No adverse, court or scandal items are recorded.

## Verification

- `uv run pytest -q`
- `uv run pwatch dq`
- `uv run pwatch render --check`
- `uv run pwatch site build` and `uv run pwatch site check`
- review kit clean (exit 0)

## Rollback

Leave the draft pull request unmerged, or revert the merge commit to pre-change SHA `4014fcfe56b6f5ec673c7387fcf71ffa50762f1e`. Git is the rollback.
