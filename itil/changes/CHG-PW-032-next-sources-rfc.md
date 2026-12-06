# CHG-PW-032 — Next data sources for PoliticianWatch SA: MP interests with declared values, party funding, Public Protector findings and the membership roll

**Status:** DRAFT (RFC only). Branch `rfc/CHG-PW-029-next-sources`. Draft pull request open for review. Not merged. Merge needs two plain PASS verdicts on the same head and the owner's GO. Where a source can expose a private person, the POPIA reviewer must also pass it.
**Environment:** DEV. Documentation only: this RFC file and one STATUS row. It adds no host, dataset, pin, collector or code, and it changes no built page, workflow, robots file, CNAME or setting. It does not point at a production host, database, mailbox or DNS.
**Pre-change SHA (rollback base):** `edecbdd0a5f2a26afbb01bd82d17d3c9ff8c8e2d` (`origin/main` when this revision was merged forward, 6 Dec 2026, Africa/Johannesburg).
**Date:** 5 Dec 2026 (Africa/Johannesburg)
**Repo:** https://github.com/GrokForum/politicianwatch-sa (PUBLIC).
**Owner ask:** owner GO `t1077u`, 5 Dec 2026, relayed by the orchestrator: draft the next data-source RFC for this portal. Standing mandate (2 Dec 2026): the portals keep growing, with new public sources and a complete record, until they cannot grow further. Owner decisions `t1119u`, 6 Dec 2026 (03:51, Africa/Johannesburg), applied in this revision: use the best source order; flag and mask UNODC data if its terms require permission; mark on the site why a source is not bot-available; show refusals; this is not a manual-intervention exercise.
**Numbering:** `CHG-PW-032` is the next free id on `origin/main` (029 and 030 are taken by merged changes; an open pull request already uses `CHG-PW-031`). This draft was first opened as `CHG-PW-029`, then as `CHG-PW-031`; it is renumbered here and the branch name keeps the first number. It is provisional if another open pull request takes `CHG-PW-032` first.
**Builds on:** CHG-PW-024 (`itil/changes/CHG-PW-024-source-expansion-rfc.md`, `docs/source-register.md` and `data/sources/source-register.json`), which registers IEC results, the Gazette, the City of Johannesburg and the five approved official sources, and holds ElectionSePush and SAFLII to link-only or manual use. This RFC adds new sources and does not change those rows or the register schema. It keeps the repository's six fact labels (`AGENTS.md`). The RFC lives in `itil/changes/` because that is this repository's change-record folder.

Rollback is git: close the pull request, or check out the pre-change SHA. Nothing live changes.

## Goal

Move PoliticianWatch from "who holds an office" toward "what is publicly on record about the person in that public role", using only official publications: declared interests, party funding, Public Protector findings, and the membership roll that makes the record checkable as complete. All four stay inside the public role; none touches a private person's life.

## Scope rule: bots only, no manual steps

This is not a manual-intervention exercise. A source is in scope only if a bot can reach it publicly, with verified TLS, inside `robots.txt` and the published terms. This RFC proposes **no** data-sharing request, permission email, clean-copy request, manual export, manual drop, manual lookup or hand-typed value in the published data for any source (typed expected-value files named in this RFC are test fixtures only: the bot extracts the values and the fixture is compared with that extraction; no person types a published value). Where a bot cannot reach a source, the RFC does not try to fix that: it records the reason, shows it on the DRAFT site, and re-checks it on every run. Verified TLS is never relaxed, and no refusal, challenge or block is bypassed.

## Source order and why

The order is chosen by five tests, applied in this sequence: (1) a bot can reach the source today with verified TLS and inside `robots.txt`; (2) the publisher is official or an established research body; (3) the format is machine-readable (API or Excel or CSV before PDF before HTML); (4) it closes a stated completeness gap for this portal; (5) it carries the least personal-information exposure. A source that fails test 1 is placed last and is shown on the site as not bot-available; it is not worked around.

