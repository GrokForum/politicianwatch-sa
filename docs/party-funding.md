# Party-funding declarations

Status as of 7 December 2026 (SAST). This is a data register only. There is no public funding page in CHG-PW-035.

The file `data/party-funding/declarations.json` records officially disclosed political party donations, and news reports about those donations, from allowed sources. `pwatch dq` checks the file.

## Why this structure

Main had no party-funding or claims structure for donations. A separate unreviewed branch exists for a broader funding page; this change does not use that branch and does not add a site page. The smallest addition that fits existing patterns is:

- a JSON register and schema, in the same shape as CoalitionWatch (labelled claims, dated sources, right of reply on adverse items);
- a gate in `pwatch dq`;
- tests for the shipped row and for the POPIA and evidence rules.

A later change can absorb these rows into a wider funding page if the owner so decides.

## Labels

The labels are the CoalitionWatch set, kept separate from the six profile labels:

| Label | Meaning here |
|---|---|
| Proven | A primary official record was opened and the row was read. |
| Established | Two independent tier-1 or tier-2 publishers agree, without a checked primary record. |
| Alleged | A single source, or a claim that is not in the official disclosure. |
| Disputed | Credible sources conflict; a `dispute_note` is required. |
| Not established | Not enough evidence. |

A request that uses "Established" for a confirmed official document is recorded here as **Proven**, which is this repository's term for a checked primary record.

## Rules

- Recipients are registered parties. Donors are entities (a trust, company, party, foundation or organ of state). A private person is not recorded as a donor or signatory.
- Public office-bearers may be named in their public role. Private family members, home addresses, identity numbers, personal phones and personal emails are not recorded.
- An allegation is linked to a named public office-bearer only when at least two details match.
- Adverse items are labelled Alleged or Disputed, carry "Right of reply: pending" until the owner records otherwise, and have an unsent draft. The owner sends the draft. The bot never sends it.
- Official wording and quoted headlines may use a newspaper's own words, in quotation marks. The register does not adopt opinion words as its own voice.
- Allowed sources only (`data/sources.json`). ElectionSePush is never fetched. SAFLII is never requested automatically. A blocked fetch (including HTTP 403) is not circumvented.
- The published IEC declaration PDFs list every disclosing donor, including private persons. The PDFs are not committed. Only the party and entity rows named in a change are copied into the register. Re-download the PDF and confirm the checksum in `config/sources.yaml` and `data/raw/iec_party_funding/`.

## First entry (CHG-PW-035)

The African National Congress and Batho Batho Trust in the 2026/2027 financial year: two monetary receipts of R15 million each (1 April 2026, published late; 13 August 2026, timely), totalling R30 million, labelled Proven from the Electoral Commission's Quarter 2 Published Declarations Report, with IOL (The Star, 30 November 2026) and the Sunday Times (6 December 2026) as supporting sources for the declared total. A Sunday Times report of a further amount is labelled Alleged, with right of reply pending. The description of Sibongiseni Dhlomo as a Batho Batho Trust trustee is written as Reported in the register: that is plain English for a sourced press identifier, not a method label. The formal labels (Proven, Established, Alleged, Disputed, Not established) are unchanged.
