# Source register

Status as of 3 December 2026 (SAST). Added by [CHG-PW-024](../itil/changes/CHG-PW-024-source-expansion-rfc.md) (RFC only). Machine-readable copy: `data/sources/source-register.json`, validated against `schemas/source-register.schema.json` by `tests/test_source_register.py`.

This register says **which public sources the project uses or may use, how each may be read, and what each may support**. It does not authorise any fetch, adds no collector, and does not change `data/sources.json`, the domain-to-tier registry that `pwatch dq` reads (see [allowed-sources.md](allowed-sources.md)). A domain marked "proposed" below needs the owner's confirmation before it is added there.

Every URL was requested once on 3 December 2026 by a plain read of a public page to confirm that it exists. That is a link check, not a fetch into the raw layer, so no `retrieved_at` is recorded for it. Two sources were deliberately not requested: ElectionSePush and SAFLII. Their `verified` dates are null.

## Scope

- **Pilot (live):** City of Johannesburg LGE 2026, 269 active CV profiles and 1 on hold, of 270 gazetted seats.
- **Targets:** the eight metros below, and national Parliament (National Assembly and NCOP) with the national executive.
- **Labels:** `Confirmed`, `Reported`, `Alleged`, `Disputed`, `Unknown`, `Withheld (POPIA)`, as in `AGENTS.md`. Right of reply on every adverse item stays `pending` until the owner records otherwise.

| Code | Metro | Province | Phase |
|---|---|---|---|
| JHB | City of Johannesburg | Gauteng | pilot (live) |
| TSH | City of Tshwane | Gauteng | planned |
| EKU | City of Ekurhuleni | Gauteng | planned |
| ETH | eThekwini | KwaZulu-Natal | planned |
| CPT | City of Cape Town | Western Cape | planned |
| NMA | Nelson Mandela Bay | Eastern Cape | planned |
| BUF | Buffalo City | Eastern Cape | planned |
| MAN | Mangaung | Free State | planned |

The codes are National Treasury's demarcation codes, read from its municipalities cube on 3 December 2026.

## Summary

| Id | Source | Group | Status | Tier | Max label | Automated access |
|---|---|---|---|---|---|---|
| `iec` | Electoral Commission of South Africa | existing primary | active | 1 | Confirmed | allowed with limits |
| `government_gazette` | Government Gazette | existing primary | active | 1 | Confirmed | allowed with limits |
| `city_of_johannesburg` | City of Johannesburg notices and minutes | existing primary | active | 1 | Confirmed | allowed with limits |
| `pmg` | Parliamentary Monitoring Group | approved expansion | approved, not ingested | 1 | Confirmed | documented API, with limits |
| `treasury_municipal_data` | National Treasury municipal data | approved expansion | approved, not ingested | 1 | Confirmed | documented API, with limits |
| `parliament` | Parliament of South Africa | approved expansion | approved, not ingested | 1 | Confirmed | named pages only, with limits |
| `justice` | Department of Justice and court records | approved expansion | approved, not ingested | 1 | Confirmed | **none: by hand** |
| `presidency` | The Presidency | approved expansion | approved, not ingested | 1 | Confirmed | named pages only, with limits |
| `electionsepush` | ElectionSePush | restricted | link only, no scrape | link only | none | **forbidden** |
| `saflii` | SAFLII | restricted | manual lookup only | 1 | Confirmed (by hand) | **forbidden** |
| `beewatch_beneficiaries_research` | Prof Gumede / BEEWatch beneficiaries research track | future track | deferred, private intake, OFF | n/a | none | n/a |

"Approved, not ingested" means the owner approved the source as tier 1 on 20 November 2026 and nothing has been collected from it. Each needs a named change and the owner's GO before any collector exists.

## Existing primary sources

### `iec` — Electoral Commission of South Africa

- **Pages:** https://www.elections.org.za/pw/ and https://results.elections.org.za/home/ (both reachable on 3 Dec 2026).
- **Used for:** who was elected and party seat totals. Pinned Johannesburg documents are in `config/sources.yaml` with sha256 values.
- **Formats and cadence:** PDF and HTML; event-driven (each election and by-election).
- **Caveat:** on 3 December 2026 the results host answered HTTP 526 for the pinned seat-calculation PDF, so the matching documents for the other seven metros were **not located**. Each metro change must find, hash and record its own. No path pattern is assumed.
- **Terms:** reuse terms not yet confirmed (RSK-008); an enquiry is drafted only after an owner GO.
- **POPIA:** party seat totals and elected-office facts only.