| Rank | ID | Why it is here |
|---|---|---|
| 1 | PW-N4 | Official, reachable HTML; the universe that makes every other PW count checkable; names only in the public role. |
| 2 | PW-N1 | Official, reachable PDFs for 18 years; the main accountability layer; values shown with a masking plan. |
| 3 | PW-N2 | Official, but its file list sits behind a script selector (`no_file_links` where it applies) and donors can be natural persons, the highest exposure. |
| 4 | PW-N3 | Fails the bot-access test today (script shell); shown as not bot-available. |

## Bot-access notices on the DRAFT site

Each URL that this RFC uses gets a `bot_access` record in the portal's source register, rewritten on every scheduled run by the bot itself: `source_id`, `url`, `state`, `http_status` (or `null`), `detail`, `checked_at` (ISO 8601 with the +02:00 offset). A source may have more than one URL and more than one state: for Stats SA, the PDF release file is `reachable` and the HTML pages are `refused`, and those are separate records. `state` is one of `reachable`, `refused` (an HTTP 4xx or a script challenge), `tls_failed` (verified TLS could not be established), `server_error` (an HTTP 5xx), `robots_disallowed` (the host's `robots.txt` returns a 5xx, or a redirect that ends in a 5xx, and is treated as a full disallow under RFC 9309), `no_file_links` (page reachable, but it exposes no file link to a script) or `terms_restricted` (terms require permission). The DRAFT site renders a `Source availability` panel from these records. Notice and refusal texts on that panel are written by the bot from the current records on each run; they are not shipped as fixed copy in this RFC. The probe results quoted here were taken from one network on the dates given; a later run, or a run from another network, may differ, and the site shows the latest record. Any state other than `reachable` renders a visible note with the status code or failure, the date checked and the reason, and the data that URL would have supplied is shown as `not available to the bot`, never as zero. Failing gate: the build fails if a URL used by a proposed source has no `bot_access` record dated within 7 days, if a note is missing for a non-reachable URL, or if any published figure traces to a URL whose state is not `reachable`. A refused HTML page on the same host does not fail a figure taken from a reachable file at a different URL. A change of state is recorded automatically; going from `refused` to `reachable` does not connect the source, which still needs its own reviewed change.

| Source | State | Checked | Note shown on the DRAFT site |
|---|---|---|---|
| Public Protector reports (PW-N3) | `no_file_links` | 5 Dec 2026, re-checked each run | The Public Protector's reports page was reachable but is a script shell that exposes no report link to a bot, so no Public Protector finding is shown. |
| IEC party funding files (PW-N2) | `no_file_links` where it applies | set per run | The IEC party-funding page was reachable, but the file list for this quarter is produced by a script and is not exposed to a bot, so no figure for this quarter is shown. |

## What changes, what stays

- **Changes:** `itil/changes/CHG-PW-032-next-sources-rfc.md` (this file) and one row in `STATUS.md`.
- **Stays:** every build input, host list, pin, schema, workflow, licence file, `robots.txt` (Disallow all), `noindex`, DRAFT markers and the live site. No source below is wired by this RFC.
- **Gates unchanged:** a new host, dataset or pin each needs a dedicated reviewed change and a named owner GO (it-project: no change without a name).

## How to read the cards

Probe method for every card: HTTPS with TLS verification on, one request per URL, an identifying User-Agent (project name, site URL, privacy contact), `robots.txt` read for the host before any further request, no login, no paywall bypass, no header spoofing. Checked 5 Dec 2026, Africa/Johannesburg; the bot-access states in the notices table and every refusal were re-checked on 6 Dec 2026 (Africa/Johannesburg). All probes in this RFC were made from one network. Nothing was downloaded into this repository.

Status vocabulary: `Proposed` (reachable by a bot; nothing wired); `Not bot-available` (a bot cannot reach it today: the card gives the exact state and the site shows it; the card is kept only so the gap is visible, and no step is proposed to get past it); `Terms-restricted` (reachable, but its terms require permission, so data stays masked). A card never states a licence it did not read: where a terms page was not readable, the card says so and the bot fetches and stores the terms text itself in Phase 1 (URL, date, hash).

