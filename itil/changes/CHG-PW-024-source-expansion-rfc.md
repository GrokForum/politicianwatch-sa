# CHG-PW-024 — Data-source expansion RFC and complete source register (RFC only)

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner GO `t1005u`, 3 December 2026, relayed by the orchestrator: prepare a data-source expansion RFC and a complete source register for scaling beyond the 269-profile Johannesburg pilot to all South African metros and national Parliament, using the five approved official sources. Local branch only. |
| Author / builder | author bot |
| Reviewers | two reviewers |
| Change authority | Owner (GO on the exact head to push or merge). Push, pull request and merge need a separate owner GO naming the exact head. |
| Type | Standard — low (documentation, a schema and a test only; no collector, no profile data, no site change). Each rollout phase below is its own later change: Phase 1 is Standard-low or Normal-low; Phases 2 to 5 are at least Normal-medium. |
| Environment | DEV. Nothing is published, pushed or deployed. `politicianwatch-site` is untouched. |
| CIs affected | New: source register (`data/sources/source-register.json`, `schemas/source-register.schema.json`, `docs/source-register.md`). Unchanged: `data/sources.json`, `config/sources.yaml`, the DQ gate, the site builder. |
| Linked records | [CHG-PW-013](CHG-PW-013-next-milestone.md) (five official sources added to the registry, 20 Nov 2026); [CHG-PW-015](CHG-PW-015-mp-pay-context.md); [CHG-PW-016](CHG-PW-016-dpsa-tier1.md); [CHG-PW-017](CHG-PW-017-national-watchlist-rfc.md); `docs/national-2029-module.md`; `docs/allowed-sources.md`; `docs/ROADMAP.md` |
| Branch | `politicianwatch-sa` `dev/chg-pw-024-source-expansion-rfc`, from `origin/main` `4c179460508c69d8b4e2828f9a843927f7d450ac` |
| Pre-change commit (rollback SHA) | `4c179460508c69d8b4e2828f9a843927f7d450ac` (`main` after the CHG-PW-023 GoatCounter implementation, PR #21) |
| Numbering | Next free `CHG-PW` number after 023. `itil/changes` on `origin/main` has 001–023. |

## Request

1. Write an RFC for scaling PoliticianWatch SA beyond the Johannesburg pilot to the other seven metropolitan municipalities and to national Parliament (National Assembly and NCOP, with the national executive).
2. Write a complete **source register**, human-readable and machine-readable, with a schema and tests, that records for every source its scope, endpoints, formats, cadence, verification tier, terms, access method, rate-limit etiquette, cache policy and POPIA notes.
3. Cover the five approved official sources (PMG, National Treasury municipal data, Parliament, Justice, The Presidency), the existing primary sources (IEC, Government Gazette, City of Johannesburg), the restricted sources (ElectionSePush link only, SAFLII by hand only) and one linked future track, held OFF.

## Reasons

The pilot met its target on 20 November 2026 (269 active CV profiles and 1 on hold, of 270 gazetted seats). The owner approved the five official sources as tier 1 the same day (`docs/allowed-sources.md`), but the repository records them only as domains in a registry. It does not yet say, per source, what may be read, how, how often, under what terms, and with what POPIA limits. Scaling to eight metros and a national module without that record invites inconsistent collectors, unlogged terms breaches (ElectionSePush, SAFLII, a robots crawl delay) and personal-data leaks (the Treasury officials cube carries personal contact fields).

## What changes

Files added or edited, all documentation, schema, data-about-sources or tests:

- `itil/changes/CHG-PW-024-source-expansion-rfc.md` (this RFC).
- `docs/source-register.md`: the human-readable register.
- `data/sources/source-register.json` and `schemas/source-register.schema.json`: the machine-readable register and its schema.
- `tests/test_source_register.py`: schema validation and policy checks (below).
- `itil/registers/change-log.md`, `itil/registers/ci-register.md`, `itil/registers/risk-register.md`, `STATUS.md`, `docs/ROADMAP.md` (a pointer only).

## What stays

- `data/sources.json` (domain to tier) and `docs/allowed-sources.md` are **not edited**. Changes to the allowed list need the owner's confirmation; the register lists the domains it would propose and marks them "proposed".
- No collector, connector, fetch, cron or workflow is added. No source is ingested. No profile, roster or raw data changes.
- Johannesburg pilot profiles, the draft site, `noindex`, `robots.txt` `Disallow: /`, the nightly publish and its gate, and every national and provincial plan in `docs/national-2029-module.md`.
- The register is not rendered on the site: `pwatch site build` reads profiles, not `docs/` or `data/sources/`.

## Scope and phased rollout

Each phase is a **separate named change** with its own RFC, tests, two reviewer passes on the same head, and the owner's quoted GO. Nothing in this RFC starts a phase.

| Phase | Content | Sources | Exit gate |
|---|---|---|---|
| 0 (this change) | Register, schema, tests, RFC | none ingested | Two reviewer passes; owner GO to push |
| 1 | Registry reconciliation: owner confirms or declines each proposed domain; `docs/allowed-sources.md` and `data/sources.json` updated together | none ingested | Owner's written decision per domain; `pwatch dq` unchanged for existing profiles |
| 2 | Metro rosters, one metro per change. Order: Tshwane, Ekurhuleni, then eThekwini, City of Cape Town, Nelson Mandela Bay, Buffalo City, Mangaung. For each metro: locate the gazetted list of elected councillors and the IEC seat calculation, record URL and sha256 in `config/sources.yaml`, build the roster, check it against the official seat count | IEC, Government Gazette | Roster reconciles with the official seat count for that metro; the metro's own official site checked for council-office pages |
| 3 | Treasury cross-check of office-bearers and municipal role titles (mayor, speaker, chief whip) for the metro, official council channels only | National Treasury municipal data | Staff rows and personal contact fields dropped before storage; a POPIA review of the stored fields |
| 4 | National module for 2029 (separate from the municipal profiles): members, committees, attendance, questions, disclosed interests, executive appointments | PMG, Parliament, The Presidency | A separate identity and right-of-reply process, as `docs/national-2029-module.md` requires; an RFC for the national profile schema |
| 5 | Court matters on any new profile, by hand | Justice and the courts, SAFLII by hand | Two-detail identity match; right of reply `pending`; no automated access |

Each metro change stops at the first unreconciled count. A metro is not "done" until its roster matches the official seat count.

## Verification rules

These are the existing rules in `AGENTS.md`, restated so the expansion applies them unchanged.

1. **Fact labels.** `Confirmed`, `Reported`, `Alleged`, `Disputed`, `Unknown`, `Withheld (POPIA)`. A fact that is not Unknown or Withheld (POPIA) has a dated source URL. Tier 1 sources can support `Confirmed`; tier 2 supports `Reported`; tier 3 and party statements are `Reported` only and never the sole source for an adverse item or an identity link. The register's `max_fact_label` records the ceiling per source. A primary record proves that a document says something. It does not prove the thing it says (a speech is the speaker's own words), so content stated by an office-bearer is labelled as stated.
2. **Two-detail match.** No fact from any new source is attached to a gazetted person unless at least two identity details match (for example name plus ward or office plus party). A single name match is a lead only. Uncertain links are left out and listed in batch notes (RSK-009).
3. **Right of reply.** Every adverse item (court or criminal matter, scandal, allegation) carries a `right_of_reply` object and an unsent draft. The default is `pending`, shown on the profile as "Right of reply: pending". The bot never sends a draft; only the owner sends and records the status.
4. **Provenance.** `retrieved_at` comes only from `pwatch fetch-source` and the manifest. A source without a logged time carries a date only. The register's own `verified` dates are link checks, not retrieval records.
5. **Registry first.** A domain that is not in `data/sources.json` is not cited. `pwatch dq` warns on unregistered domains and fails link-only and not-allowed ones.
6. **Reconcile before publish.** A metro's profiles do not leave draft until its roster reconciles and the site check and the live check pass, with the owner's GO.