### `government_gazette` — Government Gazette

- **Pages:** https://www.gpwonline.co.za/ and the Gazette Finder index for issue 55741, https://www.gazettefinder.co.za/gazettes/government-gazette/2026/55741/.
- **Used for:** the gazetted list of elected councillors (Johannesburg: Gazette 55741, notice 8183, 13 Nov 2026) and remuneration notices.
- **Access:** fetch the specific issue by URL and check its sha256. No crawling of Gazette listings. The gazetted list for each other metro is not asserted here and must be located and hashed first.
- **POPIA:** name, party, seat type and ward or PR rank as gazetted. Nothing more.

### `city_of_johannesburg` — City of Johannesburg official notices

- **Page:** https://www.joburg.org.za/.
- **Used for:** official statements, notices and minutes. City directory pages returned HTTP 404 at the 20 Nov 2026 check, so council offices stay Unknown until a stable official page exists.
- **Other metros:** each metro's own official site is a candidate source of the same kind. None is added to the domain registry here; the owner confirms each.

## The five approved official expansion sources

### `pmg` — Parliamentary Monitoring Group

- **Scope:** National Assembly, NCOP and the national executive. Not metros.
- **Endpoints (documented, read-only):** https://api.pmg.org.za/ lists `/member/`, `/minister/`, `/committee/`, `/committee-meeting/`, `/committee-meeting-attendance/`, `/committee-question/`, `/question_reply/`, `/bill/`, `/hansard/`, `/tabled-committee-report/`, `/gazette/`, `/briefing/`. Documentation: https://github.com/OpenUpSA/pmg-cms-2/blob/master/API.md. Web lists: https://pmg.org.za/members/ and https://pmg.org.za/committee-meetings/.
- **Format and paging:** JSON, 50 results per page, `next` link, `filter[field]=value`. Use only documented endpoints; no undocumented `/v2/` path.
- **Cadence:** continuous while Parliament sits.
- **Terms:** site pages state that content is available under a Creative Commons Attribution 3.0 South Africa licence and ask readers not to scrape but to use the API. `robots.txt` allows general crawling, carries content signals (AI training: no) and blocks named training crawlers. Attribute PMG on every use. A PMG republication of a party statement is still a party statement.
- **Etiquette:** one request at a time, slow paging, back off on 429 or 5xx.
- **POPIA:** public role only (membership, committee seats, attendance, questions and replies). No personal contacts.
- **Domain registry:** `pmg.org.za` and `static.pmg.org.za` are registered tier 1.

### `treasury_municipal_data` — National Treasury municipal data

- **Scope:** metros (and all other municipalities).
- **Endpoints (documented):** https://municipaldata.treasury.gov.za/api/ (documentation at https://municipaldata.treasury.gov.za/docs). Cubes seen on 3 Dec 2026 include `municipalities`, `officials`, `incexp_v2`, `audit_opinions` and `uifwexp`. `municipalities` carries all eight metro codes. Public site: https://municipalmoney.gov.za/. MFMA site: https://mfma.treasury.gov.za/ (its circulars pages returned a server error on 3 Dec 2026, so no circular URL is recorded).
- **Format:** JSON (cube facts), HTML, PDF circulars.
- **Cadence:** Section 71 submissions are periodic; the officials cube lags an election until Treasury refreshes.
- **Terms:** https://municipaldata.treasury.gov.za/terms allows free reuse on conditions: acknowledge National Treasury as source with the date of publication, do not mislead or distort, do not reduce personal-information protection, do not imply endorsement. `robots.txt` allows crawling with **Crawl-Delay 120**. Use the API, not the HTML pages, and keep at least 120 seconds between requests to that host.
- **POPIA:** the `officials` cube carries personal email and phone fields and staff roles. Publish only elected office-bearers' official council channels; drop secretary and staff rows and any other contact field.
- **Domain registry:** only `municipaldata.treasury.gov.za` is registered (tier 1). **Proposed additions, owner to confirm:** `municipalmoney.gov.za`, `mfma.treasury.gov.za`, `treasury.gov.za`.

### `parliament` — Parliament of the Republic of South Africa