## Summary of proposals

| ID | Source | Adds | Access | Effort | Risk |
|---|---|---|---|---|---|
| PW-N1 | Parliament of South Africa, Registers of Members' Interests | Declared financial interests of every MP, 2009 to June 2026 | PDF (values shown) | L | Medium to high |
| PW-N2 | IEC, Political party funding declarations (quarterly published reports) | Party income and donor disclosures, quarterly, financial years 2021/22 to 2026/27 | PDF, Excel (selector) | L | High until the masking gate exists: one unmasked donor row is a POPIA breach |
| PW-N3 | Public Protector South Africa, investigation reports | Findings and remedial action against named public bodies and office-bearers | Not bot-available | M | Medium when available: findings can be reviewed or set aside by a court, so each row records the report date and any court status, or says `not checked` |
| PW-N4 | Parliament, National Assembly and NCOP membership lists (the universe) | The official roll that makes the completeness check possible | HTML | S | Low |

## Source cards

#### PW-N1 — Parliament of South Africa, Registers of Members' Interests

| Field | Value |
|---|---|
| URL | https://www.parliament.gov.za/register-members-Interests (HTTP 200). Latest file: https://www.parliament.gov.za/storage/app/media/Register%20of%20Members%20Interests/Register_of_members_interests_june_2026_v2.pdf (HTTP 200, 6,379,268 bytes, 746 pages, PDF created 11 Aug 2026). The page links 19 files covering 18 years, 2009 to 2026 (2017 is linked twice; the 2024 file is dated October, the 2025 and 2026 files June) |
| What it adds | An official, annual, structured record of what MPs declare, under the headings: shares, outside employment, directorships and partnerships, consultancies, sponsorships, gifts and hospitality, benefits and loans, travel, land and property, pensions, rented property, trusts. It is the missing accountability layer beside PMG attendance and the Treasury data already approved. The June 2026 table of contents lists 18 party sections and 448 member entries (448 distinct names), text-extractable with `pdftotext`. The first draft of this RFC said 16 sections and 446 entries; that was a counting error and is corrected here from the file's table of contents (read 6 Dec 2026). The site shows the declared values (see POPIA exposure) and explains the 448 versus 490 gap in the section below. |
| Licence / terms of reuse | T-OFF. Parliament publishes the register on its own site; the site footer links Terms of Use and Disclaimer pages, which were not retrievable as text in this round and are fetched by the bot in Phase 0. Until stored: cite and link; no register page is relicensed by this repository. |
| Access method | Direct PDF download, one file per year; extract text with a pinned PDF tool, as the project already does for other PDFs. No API. |
| robots.txt and terms checked (5 Dec 2026) | `www.parliament.gov.za/robots.txt` HTTP 200, `User-agent: *`, Disallow only `/searchresults` and `/searchresults*`; the register and `/storage/` paths are allowed. Parliament is already a tier-1 approved source (20 Nov 2026), so no new host. |
| Bot access on the DRAFT site (6 Dec 2026) | `reachable`: HTTP 200, TLS verified, `robots.txt` allows the path (checked 5 Dec 2026; the bot re-checks on every run and rewrites the record). The register PDF returned HTTP 200 (checked 6 Dec 2026). |
| Refresh cadence | Annual (a June edition; the 2024 edition was published in October after the election). Check weekly Monday; a new file name triggers review. |
| POPIA exposure | Public office-bearers in their public role: PASS-eligible, with limits. **Values are shown** (owner decision, 6 Dec 2026): per member and per heading, the declared entries as published, including the declared value, amount or nominal value where the register gives one (shares, gifts and hospitality, sponsorships, benefits and loans, travel, pensions), with the register page. What stays masked, because it identifies someone other than the office-bearer, in every published field including free-text and description fields: spouse, partner and child entries (the whole entry is dropped, not only the name); the name of a private person who is the other party to an entry, including a gift-giver, co-director, partner in a partnership, sponsor, lender, donor or trust beneficiary, shown as `private person (name withheld)`; property below province, including farm name, erf or stand number, suburb, town, street and size; and any ID, account or natural-person registration number. The existing one-person-business rule applies to outside employment, directorships and consultancies: a sole trader or one-person business is not published by a natural-person name. Company, organisation and state-body names stay visible. These masks are failing build tests, not only prose: the build fails if a published extract contains a spouse, partner or child entry; a private third-party name in any of the categories above; property below province, including farm, erf, stand, suburb, town, street or size; an ID, account or natural-person registration number; or the same leak in a free-text or description field. This masking is a POPIA control that qualifies `show values`, and the POPIA reviewer must pass it before any publication. |
| Effort | L (746-page PDF; layout drift between years; typed checks per party). |
| Risk | Medium to high. Declarations are self-reported and unverified (label `Alleged`/as declared, never `Proven`). Format changes by year. Reputational risk: a declaration is not wrongdoing; the page must say so. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