## POPIA guardrails

- **Public office roles only.** Elected office, committee membership, attendance, parliamentary questions and replies, gazetted remuneration, a person's own public section of the Register of Members' Interests, executive appointments, and court matters that attach to a public figure through the two-detail rule.
- **Never collected or stored:** ID numbers, home addresses, personal phones or emails, private family, health information, dates of birth, or any detail of a spouse, dependant or other private person (including those named in the Register of Members' Interests).
- **Private citizens are masked.** Witnesses, complainants, victims, minors and private litigants named in a court record, a news item or a transcript are described by role or not at all.
- **Withheld (POPIA).** Where a source exists but carries personal details that must not be published, the fact is labelled `Withheld (POPIA)`, the reference stays in the private, non-committed withheld register (`private/withheld-sources.json`), and the public text gives only the label.
- **Treasury officials cube.** The cube lists staff with email and phone fields. Phase 3 stores only elected office-bearers' official council channels and drops every other row and field before anything is written to disk.
- **Linked future track held OFF.** The BEEWatch beneficiaries research track (`beewatch_beneficiaries_research` in the register) is `deferred_private_intake`: no public use, no private individuals named, the BEE elites page stays disabled (CHG-PW-017), and any use needs a separate POPIA review and a named owner GO.
- **Public repository.** `politicianwatch-sa` is public. Nothing personal is committed. Working notes stay outside the tree.

## Terms-of-use compliance

| Source | Rule recorded in the register |
|---|---|
| ElectionSePush | `link_only_no_scrape`. Personal or internal use only, no redistribution, no derivative works. Never fetched, copied or reused; a link is all that is allowed. Registered `link_only`; `pwatch dq` fails a fact that cites it. |
| SAFLII | `manual_lookup_only`. Never fetched automatically; cited by hand with court, date and URL. Prefer the court's own copy. |
| Justice and courts | By hand only. No court-roll scraper. Court-related paths were 403 or 404 for automated requests on 3 Dec 2026, and no roll endpoint was found on the Department's site. |
| PMG | Documented, read-only API only; attribute PMG (the site states a Creative Commons Attribution licence); the site asks readers not to scrape; `robots.txt` content signals reserve AI training, which this project does not do. No undocumented endpoints. |
| National Treasury municipal data | Terms of Use: acknowledge National Treasury and the publication date; do not mislead or distort; protect personal information; do not imply endorsement. `robots.txt` Crawl-Delay 120. |
| Parliament | `robots.txt` disallows `/searchresults`. Intellectual-property rights are reserved: quote briefly, link, do not mirror. No API: named pages only. |
| The Presidency | No published API or reuse terms found. Quote briefly and link. |
| IEC | Reuse terms not yet confirmed (RSK-008). An enquiry is drafted only after an owner GO; the bot does not contact the IEC. |

## Rate-limit and cache etiquette

- One request at a time, a User-Agent that identifies the project, and a back-off on any 429 or 5xx. No parallel fetching and no loops against a live host.
- **Treasury data host:** at least 120 seconds between requests (its Crawl-Delay), API not HTML, a few pages per run.
- Every fetch goes through `pwatch fetch-source`, so the page lands in the raw layer (gitignored) and its real time in `data/raw/manifest.jsonl`. A stored copy is reused for the run; a source is refetched only when its cadence says it changed.
- Pinned documents (Gazette, IEC PDFs) are checked by sha256. A hash change stops the run for review.
- Raw pages, judgments and transcripts are never committed. Only the manifest and extracted, labelled facts are.
- No automated access at all to ElectionSePush, SAFLII or any court roll.

## Registry reconciliation (owner to decide, Phase 1)

The five official sources are already registered by domain (owner, 20 Nov 2026). Checking the live sites on 3 December 2026 found hostnames in use that are not registered:

| Source | Registered | Proposed addition | Why |
|---|---|---|---|
| National Treasury | `municipaldata.treasury.gov.za` | `municipalmoney.gov.za`, `mfma.treasury.gov.za`, `treasury.gov.za` | The data host's robots file points to the public Municipal Money site; MFMA material is on the MFMA site |
| The Presidency | `thepresidency.gov.za` | `presidency.gov.za` | Both hostnames served the same site; transcripts are now linked on `presidency.gov.za` |
| Justice and courts | `justice.gov.za`, `supremecourtofappeal.org.za`, `lawlibrary.org.za` | `judiciary.org.za` | The Department's site links to the judiciary site for courts |

These are proposals only. This change does not edit `data/sources.json`. Until the owner confirms them, a profile fact that cites an unregistered hostname gets a `pwatch dq` warning.

## ITIL and rollback controls

- **Change record:** this RFC, the change-log row, the CI-register rows (register, schema) and the risk-register rows.
- **Branch discipline:** local branch off `origin/main`, the pre-change SHA recorded above, one concern per change, commits under the neutral publisher identity.
- **Review:** two reviewers must each give a plain PASS on the same exact head. A pass with concerns does not count. The owner GOes last.
- **Environments:** DEV only. Each later phase passes DEV, then TEST (the repository test suite and the DQ gate), then a PROD step only if it publishes, with CAB and a quoted owner GO.
- **Rollback:** revert this change's commits (`git revert`); nothing else depends on the register. `data/sources.json`, profiles and the site are untouched, so no data or deployment rollback is needed. For later phases, a metro roster is rolled back by reverting its change and, if it was published, the nightly publish rebuilds without it.
- **Stop conditions for any phase:** a source's terms change, a fetch is refused or rate-limited, a hash differs, a roster does not reconcile, or a POPIA review fails. The phase stops and the owner is told; nothing is worked around.

## Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RSK-010 | A collector reads a source against its terms or crawl delay (PMG scraping, Treasury Crawl-Delay, Parliament mirroring) | Medium | Medium | Register records the rule per source; a collector must cite its register entry; phase gate; owner GO |
| RSK-011 | Personal data enters the repository from a source with personal fields (Treasury officials cube, Register of Members' Interests, court records) | Medium | High | Field-level POPIA notes per source; drop-before-store rule; POPIA review per phase; right of reply `pending` |
| RSK-012 | The register drifts from `data/sources.json` or from the live sites | Medium | Low | Test checks the register's domain flags against `data/sources.json`; URLs are re-checked when a collector is proposed |
| RSK-006 / RSK-007 | ElectionSePush or SAFLII accessed automatically | Low | High / Medium | Unchanged mitigations; the register and a test mark them no-scrape and manual-only |

## Test plan

`tests/test_source_register.py` (no new dependency; a small schema checker covers the subset of JSON Schema the schema uses):

- The register validates against `schemas/source-register.schema.json`, and the checker rejects a deliberately broken copy.
- IEC, Government Gazette, City of Johannesburg and the five approved sources are present, with the required fields filled, tier 1, `approved_not_ingested` for the five, owner GO required, right of reply applies.
- Eight metros are listed and only Johannesburg is the pilot.
- ElectionSePush is `link_only_no_scrape` with automated fetch forbidden and is registered `link_only`.
- SAFLII is `manual_lookup_only` with automated fetch forbidden; Justice is by hand only.
- The Prof Gumede / BEEWatch track is `deferred_private_intake`, OFF on the public site, with no private names, no URL and separate POPIA review and named owner GO required.
- `in_domain_registry` entries are in `data/sources.json`, `proposed_registry_additions` are not, and every URL host is registered or proposed.
- Every register id and metro code appears in `docs/source-register.md`.
- The new files contain no box paths and no role-cue attributions. A name check runs when a names file is supplied.
- Existing checks: `uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`.

## How to revert

Revert the CHG-PW-024 commits. No data, workflow, site or registry change needs undoing.

## Seen, not touched

- On 3 December 2026 the IEC results host answered HTTP 526 for the pinned Johannesburg seat-calculation PDF. Its sha256 is pinned in `config/sources.yaml`; the file was not refetched.
- The Treasury MFMA circulars pages returned a server error on 3 December 2026; no circular URL is recorded.
- Court-related paths on `justice.gov.za` returned 403 or 404 for automated requests; the court-roll route stays by hand.
- A coalition-tracking effort may use a different label vocabulary from the six labels in `AGENTS.md`. This RFC uses the repository's labels and leaves any change of vocabulary to its own RFC.
- Existing `STATUS.md` Current bullets for earlier changes are left as they stand.

## Open questions for the owner

1. Confirm or decline each proposed registry addition (`municipalmoney.gov.za`, `mfma.treasury.gov.za`, `treasury.gov.za`, `presidency.gov.za`, `judiciary.org.za`).
2. Confirm the metro order (Tshwane, Ekurhuleni, eThekwini, City of Cape Town, Nelson Mandela Bay, Buffalo City, Mangaung), or give another.
3. Should Phase 4 (the national module) stay at 2029 as planned, or start earlier for the national executive only?
4. Should the research-track entry keep a researcher's name in its label, or be renamed to "BEEWatch beneficiaries research track"?

## Testing (evidence)

Recorded in the STATUS history row and the pull request body draft (written outside the repository): `uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, and the review kit on the committed head against `origin/main`.

## Approval

The owner's instruction as relayed covers this DEV branch only. Push, pull request and merge need a separate owner GO naming the exact head.

| Role | Name | Commit approved | Date | Result |
|---|---|---|---|---|
| Author | author bot | | | |
| Reviewer | reviewer 1 | | | |
| Reviewer | reviewer 2 | | | |
| Change authority | Owner | | | |
