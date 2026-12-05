# CHG-PW-029 — Next data sources for PoliticianWatch SA: MP interests, party funding, Public Protector findings and the membership roll

**Status:** DRAFT (RFC only). Branch `rfc/CHG-PW-029-next-sources`. Draft pull request open for review. Not merged. Merge needs two plain PASS verdicts on the same head and the owner's GO. Where a source can expose a private person, the POPIA reviewer must also pass it.
**Environment:** DEV. Documentation only: this RFC file and one STATUS row. It adds no host, dataset, pin, collector or code, and it changes no built page, workflow, robots file, CNAME or setting. It does not point at a production host, database, mailbox or DNS.
**Pre-change SHA (rollback base):** `3e25a0c5cd3e568810f0beba527091e2df276317` (`origin/main` when this RFC started, 5 Dec 2026 (Africa/Johannesburg)).
**Date:** 5 Dec 2026 (Africa/Johannesburg)
**Repo:** https://github.com/GrokForum/politicianwatch-sa (PUBLIC).
**Owner ask:** owner GO `t1077u`, 5 Dec 2026, relayed by the orchestrator: draft the next data-source RFC for this portal. Standing mandate (2 Dec 2026): the portals keep growing, with new public sources and a complete record, until they cannot grow further.
**Numbering:** `CHG-PW-029` is the next free id on `origin/main` at the pre-change SHA. It is provisional if another open pull request takes the same id first.
**Builds on:** CHG-PW-024 (`itil/changes/CHG-PW-024-source-expansion-rfc.md`, `docs/source-register.md` and `data/sources/source-register.json`), which registers IEC results, the Gazette, the City of Johannesburg and the five approved official sources, and holds ElectionSePush and SAFLII to link-only or manual use. This RFC adds new sources and does not change those rows or the register schema. It keeps the repository's six fact labels (`AGENTS.md`). The RFC lives in `itil/changes/` because that is this repository's change-record folder.

Rollback is git: close the pull request, or check out the pre-change SHA. Nothing live changes.

## Goal

Move PoliticianWatch from "who holds an office" toward "what is publicly on record about the person in that public role", using only official publications: declared interests, party funding, Public Protector findings, and the membership roll that makes the record checkable as complete. All four stay inside the public role; none touches a private person's life.

## What changes, what stays

- **Changes:** `itil/changes/CHG-PW-029-next-sources-rfc.md` (this file) and one row in `STATUS.md`.
- **Stays:** every build input, host list, pin, schema, workflow, licence file, `robots.txt` (Disallow all), `noindex`, DRAFT markers and the live site. No source below is wired by this RFC.
- **Gates unchanged:** a new host, dataset or pin each needs a dedicated reviewed change and a named owner GO (it-project: no change without a name).

## How to read the cards

Probe method for every card: HTTPS with TLS verification on, one request per URL, an identifying User-Agent (project name, site URL, privacy contact), `robots.txt` read for the host before any further request, no login, no paywall bypass, no header spoofing. Checked 5 Dec 2026, Africa/Johannesburg. Nothing was downloaded into this repository.

Status vocabulary: `Proposed` (checked as far as the card says, nothing wired); `Blocked / needs access fix` (reachable only with a TLS or WAF problem; verified TLS is never relaxed and no scripted-access block is bypassed); `Unverified` (could not be reached from this network on the probe date; the card says what Phase 0 must do). A card never states a licence it did not read: where terms still have to be quoted, the card says so.

## Summary of proposals

| ID | Source | Adds | Access | Effort | Risk |
|---|---|---|---|---|---|
| PW-N1 | Parliament of South Africa, Registers of Members' Interests | Declared financial interests of every MP, 2009 to June 2026 | PDF | L | Medium to high |
| PW-N2 | IEC, Political party funding declarations (quarterly published reports) | Party income and donor disclosures, quarterly, financial years 2021/22 to 2026/27 | PDF, Excel (selector) | L | High until the masking gate exists: one unmasked donor row is a POPIA breach |
| PW-N3 | Public Protector South Africa, investigation reports | Findings and remedial action against named public bodies and office-bearers | PDF (unverified) | M | Unverified and medium: findings can be reviewed or set aside by a court, so each row records the report date and any court status, or says `not checked` |
| PW-N4 | Parliament, National Assembly and NCOP membership lists (the universe) | The official roll that makes the completeness check possible | HTML | S | Low |