#### PW-N2 — IEC, Political party funding declarations (quarterly published reports)

| Field | Value |
|---|---|
| URL | https://results.elections.org.za/home/downloads/party-funding-reports (HTTP 200). The page offers financial years 2021/2022 to 2026/2027 and reports in PDF and Excel; context page: https://www.elections.org.za/Party-Funding |
| What it adds | The statutory record of donations to registered parties above the disclosure threshold, published by the IEC. It explains who funds the parties whose councillors and MPs PoliticianWatch profiles. It also supports the CoalitionWatch work with a funding view per party. |
| Licence / terms of reuse | T-OFF. The portal footer links Copyright and Disclaimer pages; text not read in this round, fetched by the bot in Phase 0. Until then cite and link, aggregates only. |
| Access method | Financial year and quarter selector on the page, then PDF or Excel downloads. Exact file URLs are not recorded here; the bot lists them in Phase 3 only if the page exposes them to a plain GET. Nothing is driven through the script selector. |
| robots.txt and terms checked (5 Dec 2026) | `results.elections.org.za/robots.txt` HTTP 200, `User-agent: *` not disallowed; Disallow `/` applies only to named AI crawlers (Amazonbot, Applebot-Extended, Bytespider and others). We use our own identifying agent and never an AI-crawler name. |
| Bot access on the DRAFT site (6 Dec 2026) | `no_file_links` where it applies: the page is `reachable` (HTTP 200) but its quarter list is produced by a script selector (`NO QUARTERS FOUND` until a year is chosen), so the bot lists files only if the markup exposes them to a plain GET. Where it does not, the site shows the notice and no funding figure from that quarter. |
| Refresh cadence | Quarterly. Check weekly in the weeks after each quarter end. |
| POPIA exposure | High. Donors can be natural persons. Masking plan: publish party names, juristic donors by name where the report names them, and for natural-person donors only a count and a value band per party and quarter. Natural-person donors are never named. No natural-person donor name, ID or address is stored in the repository, in the data file or in a log. The implementing phase classifies juristic versus natural persons without retaining the natural-person name after the classification. The test must fail the build on any natural-person donor name. POPIA reviewer's review is a fail-closed merge condition before Phase 3. |
| Effort | L (two formats, six financial years, quarterly files). |
| Risk | High until the masking gate exists: one unmasked donor row is a POPIA breach. The test must fail the build on any natural-person donor name. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

#### PW-N3 — Public Protector South Africa, investigation reports

