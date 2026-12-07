# CHG-PW-035 — Log the African National Congress's declared 2026/2027 donations from Batho Batho Trust, and a reported further amount

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner, 7 December 2026, to log the reported R30 million donation linked to coverage of the national lottery. The request covers this branch and one draft pull request only. |
| Type | Standard-low (a new data register on existing patterns; no new public page, workflow, setting or source-registry change) |
| Environment | DEV. Draft pull request only. No merge or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-035-anc-batho-donation` from `origin/main` `e972d50eb6ddefba19155331a5f346565857ab57` |
| Pre-change commit (rollback SHA) | `e972d50eb6ddefba19155331a5f346565857ab57` |
| Numbering | `CHG-PW-035` is the next free id after 034, which is on `origin/main`. 027 is a separate unreviewed local branch and is not reused. |
| Builds on | Existing CoalitionWatch evidence rules (labels, sources, right of reply) and the official IEC party-funding reports already named as a planned official source in CHG-PW-032. |

## Why

The owner asked that the African National Congress's reported R30 million donation, described in the Sunday Times of 6 December 2026, be logged, and said it was declared and reported. The primary record is the Electoral Commission's Published Declarations Report under the Political Party Funding Act.

## Choice of structure

Main has no party-funding or donation-claims structure. This change adds the smallest register that fits existing patterns: `data/party-funding/declarations.json`, `schemas/party-funding.schema.json`, a gate in `pwatch dq`, tests, an unsent right-of-reply draft, and a short method note. It does not add a public funding page. A separate unreviewed local branch for a broader funding page was not used, so this work can be reviewed on its own; a later change can absorb the rows if the owner so decides.

## What changes

1. **Data.** One entry, `anc-batho-batho-trust-2026-27`:
   - Two monetary receipts from Batho Batho Trust to the African National Congress in 2026/2027, each R15 million: received 1 April 2026 (published as a late submission) and 13 August 2026 (timely). Label **Proven**.
   - Declared total R30 million, label **Proven**.
   - A note that the April receipt is absent from the Quarter 1 report (as at 27 August 2026) and first appears in the Quarter 2 late-submissions list. Label **Proven**.
   - One adverse allegation from the Sunday Times of 6 December 2026, that a leaked recording attributed to Batho Batho Trust trustee and former deputy minister of health Sibongiseni Dhlomo described a further amount given "through the back door". The further-amount claim stays **Alleged**, right of reply pending, unsent draft addressed to the party. The trustee identifier is **Reported**: it is attributed to the Sunday Times and is independently described in a Business Day editorial of 15 August 2025 (Sibongiseni Dhlomo, a former deputy health minister and an ANC MP, named as one of the trust's trustees). On 7 December 2026 the owner instructed that the trustee identifier be reinstated as Sunday Times reporting, labelled Reported, with an independent check if possible. The Sunday Times also reported that the ministerial committee report had identified Dhlomo's trusteeship of Batho Batho as presenting a potential conflict of interest; that statement is attributed to the Sunday Times only.
2. **Code and contract.** `pwatch/party_funding.py` and a hook in `pwatch dq`; schema; tests for the shipped row, for Proven without a tier-1 source, for a mismatched total, for a private-person donor, for family wording, and for a missing right-of-reply draft marker.
3. **Provenance.** `config/sources.yaml` entries and `data/raw/iec_party_funding/` checksums for the two official PDFs. Manifest rows for the 7 December 2026 fetches. The PDFs themselves are not committed.
4. **Documents.** This file, `docs/party-funding.md`, `STATUS.md`, the change log, the CI register (CI-015), and short pointers in `README.md` and `data/raw/README.md`.
5. **Test pin.** The weekly refresh of 7 December 2026 stamped `data/refresh.json` but left two site tests asserting the previous stamp (`2026-12-05T11:19:42+02:00`). Those tests already failed on `origin/main`. They now read the stamp from `data/refresh.json` so a later weekly refresh does not leave the suite red.

## What stays

- No merge, deploy, force-push, rebase, or repository-setting change.
- No public funding page, no collector, and no change to `data/sources.json` or `docs/allowed-sources.md`.
- No contact with the party or any subject. The right-of-reply draft is unsent.
- ElectionSePush is not fetched. No automated request is made to SAFLII. A blocked fetch is not circumvented.
- Private persons are not recorded as donors. Private family members are not named. The Sunday Times article's discussion of the lottery-licence dispute is noted only as coverage context; that dispute is not logged as a separate item.

## Sources and labels

**Primary (tier 1).** Electoral Commission of South Africa, Published Declarations Report, financial year 2026/2027, Quarter 2, at [https://results.elections.org.za/home/PartyFundingReports/9/2/9_2_Published_Declarations_Report.pdf](https://results.elections.org.za/home/PartyFundingReports/9/2/9_2_Published_Declarations_Report.pdf). Report details as at 26 November 2026 17:29, signed 26 November 2026. SHA-256 `0087f984987c94132938a58d76555fc13b21b2339b67f6ab5107a98a8ee1513e`. Section 9(1) timely list: African National Congress, 13 August 2026, Batho Batho Trust, monetary, R15 000 000,00. Late submissions: African National Congress, 1 April 2026, Batho Batho Trust, monetary, R15 000 000,00.

**Primary (tier 1), for the absence of the April receipt in Quarter 1.** The Quarter 1 report, as at 27 August 2026 13:27, at [https://results.elections.org.za/home/PartyFundingReports/9/1/9_1_Published_Declarations_Report.pdf](https://results.elections.org.za/home/PartyFundingReports/9/1/9_1_Published_Declarations_Report.pdf). Document SHA-256 (PDF through `%%EOF`) `3d7514335c329aa71705afe6f0695d74efd567c8fa1735978102eecf2c7dadaa`. The report contains no African National Congress or Batho Batho Trust row. The HTTP body received on 7 December 2026 had a trailing HTML viewer page after `%%EOF`; that suffix is not part of the document checksum (full body SHA-256 `14050fe2b60a5a4779ba311c5d7bd547d0b18e9a01aa8a1b2a0e99cab4c04be3`).

**Tier 2, declared total.** IOL / The Star, 30 November 2026, [https://iol.co.za/the-star/news/2026-11-30-political-donations-soar-as-iec-reports-r285-million-in-six-months/](https://iol.co.za/the-star/news/2026-11-30-political-donations-soar-as-iec-reports-r285-million-in-six-months/): the African National Congress received R15 million from Batho Batho Trust, which had donated the same amount in April but declared it late, bringing the trust's contributions to R30 million, the maximum then permitted from a single donor in a financial year.

**Tier 2, declared total and the further-amount claim.** Sunday Times, 6 December 2026 (article dateline; URL slug dated 5 December), heading “R30m ‘back-door’ donation to ANC exposed”, [https://www.sundaytimes.timeslive.co.za/news/2026-12-05-r30m-back-door-donation-to-anc-exposed/](https://www.sundaytimes.timeslive.co.za/news/2026-12-05-r30m-back-door-donation-to-anc-exposed/). The article says that, according to the Electoral Commission's party declarations list, Batho Batho donated R30 million in cash to the ANC in the year, and reports the leaked recording described above. It also quotes ANC spokesperson Mahlengi Bhengu on approaching Batho Batho within the law. Those newspaper words that are opinion or headline language are quoted, not adopted.

**Label decision.** The two receipts and the R30 million total are **Proven**, because the primary Quarter 2 PDF was opened and the rows were read. The request used the word "Established" for a confirmed official document; in this repository Proven is the term for a checked primary record, and Established is the term for agreement between two mainstream publishers without that primary check. The reported further amount is **Alleged**: it is not in the official disclosure, it rests on one registered outlet, and the party's published comment is not a direct denial of that further amount.

## Gaps

- Independent check of the trustee identifier (7 December 2026): a Business Day editorial of 15 August 2025 names “one of its trustees, Sibongiseni Dhlomo, a former deputy health minister and an ANC MP,” in coverage of the national lottery licence award. That is a second registered tier-2 outlet (two-detail match: name and former deputy health minister, in the Batho Batho and lottery context). News24, Daily Maverick, IOL, EWN, eNCA, The Citizen and the Mail & Guardian’s November 2026 court report were not found, in this check, to use that identifier in current lottery-donation coverage. A 2007 Mail & Guardian article names “Sbongiseni Dhlomo” among the trust’s trustees; that older spelling and title were not used as a source. Conviction published a similar description but is not on the allowed-source list and is not cited.
- A Pretoria high court judgment of 2 November 2026, *Ithuba Lottery RF (Pty) Ltd v Minister of Trade, Industry and Competition and Others* [2026] ZAGPPHC 1266, is listed on SAFLII. It was not fetched (no automated SAFLII requests). A by-hand lookup remains open. No public copy of the ministerial committee report itself was found on a departmental site in this check. A 24 June 2025 Parliament committee statement on the licence process discusses conflict-of-interest questions generally and does not, in the text read, name Dhlomo as a trustee.


- As at 7 December 2026 no second registered outlet was found that reported the recording claim. IOL covers the declared total only.
- Politicsweb carries a 29 November 2026 reprint of the Electoral Commission's Quarter 2 narrative, which agrees with the PDF on the two receipts and the R30 million cumulative total. The project fetcher received HTTP 403 from that page. The 403 was not circumvented, and Politicsweb is not cited in the data file.
- The official HTML news page for the 2026/2027 Quarter 2 disclosure was not found on elections.org.za at the time of this change; the PDF is the primary record.
- The Quarter 2 donor-side (section 9(2)) timely list includes the 13 August 2026 receipt from Batho Batho Trust and does not, in the pages read, repeat the 1 April 2026 receipt. The party-side late-submissions list is the official publication of that April receipt.
- Other donations appearing in the same official PDFs are out of scope and were not copied.
- The national lottery operator-licence dispute mentioned in the Sunday Times article is not logged as a separate item.

## Test plan

- `uv run pytest -q`
- `uv run pwatch dq` (exit 0)
- `uv run pwatch render --check`
- `uv run pwatch site build --out /tmp/pw-035-site` and `uv run pwatch site check /tmp/pw-035-site`
- Review kit on the committed head, output in the pull-request body

Success: the tests and gates pass; the shipped entry matches the official PDF rows; a private-person donor, family wording, a Proven claim without a tier-1 source, and an adverse item without a marked draft all fail the gate.

## How to revert

Leave the pull request unmerged, or revert the merge commit. Git is the rollback. The pre-change commit is `e972d50eb6ddefba19155331a5f346565857ab57`.

## Risks

- The official PDFs contain private donor names. Mitigation: the PDFs are not committed; only entity rows named in this change are copied; the gate fails a person-like donor name and family wording.
- The Sunday Times article also discusses a lottery-licence dispute and private family members. Mitigation: those family details are not recorded; the dispute is not logged as a separate item.
- A later funding-page change may need to absorb this file. Mitigation: the method note records that choice; the unreviewed local branch was not used as a base.

## Seen, not touched

- The STATUS "Current" bullets for earlier changes that have since merged.
- The absence of a CoalitionWatch row in the CI register.
- Other donors and parties in the IEC reports.
- The lottery-licence court matter, except as coverage context for the Sunday Times article.

## Approval

Ready for review on the committed head. Merge and deploy need the owner's named GO on the exact head.