## Source cards

#### PW-N1 — Parliament of South Africa, Registers of Members' Interests

| Field | Value |
|---|---|
| URL | https://www.parliament.gov.za/register-members-Interests (HTTP 200). Latest file: https://www.parliament.gov.za/storage/app/media/Register%20of%20Members%20Interests/Register_of_members_interests_june_2026_v2.pdf (HTTP 200, 6,379,268 bytes, 746 pages, PDF created 11 Aug 2026). The page links 19 files covering 18 years, 2009 to 2026 (2017 is linked twice; the 2024 file is dated October, the 2025 and 2026 files June) |
| What it adds | An official, annual, structured record of what MPs declare, under the headings: shares, outside employment, directorships and partnerships, consultancies, sponsorships, gifts and hospitality, benefits and loans, travel, land and property, pensions, rented property, trusts. It is the missing accountability layer beside PMG attendance and the Treasury data already approved. The June 2026 table of contents lists 16 party sections and 446 member entries, text-extractable with `pdftotext`. |
| Licence / terms of reuse | T-OFF. Parliament publishes the register on its own site; the site footer links Terms of Use and Disclaimer pages, which were not retrievable as text in this round and must be quoted in Phase 0. Until then cite and link; no register page is relicensed by this repository. |
| Access method | Direct PDF download, one file per year; extract text with a pinned PDF tool, as the project already does for other PDFs. No API. |
| robots.txt and terms checked (5 Dec 2026) | `www.parliament.gov.za/robots.txt` HTTP 200, `User-agent: *`, Disallow only `/searchresults` and `/searchresults*`; the register and `/storage/` paths are allowed. Parliament is already a tier-1 approved source (20 Nov 2026), so no new host. |
| Refresh cadence | Annual (a June edition; the 2024 edition was published in October after the election). Check weekly Monday; a new file name triggers review. |
| POPIA exposure | Public office-bearers in their public role: PASS-eligible, with limits. The register includes property by area (the June 2026 file shows entries such as a residential house with a town and a size). Masking plan: publish only, per member and per heading, `declared` or `nothing to disclose`, a count of entries, and company names for shares and directorships (juristic entities as indicators, never as findings). Do not publish property area below province, sponsors who are private persons, relatives, or any identifier. No spouse or family data enters the repository. POPIA reviewer's review required before any publication. |
| Effort | L (746-page PDF; layout drift between years; typed checks per party). |
| Risk | Medium to high. Declarations are self-reported and unverified (label `Alleged`/as declared, never `Proven`). Format changes by year. Reputational risk: a declaration is not wrongdoing; the page must say so. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

#### PW-N2 — IEC, Political party funding declarations (quarterly published reports)

| Field | Value |
|---|---|
| URL | https://results.elections.org.za/home/downloads/party-funding-reports (HTTP 200). The page offers financial years 2021/2022 to 2026/2027 and reports in PDF and Excel; context page: https://www.elections.org.za/Party-Funding |
| What it adds | The statutory record of donations to registered parties above the disclosure threshold, published by the IEC. It explains who funds the parties whose councillors and MPs PoliticianWatch profiles. It also supports the CoalitionWatch work with a funding view per party. |
| Licence / terms of reuse | T-OFF. The portal footer links Copyright and Disclaimer pages; text not read in this round, to quote in Phase 0. Until then cite and link, aggregates only. |
| Access method | Financial year and quarter selector on the page, then PDF or Excel downloads. The selector shows `NO QUARTERS FOUND` until a year is chosen, so exact file URLs are `to verify` in Phase 0. Manual drop if the selector is not stable. No scraping around it. |
| robots.txt and terms checked (5 Dec 2026) | `results.elections.org.za/robots.txt` HTTP 200, `User-agent: *` not disallowed; Disallow `/` applies only to named AI crawlers (Amazonbot, Applebot-Extended, Bytespider and others). We use our own identifying agent and never an AI-crawler name. |
| Refresh cadence | Quarterly. Check weekly in the weeks after each quarter end. |
| POPIA exposure | High. Donors can be natural persons. Masking plan: publish party names, juristic donors by name where the report names them, and for natural-person donors only a count and a value band per party and quarter. No natural-person donor name, ID or address is stored in the repository, in the data file or in a log. POPIA reviewer's review is a fail-closed merge condition before Phase 2. |
| Effort | L (two formats, six financial years, quarterly files). |
| Risk | High until the masking gate exists: one unmasked donor row is a POPIA breach. The test must fail the build on any natural-person donor name. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