| Field | Value |
|---|---|
| URL | https://www.pprotect.org/ and https://www.pprotect.org/reports (HTTP 200, a 1,042 byte page shell) |
| What it adds | Official findings about maladministration by organs of state (and, in Executive Ethics Code matters, by executive members), with remedial action and dates. Gives profiles an official outcome record that is neither a news item nor an allegation. |
| Licence / terms of reuse | T-OFF; terms not read. The page is a script shell and returns no terms text to a bot. |
| Access method | Report PDFs, only if stable links are exposed to a plain GET. The page returned a 1,042-byte shell with none on the probe date, so the card is not bot-available today and no step is proposed to get past that. |
| robots.txt and terms checked (5 Dec 2026) | `www.pprotect.org/robots.txt` HTTP 200 but not a standard robots file as returned by script (unparseable); not interpreted, and the bot makes no request beyond the public reports page. |
| Bot access on the DRAFT site (6 Dec 2026) | `no_file_links`: `www.pprotect.org/reports` is `reachable` (HTTP 200) but is a 1,042-byte script shell that exposes no report link (checked 5 Dec 2026, re-checked each run). Shown on the site. |
| Refresh cadence | Event driven (report releases). Check weekly. |
| POPIA exposure | Reports name complainants in some cases. Rule: only the organ of state and the office-bearer in the public role; complainants are never named and are removed from any extract; municipal and ministerial findings are cited by report number and date. |
| Effort | M if stable URLs exist; L if not. |
| Risk | Medium when available: findings can be reviewed or set aside by a court, so each row records the report date and any court status, or says `not checked`. |
| Status | Not bot-available today (`no_file_links`): shown on the site and re-checked on every run |

#### PW-N4 — Parliament, National Assembly and NCOP membership lists (the universe)

