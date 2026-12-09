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
- `data/sources.json`, `docs/allowed-sources.md`: one addition, `agsa.co.za` tier 1. Owner decision, 9 Dec 2026, 18:32 SAST: "Yes, add agsa.co.za as tier 1".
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

## Review fixes (one forward commit after head 73fa0611)

- dq coupling: a new event in `coalitions.json` no longer makes `pwatch dq` fail. The scorecard's `events_logged` count is a snapshot (as at the coalitions date, 8 December 2026); when it differs from `coalitions.json`, `scorecard_warnings` reports it as a dq warning, so a daily sweep does not have to touch `scorecard.json` and the nightly or daily edition is not blocked. The count must still be a non-negative integer, and the mayor cross-checks still fail on a mismatch. Tests updated: a new coalitions event gives a warning, not a failure.
- Tests pin the Auditor-General data the way the pay figures are pinned: all eight 2024-25 outcomes and movements, the audit year, the unauthorised, irregular and fruitless and wasteful closing balances, and the eight IEC value A totals used for the DA share.
- Docs: the DA-share basis is stated as the DA's votes as a share of the total valid votes cast for all parties in the IEC seat calculation (value A), which combines the PR ballot and the ward ballot and counts parties only (votes for independent ward candidates are not included). The basis field in `scorecard.json` uses the same wording.
- Owner answers, 9 December 2026 18:32 SAST. Registry: Owner decision, 9 Dec 2026, 18:32 SAST: "Yes, add agsa.co.za as tier 1". Recorded in `data/sources.json`, `docs/allowed-sources.md` and `docs/council-scorecard.md`. Claim wording: "Keep it as 'in the metros' and show the exceptions". The claim stays "In the metros, the DA finished in the top three with more than 30% of the votes, yet holds no executive mayor post." Its exceptions are spelled out in `claim_check.exceptions` (data), the docs and the PR body: the DA is under 30% in eThekwini (25.51%) and Buffalo City (16.87%), and it holds the mayoralty in Cape Town and Nelson Mandela Bay. The gate checks that the exceptions list names every metro where the claim fails.
- Reviewer fixes in the same commit:
  - Provenance: the eight Auditor-General municipality page fetches logged earlier are about 2 KB JavaScript shell pages, so they do not hold the figures. Eight new manifest rows log the site's public data feed (`https://mfma-2025.agsa.co.za/api/municipalities/<slug>`), with URL, fetch time, SHA-256 and size for each metro; the stored feed copies match the recorded outcomes, movements and balances for all eight. The human page URL stays as the citation link in `scorecard.json`.
  - Gate pins: `pay.grade` (6), the eight Auditor-General outcomes, movements, audit years and expenditure closing balances, `da_rank_seats` (also cross-checked against the seat rows in `coalitions.json`) and the `claim_check.verdict` text. The coalitions-drift check stays a warning.

## Review fix (one forward commit after head 43e91f9e)

- The earlier test `test_new_coalitions_event_is_a_warning_not_a_failure` also asserted that the committed scorecard and `coalitions.json` had no event drift, so a valid new coalitions event would have failed pytest (the nightly runs pytest before dq). The test is rewritten: it copies both files to a temporary folder, adds one event to the coalitions copy there, and asserts that `pwatch dq` exits 0 with the drift warning. It asserts nothing about drift in the committed data. No other test asserts `events_logged` equality on the committed data. The mayor cross-check tests are unchanged: a mayor that differs from `coalitions.json` still fails.
- Scratch proof: with one extra Tshwane event added to `coalitions.json` in a scratch copy, pytest passed (301) and `pwatch dq` passed with one warning.
- `docs/council-scorecard.md`: removed a doubled "The" in the DA-share sentence.