#### PW-N3 — Public Protector South Africa, investigation reports

| Field | Value |
|---|---|
| URL | https://www.pprotect.org/ and https://www.pprotect.org/reports (HTTP 200, a 1,042 byte page shell) |
| What it adds | Official findings about maladministration by organs of state (and, in Executive Ethics Code matters, by executive members), with remedial action and dates. Gives profiles an official outcome record that is neither a news item nor an allegation. |
| Licence / terms of reuse | T-OFF; terms not read. The page is a script shell. To quote in Phase 0. |
| Access method | Report PDFs, if stable URLs can be found without driving the script front end. Not verified. |
| robots.txt and terms checked (5 Dec 2026) | `www.pprotect.org/robots.txt` HTTP 200 but not a standard robots file as returned by script (unparseable); read by hand in Phase 0. |
| Refresh cadence | Event driven (report releases). Check weekly. |
| POPIA exposure | Reports name complainants in some cases. Rule: only the organ of state and the office-bearer in the public role; complainants are never named and are removed from any extract; municipal and ministerial findings are cited by report number and date. |
| Effort | M if stable URLs exist; L if not. |
| Risk | Unverified and medium: findings can be reviewed or set aside by a court, so each row records the report date and any court status, or says `not checked`. |
| Status | Unverified (script shell; could not list reports on 5 Dec 2026). Phase 0 confirms file URLs or declines the card |

#### PW-N4 — Parliament, National Assembly and NCOP membership lists (the universe)

| Field | Value |
|---|---|
| URL | https://www.parliament.gov.za/national-assembly (HTTP 200); Parliament's `Our People` members pages for the National Assembly and the NCOP provincial delegations |
| What it adds | An official list of current members, party and house, so PW-N1's 446 June-2026 entries can be reconciled with who actually sits. Without it, a missing declaration cannot be told apart from a missing member. |
| Licence / terms of reuse | T-OFF; same Parliament terms question as PW-N1. |
| Access method | HTML pages; extraction rules to be set in Phase 0. No API found. PMG's `api.pmg.org.za` (already registered) is the fallback for member lists. |
| robots.txt and terms checked (5 Dec 2026) | Same host and robots result as PW-N1: only `/searchresults` disallowed. |
| Refresh cadence | Weekly check; membership changes with resignations and by-elections. |
| POPIA exposure | Names, party, house and province only, in the public role. No photographs, contact details or family. |
| Effort | S to M |
| Risk | Low. A page can lag a swearing-in; each count carries its retrieval date. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

## Completeness check (expected universe and row counts)

Per the 26 Nov 2026 lesson, a source is not done until its output is compared with the expected universe, any shortfall is reported rather than dropped, and every published figure carries a per-source citation. Each phase below must ship these checks as a failing gate, not a note.

