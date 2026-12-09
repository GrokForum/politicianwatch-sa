# Council scorecard (CHG-PW-039)

The council scorecard is a data file for South Africa's eight metropolitan municipalities after the 4 November 2026 local government elections. It checks one claim about the DA, records the legal upper limits on councillor pay, keeps a small set of delivery measures and sets out the rule on declaring councillors' financial interests. It is data only: there is no public page for it yet, and the CoalitionWatch page is unchanged.

E&OE. Methodology: [CoalitionWatch](coalitionwatch.md) and this page. Corrections and privacy requests: privacy@grokforum.site.

## Files

| File | Purpose |
|---|---|
| `data/coalitions/scorecard.json` | The data. One object per metro, in the CoalitionWatch order (JHB, TSH, EKU, CPT, ETH, NMB, BUF, MAN), plus the claim check, pay and declared-interests sections. |
| `schemas/scorecard.schema.json` | The JSON Schema for that file (shape, enums, required keys, no extra keys). |
| `pwatch/scorecard.py` | The gate (`check_scorecard`). `pwatch dq` runs it with the CoalitionWatch gate and exits 2 on any failure. `scorecard_warnings` adds warnings only, for example when the scorecard's count of logged events has drifted from `coalitions.json`. |
| `tests/test_scorecard.py` | Tests for the data, the gate and the schema. |

## Labels and sources

The scorecard uses the five CoalitionWatch labels (Proven, Established, Alleged, Disputed, Not established) and the same source rules as `coalitions.json`: Proven needs a tier-1 (official) source; Established needs two independent tier-1 or tier-2 publishers; only Not established may have no source. A label may be lower than the evidence supports, never higher. Gaps are written as Not established or Unknown. Nothing is guessed.

