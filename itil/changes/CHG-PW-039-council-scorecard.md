# CHG-PW-039 — CoalitionWatch council scorecard (data, gate and method; no public page)

| Field | Value |
|---|---|
| Requested by / date (SAST) | The owner's GO, 9 December 2026. The request covers this branch and one draft pull request only. |
| Type | Normal-medium (new data file, schema, gate in `pwatch dq`, tests and method doc; one source-registry addition) |
| Environment | DEV. Draft pull request only. No public site page, no merge and no deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-039-council-scorecard` from `origin/main` `b2450c657c15fec98542edbf76c1848048ec44d6` |
| Pre-change commit (rollback SHA) | `b2450c657c15fec98542edbf76c1848048ec44d6` |
| Numbering | `CHG-PW-039`: 035 is open pull request #29, 036 to 038 are merged. |

## Why

The owner asked for a council scorecard for the eight metros: a check of a claim about the DA (top three, above 30%, no mayors), councillor pay limits, a small set of delivery measures and the rule on declaring financial interests, built from primary records with the CoalitionWatch labels.

## What changes

- `data/coalitions/scorecard.json` (new). Per metro: the DA's votes, share, seats, ward and PR split and rank from the IEC seat calculation (Proven); the executive mayor and party reused from `coalitions.json` (Established there); the verdict on each part of the claim; the Auditor-General's 2024-25 outcome and closing balances of unauthorised, irregular and fruitless and wasteful expenditure (Proven); council activity counted from `coalitions.json`; 100-day plan status; interests-register status. Plus the claim summary, the pay upper limits from Government Gazette No. 55749 (Notice 8194, 17 November 2026; Proven; "upper limit, not actual pay") and the interests rule (Code of Conduct for Councillors, item 8; Proven).
- `schemas/scorecard.schema.json` (new).
- `pwatch/scorecard.py` (new): `check_scorecard`. Reuses the CoalitionWatch label, source and public-role-only checks. It recomputes the DA share and every verdict part, checks seats, PDF hashes, print dates, mayors and event counts against `coalitions.json`, requires the pay caveat and Proven pay, and fails any extra key in a metro's interests-register entry (mechanism only).
- `pwatch/cli.py`, `pwatch/settings.py`: `pwatch dq` runs the scorecard gate (new `--scorecard` option) and reports `scorecard_metros`.
- `tests/test_scorecard.py` (new): data, gate and schema tests.
- `docs/council-scorecard.md` (new): method, labels, the pay caveat, the tables and what is not measured yet.
- `data/sources.json`, `docs/allowed-sources.md`: one addition, `agsa.co.za` tier 1 (the owner named the Auditor-General as a primary source on 9 December 2026). Please confirm in review.
- `data/raw/manifest.jsonl`: fetch rows for the sources used, 9 December 2026. One row is a gov.za copy of the same Gazette notice fetched for cross-checking; it is not cited.
- `itil/registers/change-log.md` and `STATUS.md`: one row each.

No public site page and no change to the CoalitionWatch page or `coalitions.json`. The metro map stays held. Pull request #29 is untouched.

## Result of the claim check

Top three in seats: all eight metros. Above 30%: JHB, TSH, EKU, CPT, NMB, MAN (not ETH 25.51%, BUF 16.87%). No DA executive mayor: JHB, TSH, EKU, ETH, BUF, MAN. The claim is wrong in Cape Town and Nelson Mandela Bay (DA executive mayors) and fails on the 30% part in eThekwini and Buffalo City. All three parts hold in Johannesburg, Tshwane, Ekurhuleni and Mangaung. Combined label: Established.

## Sources

IEC seat calculation PDFs (tier 1), re-fetched 9 December 2026 with HTTP 200 and hashes equal to those in `coalitions.json`. Government Gazette No. 55749 via Gazette Finder's copy of the GPW issue (tier 1). Auditor-General MFMA 2024-25 municipality pages (tier 1, new entry). City of Cape Town copy of the Code of Conduct for Councillors (tier 1). Mail & Guardian, Daily Maverick, Politicsweb and IOL (tier 2). ElectionSePush is linked only and not scraped. No automated SAFLII request. No TLS or 403 bypass. No individual councillor's declared interests and no private details are recorded.

## Test plan

`uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, site build and `site check`, review kit on the exact head.

## Rollback

Leave the pull request unmerged, or `git revert` the merge (back to base `b2450c657c15fec98542edbf76c1848048ec44d6`). The change adds files and one dq hook; reverting removes them with no data migration.

## Seen, not touched

- Each metro's remuneration grade, actual councillor pay, capital budget spent, and interests registers for the new term are not established; see `docs/council-scorecard.md`.
- The Engineering News report on political posts and other CoalitionWatch daily items are out of scope here.