- **Scope:** National Assembly, NCOP and the national executive (ministers and deputy ministers lists).
- **Pages checked (HTTP 200, 3 Dec 2026):** https://www.parliament.gov.za/register-members-interests, `/group-details`, `/committees`, `/committee-meetings`, `/questions-and-replies`, `/hansard`, `/minutes-proceedings`, `/order-papers`, `/news`, `/disclaimer`. Paths guessed without a link (for example `/members`, `/press-releases`) returned 404 and are not recorded.
- **Format and cadence:** HTML and PDF; per sitting and committee meeting. The Register of Members' Interests is published periodically (June 2026 v2 checked on 20 Nov 2026).
- **Terms:** `robots.txt` disallows only `/searchresults`. The disclaimer reserves intellectual-property rights, so quote briefly with attribution and link; do not mirror whole publications. There is no documented API, so fetch named pages only, never a crawl.
- **POPIA:** the office-bearer's own public section of the Register only; omit family and dependent details, private addresses and personal contacts.
- **Plan:** unchanged from [national-2029-module.md](national-2029-module.md); this register adds no earlier start date.

### `justice` — Department of Justice and Constitutional Development, and court records

- **Scope:** courts and tribunals, for `Court matters` on public figures.
- **Pages:** https://www.justice.gov.za/, https://www.justice.gov.za/about/sa-courts.html, terms at https://www.justice.gov.za/about_web/terms_conditions.htm. The Department's site links to the judiciary site, https://www.judiciary.org.za/. Court rolls and judgments sit with the courts and the judiciary; no court-roll endpoint was found on `justice.gov.za`, and several court-related paths answered 403 or 404 on 3 Dec 2026.
- **Access: by hand only.** No automated access and no court-roll scraper. A matter is cited by court, case reference, date and URL, and no copy of a judgment is kept in the repository.
- **POPIA:** a court matter attaches to a public figure only through the two-detail identity rule and carries right of reply `pending`. Private litigants, witnesses, minors and victims are never named; use roles. Where this states privacy or link policy, it defers to the ten watch-site privacy rules in the "Privacy rules" section of the privacy notice.
- **Domain registry:** `justice.gov.za`, `supremecourtofappeal.org.za` and `lawlibrary.org.za` are registered tier 1. **Proposed addition, owner to confirm:** `judiciary.org.za`.

### `presidency` — The Presidency

- **Scope:** national executive: Cabinet statements, appointments, proclamations, speeches, Q&A transcripts.
- **Pages (HTTP 200, 3 Dec 2026):** https://www.presidency.gov.za/speeches-statements-advisories, `/cabinet-statement`, `/publications`, `/events-calendar`. `www.thepresidency.gov.za` served the same site.
- **Format and cadence:** HTML and PDF; per announcement or Cabinet meeting.
- **Terms:** no published API or reuse terms were found. The `robots.txt` on the `presidency.gov.za` host is the standard Drupal file and does not bar these pages. Treat content as official public record; quote briefly and link.
- **POPIA:** public office-bearers only. A transcript shows what was said, not that it is true; label the content as stated and the claim Reported or Alleged unless a second primary record confirms it.
- **Domain registry:** `thepresidency.gov.za` is registered tier 1. **Proposed addition, owner to confirm:** `presidency.gov.za`.

## Restricted sources

### `electionsepush` — link only, no scrape

ElectionSePush (https://esp.info/elections) is licensed for personal or internal use only, with no redistribution or derivative works. It is **never fetched, scraped, copied or reused**; a link to the public page is all that is allowed. It is registered `link_only`, and `pwatch dq` fails a fact that cites it. This change did not request it.

### `saflii` — manual lookup only

SAFLII is consulted **by hand only** and never fetched automatically. A judgment found by hand is cited by its neutral citation, date and URL, preferring the court's own copy where one exists. Registered tier 1 for citation only. This change did not request it.

## Linked future source (OFF)

### `beewatch_beneficiaries_research` — Prof Gumede / BEEWatch beneficiaries research track

- **Status:** `deferred_private_intake`. **OFF on the public site.** Nothing is collected, linked or published from this track, and no URL is recorded.
- **No private individual is named** here or anywhere in the public tree. The BEE elites page stays disabled, as decided under [CHG-PW-017](../itil/changes/CHG-PW-017-national-watchlist-rfc.md).
- **Before any use:** a separate POPIA review and a named owner GO, then the two-detail match and right of reply `pending` for every item. Working material, if any, stays outside this repository.

## Maintenance

Update this register and the JSON together, in a named change. A new source or a changed tier also needs the owner's confirmation in `data/sources.json` and `docs/allowed-sources.md`. Re-check each URL when a collector for that source is proposed.