| Field | Value |
|---|---|
| URL | https://www.parliament.gov.za/national-assembly (HTTP 200); Parliament's `Our People` members pages for the National Assembly and the NCOP provincial delegations |
| What it adds | An official list of current members, party and house, so PW-N1's 448 June-2026 entries can be reconciled with who actually sits. Without it, a missing declaration cannot be told apart from a missing member. The National Assembly page also states the seat totals used below (400 seats, by party). |
| Licence / terms of reuse | T-OFF; same Parliament terms question as PW-N1. |
| Access method | HTML pages read with a plain GET. The NCOP provincial delegations page (https://www.parliament.gov.za/group-details?chamber=3) returned HTTP 200 and `robots.txt` allows it (checked 6 Dec 2026). No API found. PMG's `api.pmg.org.za` (already registered) is the fallback for member lists. |
| robots.txt and terms checked (5 Dec 2026) | Same host and robots result as PW-N1: only `/searchresults` disallowed. |
| Bot access on the DRAFT site (6 Dec 2026) | `reachable`: HTTP 200, TLS verified, `robots.txt` allows the path (checked 5 Dec 2026; the bot re-checks on every run and rewrites the record). The National Assembly page and the NCOP delegations page returned HTTP 200 on 6 Dec 2026. |
| Refresh cadence | Weekly check; membership changes with resignations and by-elections. |
| POPIA exposure | Names, party, house and province only, in the public role. No photographs, contact details or family. |
| Effort | S to M |
| Risk | Low. A page can lag a swearing-in; each count carries its retrieval date. |
| Status | Proposed (RFC only; not ingested; needs source-reviewer approval and an owner GO per phase) |

## Completeness check (expected universe and row counts)

Per the 26 Nov 2026 lesson, a source is not done until its output is compared with the expected universe, any shortfall is reported rather than dropped, and every published figure carries a per-source citation. Each phase below must ship these checks as a failing gate, not a note.

| Source | Expected universe | Expected rows or counts | Check that must fail the build |
|---|---|---|---|
| PW-N1 | Every sitting member of the National Assembly (400 seats) and the NCOP (90 seats), against PW-N4 | The June 2026 file lists 18 party sections and 448 distinct member entries. The explanation of 448 versus 490 is in the next section | Per party, entries are compared with the roll count for that party and every difference is printed (see the table below); members on the roll with no entry are listed as `no declaration published`, never as `nothing to disclose`; entries with no roll match are listed as `entry not on current roll` |
| PW-N1 (years) | 18 years, 2009 to 2026 (19 linked files; 2017 appears twice) | One file per year; 2024 is the October edition; the two 2017 files must be compared and the difference explained | All linked files are hashed and listed; a missing year is reported |
| PW-N1 (masking) | Every published extract from the register | No spouse, partner or child entry; no private third-party name (gift-giver, co-director, partner, sponsor, lender, donor or trust beneficiary); no property below province (farm, erf, stand, suburb, town, street or size); no ID, account or natural-person registration number; the same rules in free-text fields; one-person businesses masked | The build fails if any of those values appears in a published extract |
| PW-N2 | Every party registered with the IEC (IEC party registration statistics), by quarter | 6 financial years of quarters (2021/22 to 2026/27; the current year is partial) | Each registered party has a row per published quarter, or `not available to the bot` or `no report published`; totals recomputed from line items must match the report's own total |
| PW-N3 | Every report on the Public Protector's published list | Not countable while the state is `no_file_links` | The site shows `not available to the bot`; a count is printed only when the list is reachable |
| PW-N4 | NA and NCOP seats | 400 and 90 seats, less vacancies the roll states | Seat counts match Parliament's own pages and the roll's vacancy note, with the retrieval date |

Across the RFC: every row cites the exact file and page; a declared interest is labelled as declared, never `Proven`.

### Register of Members' Interests: 448 entries, 490 seats (plain explanation)

Read on 6 Dec 2026 from Parliament's National Assembly page (https://www.parliament.gov.za/national-assembly) and from the June 2026 register PDF's table of contents.

- **490 is a seat count, not a count of people listed.** The National Assembly has 400 members (Parliament's own page). The NCOP has 90 permanent delegates: the Constitution gives each of the nine provinces ten, and the bot confirms the 90 from Parliament's NCOP provincial delegations page in Phase 1. 400 + 90 = 490.
- **448 is the number of member entries in the June 2026 register.** Its table of contents has 18 party sections (ACDP, ActionSA, Al Jama-ah, ANC, ATM, BOSA, DA, EFF, FF Plus, GOOD, IFP, MK, NCC, PA, PAC, RISE, UAT, UDM) and 448 member names, none repeated.
- **They are different units, so they do not subtract to a number of missing declarations.** One is people listed under a party in one edition of a register; the other is seats on a date.
- **The register is not missing a party.** The same 18 parties hold the 400 National Assembly seats on Parliament's "State of the Parties" table.
- **The register lists more people than there are National Assembly seats, in eight parties.** In no party are there fewer entries than National Assembly seats.

| Party | NA seats (Parliament page) | Register entries (June 2026) | Difference |
|---|---|---|---|
| ANC | 159 | 183 | +24 |
| DA | 87 | 98 | +11 |
| MK | 58 | 59 | +1 |
| EFF | 39 | 46 | +7 |
| IFP | 17 | 18 | +1 |
| PA | 9 | 10 | +1 |
| FF Plus | 6 | 8 | +2 |
| ActionSA | 6 | 6 | 0 |
| ACDP | 3 | 3 | 0 |
| UDM | 3 | 4 | +1 |
| RISE | 2 | 2 | 0 |
| BOSA | 2 | 2 | 0 |
| ATM | 2 | 2 | 0 |
| Al Jama-ah | 2 | 2 | 0 |
| NCC | 2 | 2 | 0 |
| PAC | 1 | 1 | 0 |
| UAT | 1 | 1 | 0 |
| GOOD | 1 | 1 | 0 |
| **Total** | **400** | **448** | **+48** |

- **What the sources do not say.** The extracted register text carries no house label, and no mention of the NCOP was found in it, so the file alone does not show whether the 48 extra entries are NCOP delegates, members who held a seat during the year and were replaced, or both. This RFC states no cause. Phase 1 reconciles the register with the roll for both houses by name inside the pipeline and publishes only name-free counts per party: on the roll with an entry, on the roll with no entry, and entry with no match on the current roll.

## POPIA

PW-N1, PW-N2 and PW-N3 can reach private people (property areas, private donors, complainants). The masking plans and failing gates on each card are binding, including spouse, partner and child entries, private gift-givers and co-directors, farm, erf and street-level property, free-text fields, and one-person businesses. Natural-person donors on PW-N2 are counted and banded, never named, and never stored in the repository, a data file or a log. **POPIA verdict for this RFC text: PASS (no personal information in the file).** The POPIA reviewer's review is required for this pull request and again for each implementing phase before publication.
 New pages built from these sources inherit the existing site-wide POPIA footers (errors and omissions excepted, a link to the method page, the address `privacy@grokforum.site`, and the promise that confirmed errors will be retracted). An unmasking, or a name published in error, is a confirmed error and is retracted through that address. This RFC does not rely on section 7(2) of POPIA. An implementing pull request must state a lawful basis other than section 7(2) and must not rely on section 7(2). Public office-bearers and official aggregate statistics may be processed, with the masking and minimisation in the cards, on the basis that the source itself made the public-role information public.
## Considered, not proposed

- **State Capture Commission reports and similar findings naming individuals**: deferred; they name private people and need their own privacy design and POPIA review before any proposal.
- **SAFLII and court judgments**: stay outside the bot's scope (existing register).
- **ElectionSePush**: remains link only.
- **Social-media accounts of politicians**: not a record source here; CoalitionWatch rules apply.

## Phases (each a separate reviewed pull request and a separate named owner GO)

| Phase | Content | New hosts or pins? |
|---|---|---|
| 0 | The bot fetches and stores the terms pages it can reach (URL, date, hash), including Parliament's register Terms of Use and Disclaimer, before any ingest; writes a `bot_access` record and the DRAFT-site notice for every card; ingests no data; reviewers approve or decline each card from those records; the POPIA reviewer reviews the masking plans | None |
| 1 | PW-N4 roll, the NCOP confirmation of 90, and a count gate (no publication) | None: Parliament already approved |
| 2 | PW-N1 for the latest year (June 2026) with declared values, the masking failing gates and the per-party reconciliation table; POPIA review first | Pin the PDF by size and SHA-256 |
| 3 | PW-N1 earlier years, then PW-N2 with the donor-masking gate, only for files the bot can list | `results.elections.org.za`, `www.elections.org.za` |
| 4 | PW-N3 only if its reports page begins to expose report files to a plain GET | `www.pprotect.org` |

## Success (for this RFC)

- Every card has a URL, terms line, access method, robots and terms result, cadence, POPIA line, effort and risk.
- Every figure and date quoted here was read from the named source on the probe date, or is marked `to verify`.
- Reviewers can reproduce each probe with one request per URL.
- The completeness section names a universe and a count for every proposed source.
- No file other than this RFC and one STATUS row changes.
- No step in any phase needs a person to send, ask, request, export, drop or type a value.
- Typed expected-value files are test fixtures only, compared with values the bot extracted; no person types a published value.

## Decisions applied and what is still open

Applied from the owner's decisions of 6 Dec 2026:

1. **Source order:** best approach, justified in the Source order section (PW-N4, PW-N1, PW-N2, PW-N3).
2. **Register values:** shown, with third-party natural-person names, property below province and family entries masked (see PW-N1, POPIA exposure).
3. **448 versus 490:** described in the plain explanation above; it is also to be published on the method page.

The POPIA review of 6 Dec 2026 confirmed the PW-N2 plan: natural-person donors are counted and banded, never named, and never stored in the repository, a data file or a log. No data-step question remains open.

## Seen, not touched

- The June 2026 register shows at least one entry that gives a property by town and size. This is why PW-N1 masks property below province.
- The register file name for 2024 is dated October, so the cadence is annual but not fixed to June.
- `www.pprotect.org/robots.txt` returned HTTP 200 with content a standard parser could not read; not interpreted.
- The first draft counted 16 party sections and 446 entries; the table of contents has 18 sections and 448 entries (corrected here).

## Approval

This RFC grants no push of code, merge, deploy or ingest. The owner's GO of 5 Dec 2026 and the decisions of 6 Dec 2026 cover drafting and revising this document only.

| Role | Name | Head approved | Date | Result |
|---|---|---|---|---|
| Author | author bot | | | |
| Reviewer A | reviewer | | | |
| Reviewer B | reviewer | | | |
| POPIA reviewer | reviewer | | | |
| Change authority | Owner | | | |