| Source | Expected universe | Expected rows or counts | Check that must fail the build |
|---|---|---|---|
| PW-N1 | Every sitting member of the National Assembly (400 seats) and the NCOP (90 seats), against PW-N4 | The June 2026 file lists 16 party sections and 446 member entries, which is below 490 seats. The gap must be explained from Parliament's own roll (vacancies, house coverage, late filers), not assumed | Entry count per party equals the roll count for that party, or each difference is listed by party with a reason; members on the roll with no entry are listed as `no declaration published`, never as `nothing to disclose` |
| PW-N1 (years) | 18 years, 2009 to 2026 (19 linked files; 2017 appears twice) | One file per year; 2024 is the October edition; the two 2017 files must be compared and the difference explained | All linked files are hashed and listed; a missing year is reported |
| PW-N2 | Every party registered with the IEC (IEC party registration statistics), by quarter | 6 financial years of quarters (2021/22 to 2026/27; the current year is partial) | Each registered party has a row per published quarter, or `no report published`; totals recomputed from line items must match the report's own total |
| PW-N3 | Every report on the Public Protector's published list | Count of listed reports against files fetched | Count printed; a listed report that cannot be fetched stays on the list as `not fetched` |
| PW-N4 | NA and NCOP seats | 400 and 90 seats, less vacancies the roll states | Seat counts match the constitution and the roll's vacancy note, with the retrieval date |

Across the RFC: every row cites the exact file and page; a declared interest is labelled as declared, never `Proven`.

## POPIA

PW-N1, PW-N2 and PW-N3 can reach private people (property areas, private donors, complainants). The masking plans on each card are binding: category-level facts, juristic names only, natural-person donors reduced to counts and bands, no property area below province, no complainant names, no family. **POPIA verdict for this RFC text: PASS (no personal information in the file).** The POPIA reviewer's review is required for this pull request and again for each implementing phase before publication.

## Considered, not proposed

- **State Capture Commission reports and similar findings naming individuals**: deferred; they name private people and need their own privacy design and POPIA review before any proposal.
- **SAFLII and court judgments**: remain manual lookup only (existing register).
- **ElectionSePush**: remains link only.
- **Social-media accounts of politicians**: not a record source here; CoalitionWatch rules apply.

## Phases (each a separate reviewed pull request and a separate named owner GO)

| Phase | Content | New hosts or pins? |
|---|---|---|
| 0 | Quote the Parliament and IEC terms; read the Public Protector robots by hand and confirm report URLs; The POPIA reviewer reviews the masking plans; approve or decline each card | None |
| 1 | PW-N4 roll and a count gate (no publication) | None: Parliament already approved |
| 2 | PW-N1 for the latest year (June 2026) with the category-level masking and the reconciliation gate; POPIA review first | Pin the PDF by size and SHA-256 |
| 3 | PW-N1 earlier years, then PW-N2 with the donor-masking gate | `results.elections.org.za`, `www.elections.org.za` |
| 4 | PW-N3 only if Phase 0 finds stable URLs | `www.pprotect.org` |

## Success (for this RFC)

- Every card has a URL, terms line, access method, robots and terms result, cadence, POPIA line, effort and risk.
- Every figure and date quoted here was read from the named source on the probe date, or is marked `to verify`.
- Reviewers can reproduce each probe with one request per URL.
- The completeness section names a universe and a count for every proposed source.
- No file other than this RFC and one STATUS row changes.

## Open questions for the owner

1. Approve or decline each of PW-N1 to PW-N4 and the order (proposed: PW-N4, PW-N1, PW-N2, PW-N3).
2. PW-N1: publish category-level facts and company names only, as proposed, or also the declared values of gifts and sponsorships?
3. PW-N2: confirm natural-person donors are never named, only counted and banded.
4. Should the 446 versus 490 gap be published as a finding on the method page once explained?

## Seen, not touched

- The June 2026 register shows at least one entry that gives a property by town and size. This is why PW-N1 has a masking rule.
- The register file name for 2024 is dated October, so the cadence is annual but not fixed to June.
- `www.pprotect.org/robots.txt` returned HTTP 200 with content a standard parser could not read; not interpreted.

## Approval

This RFC grants no push of code, merge, deploy or ingest. The owner's GO of 5 Dec 2026 covers drafting only.

| Role | Name | Head approved | Date | Result |
|---|---|---|---|---|
| Author | author bot | | | |
| Reviewer A | reviewer | | | |
| Reviewer B | reviewer | | | |
| POPIA reviewer | reviewer | | | |
| Change authority | Owner | | | |