Sources are primary (IEC, Government Gazette, Auditor-General, City) or registered mainstream outlets. Each source was fetched with `pwatch fetch-source`, so its retrieval is logged in `data/raw/manifest.jsonl`. This change adds one registry entry, `agsa.co.za` (tier 1). Owner decision, 9 Dec 2026, 18:32 SAST: "Yes, add agsa.co.za as tier 1". ElectionSePush (https://esp.info) is linked only; it is not scraped and not used as a source. SAFLII is not used.

## 1. The DA claim

**Claim checked:** In the metros, the DA finished in the top three with more than 30% of the votes, yet holds no executive mayor post.

**Method.** For each metro, the DA's votes, seats and rank come from the IEC's 2026 seat calculation PDF for that council (Proven). The PDFs were fetched again on 9 December 2026 (HTTP 200); their SHA-256 hashes match the copies recorded in `coalitions.json`. The vote share is the DA's votes as a share of the total valid votes cast for all parties in the IEC seat calculation (value A on the PDF). Under the IEC's metro method (Schedule 1 of the Municipal Structures Act), A combines the PR ballot and the ward ballot, counting votes cast for parties only: votes for independent ward candidates are not included. It is not the PR-ballot-only share, which was not used. Rank is by council seats. The executive mayor and party come from `coalitions.json` (Established there, from two or more independent outlets); the gate checks that the name, party and label match that record on the same metro. Each part of the verdict is recomputed by the gate from these figures. The gate also pins the DA's rank by seats and cross-checks it against the seat rows in `coalitions.json`, pins the verdict text, pins the pay table grade (6) and pins the eight Auditor-General outcomes, movements, years and expenditure balances.

**Verdict.** Partly true. The DA was in the top three in all eight metros and above 30% in six. It holds the executive mayor post in two metros (Cape Town and Nelson Mandela Bay), so 'no mayors' is wrong there. All three parts hold together in four metros: Johannesburg, Tshwane, Ekurhuleni and Mangaung.

**Exceptions.** The claim fails in these metros:

- The DA is under 30% in eThekwini (25.51%) and Buffalo City (16.87%).
- The DA holds the mayoralty in Cape Town and Nelson Mandela Bay.


| Metro | DA share | DA seats | DA rank (seats) | Executive mayor | Top 3 | Over 30% | No DA mayor | Whole claim |
|---|---|---|---|---|---|---|---|---|
| JHB | 35.02% | 91 of 270 (51 ward, 40 PR) | 1 | Herman Mashaba (ActionSA) | Yes | Yes | Yes | Holds |
| TSH | 34.51% | 74 of 214 (37 ward, 37 PR) | 1 | Nasiphi Moya (ActionSA) | Yes | Yes | Yes | Holds |
| EKU | 30.82% | 66 of 224 (34 ward, 32 PR) | 1 | Mziyanda Mketsu (ANC) | Yes | Yes | Yes | Holds |
| CPT | 56.57% | 133 of 235 (86 ward, 47 PR) | 1 | Geordin Hill-Lewis (DA) | Yes | Yes | **No** | **Fails** |
| ETH | 25.51% | 57 of 223 (33 ward, 24 PR) | 2 | Mxolisi Phakathi (MK) | Yes | **No** | Yes | **Fails** |
| NMB | 44.44% | 53 of 120 (28 ward, 25 PR) | 1 | Retief Odendaal (DA) | Yes | Yes | **No** | **Fails** |
| BUF | 16.87% | 17 of 100 (6 ward, 11 PR) | 3 | Princess Faku (ANC) | Yes | **No** | Yes | **Fails** |
| MAN | 33.63% | 34 of 101 (14 ward, 20 PR) | 2 | Vumile Nikelo (ANC) | Yes | Yes | Yes | Holds |

Labels: the top-three and over-30% parts are Proven (IEC). The no-DA-mayor part and the combined verdict are Established, because the executive mayors are Established.

Where the claim fails:

- Cape Town and Nelson Mandela Bay: the executive mayor is from the DA (Geordin Hill-Lewis and Retief Odendaal), so "no DA mayor" is wrong there.
- eThekwini (25.51%) and Buffalo City (16.87%): the DA's share was below 30%, although the DA was in the top three and holds no mayor post there.

Sources: IEC seat calculation detail, 2026 local government elections, one PDF per council at `https://results.elections.org.za/home/LGEPublicReports/1887/Seat%20Calculation%20Detail/<province>/<code>.pdf` (Nelson Mandela Bay's file code is NMA). The exact URLs, print dates and hashes are in the data.

## 2. Pay: upper limits, not actual pay

**Upper limit, not actual pay.** The figures are the most a council may pay each office in a year under the Remuneration of Public Office Bearers Act, 1998 (Act No. 20 of 1998). A council sets actual pay by resolution, within these limits and with the MEC's concurrence, and may pay less. Actual pay is disclosed in each council's audited financial statements; it is not recorded here.

- Notice: Determination of Upper Limits of Salaries, Allowances and Benefits of Different Members of Municipal Councils, Government Notice 8194, Government Gazette No. 55749 of 17 November 2026 (signed 16 November 2026), effective from 1 July 2026 (financial year 2026/27). It replaces Government Notice 7159, Government Gazette 54179 of 20 February 2026. Label: Proven. Cited from the Gazette Finder copy of the full GPW issue (SHA-256 recorded in the data).
- What the figure covers: Annual total remuneration package as the notice defines it (item 1): basic salary, motor vehicle allowance, housing allowance and the municipality's contributions under item 13. Allowances outside the package (for example cell phone and data, items 11 and 12) are not included.
- Grade: The notice sets limits for grades 1 to 6. A council's grade follows from points for its total municipal income and its 2022 Census population (items 2 to 4). Each metro's grade is not established in this change; the figures below are the grade 6 limits, the highest in the notice, and apply only to a council that is grade 6.
- Ward and PR councillors: The notice sets limits by office and grade. It does not distinguish ward councillors from proportional representation councillors, so a ward and a PR councillor in the same office on the same council share the same upper limit.

Grade 6 upper limits, annual total remuneration package:

| Office (notice column) | Full-time | Part-time |
|---|---|---|
| Executive mayor or mayor | R1 716 041 | R961 905 |
| Speaker, deputy executive mayor or deputy mayor | R1 385 901 | R813 731 |
| Member of the executive committee or mayoral committee, whip or chairperson of a subcouncil | R1 305 503 | R728 301 |
| Chairperson of an oversight committee | R1 267 207 | R706 936 |
| Other part-time members | Not set (see note) | R642 666 |

Note on ordinary councillors: The notice defines a full-time councillor as one elected or appointed to an office designated full-time under section 18(4) of the Structures Act, so it sets no full-time limit for an ordinary councillor.

## 3. Delivery measures

A small, measurable set. Audit outcomes and expenditure balances are from the Auditor-General's MFMA 2024-25 consolidated report (tabled 24 June 2026), one municipality page per metro (Proven). The outcome is for the municipality's separate financial statements. The municipality pages are JavaScript pages, so the page fetches logged in the manifest are small shells that do not contain the figures. The provenance for the figures is the site's public data feed, `https://mfma-2025.agsa.co.za/api/municipalities/<slug>`, logged in `data/raw/manifest.jsonl` with its URL, fetch time, SHA-256 and size for each of the eight metros. The citation link stays the human page URL. For Johannesburg, IOL reports the Auditor-General's report as saying the consolidated statements of the City and its entities received an unqualified opinion.

Unauthorised / irregular / fruitless and wasteful expenditure are the closing balances the Auditor-General's page shows: amounts built up over years and not yet dealt with, not spending in one year. Exact rand values are in the data.

Council activity is taken from `coalitions.json`: the date the executive mayor was elected and the number of CoalitionWatch events logged since 4 November 2026 (a snapshot as at that file's date, 8 December 2026). It counts what CoalitionWatch has recorded, not every council sitting.

| Metro | Audit 2024-25 | Unauthorised / irregular / F&W (closing) | Capital budget spent | Mayor elected; events logged | 100-day plan | Interests register |
|---|---|---|---|---|---|---|
| JHB | Qualified (regressed) | R350.2 m / R7.40 bn / R112.6 m | Not established | 2026-11-27; 7 | Announced 7 Dec (Established); document not found | Unknown |
| TSH | Qualified (unchanged) | R3.44 bn / R18.01 bn / R1.39 bn | Not established | 2026-11-26; 4 | Promised (Politicsweb, 26 Nov); not published | Unknown |
| EKU | Qualified (regressed) | R397.1 m / R1.08 bn / R68.8 m | Not established | 2026-11-27; 6 | Not established | Unknown |
| CPT | Unqualified with findings (regressed) | R0 / R40.1 m / R0 | Not established | 2026-11-19; 1 | Not established | Unknown |
| ETH | Unqualified with findings (unchanged) | R0 / R3.25 bn / R81.5 m | Not established | 2026-11-27; 3 | Not established | Unknown |
| NMB | Qualified (unchanged) | R3.10 bn / R24.28 bn / R710.0 m | Not established | 2026-11-27; 1 | Not established | Unknown |
| BUF | Qualified (unchanged) | R646.8 m / R11.63 bn / R6.6 m | Not established | 2026-11-24; 1 | Not established | Unknown |
| MAN | Qualified (unchanged) | R8.93 bn / R3.66 bn / R283.8 m | Not established | 2026-11-27; 1 | Not established | Unknown |

## 4. Declared interests: the rule only

Item 8 (Declaration of interests) of the Code of Conduct for Councillors, Schedule 7 to the Local Government: Municipal Structures Act, 1998, added by Act No. 3 of 2021 with effect from 1 November 2021.

Within 60 days of election or appointment, a councillor must declare in writing to the municipal manager the financial interests listed in item 8(1), such as shares, directorships, partnerships, trusts, other business interests, employment and remuneration, property interests, pensions, and subsidies, grants and sponsorships. Changes must be declared every year, and gifts above a prescribed amount must also be declared. The council decides which declared interests are made public (item 8(4)).

The brief refers to the Municipal Systems Act code. The City of Cape Town's copy of the Code states that it now sits in Schedule 7 to the Municipal Structures Act. Label: Proven (City of Cape Town's copy of the Code).

For each metro the scorecard records only whether a public register of councillors' financial interests for the 2026-2031 council was found, with a link if it is public. None was found at this check, so all eight are Unknown.

This scorecard records only the rule and whether each metro publishes a register. It does not extract or record any councillor's declared interests. It never records addresses, ID numbers, personal contacts, or private family or health details. The gate fails extra keys in a metro's register entry and any contact detail or private wording anywhere in the file.

## What is not measured yet

- Each metro's remuneration grade (needs each council's audited income and the notice's points table). The pay table shows grade 6, the highest.
- Actual councillor pay (from audited financial statements).
- Capital budget spent (National Treasury Municipal Money data); Not established for all eight.
- Council sittings and resolutions beyond what CoalitionWatch logs.
- 100-day plans other than Johannesburg's announcement; Tshwane's is promised.
- Public registers of councillors' interests for the new term (Unknown for all eight).
- The DA's national or PR-ballot-only share; only the seat-calculation share is used.

## How to update

1. Fetch each new source with `uv run pwatch fetch-source <url>` so that `retrieved_at` is logged.
2. Edit `data/coalitions/scorecard.json`. If `coalitions.json` changes a mayor, update `executive_mayor` here; the gate fails until they match. If a daily sweep adds an event to `coalitions.json`, the scorecard's `events_logged` count can stay as it is: `pwatch dq` reports the difference as a warning, not a failure, so the sweep does not have to touch `scorecard.json`. Refresh the count when convenient.
3. Run `uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, then build and check the site.
