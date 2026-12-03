# CHG-PW-025 — CoalitionWatch: metro coalitions and the Johannesburg mayoral team (DEV)

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner GO relayed on 3 December 2026 for a local-only build of "CoalitionWatch implementation and RFC", covering the eight metros and the Johannesburg mayoral team, using five fact labels: Proven, Established, Alleged, Disputed and Not established. The GO covers this local DEV branch only. |
| Author / builder | author bot |
| Reviewers | two reviewers (twin review before any push) |
| Change authority | Owner. Push, PR and merge each need a separate owner GO naming the exact head. |
| Type | Normal — medium (new public page and a new data file; no change to profile facts, indexing or the publish gate) |
| Environment | DEV, local branch only. Nothing is pushed, opened as a PR, merged or deployed. Nightly publish is already enabled, so a later merge GO for this head is in effect a publish GO: after the next publish, live-check requires the `/coalitions/` page and the `/coalitions/` footer link. |
| CIs affected | Site builder (`pwatch/site.py`, `pwatch/site_coalitions.py`), site check, data-quality gate (`pwatch/cli.py`, `pwatch/coalitions.py`), live check (`pwatch/live_check.py`), `pwatch/settings.py`, the stylesheet, `schemas/coalitions.schema.json`, `data/coalitions/coalitions.json`, `data/raw/manifest.jsonl` (provenance rows), docs and tests. No workflow, CNAME, `robots.txt`, CSP, source-registry or publish-gate change. |
| Linked records | `origin/main` `4c179460508c69d8b4e2828f9a843927f7d450ac` (CHG-PW-023, GoatCounter). Sibling branches are not touched: the data-source expansion RFC (CHG-PW-024) and the national watch-list RFC (CHG-PW-017). |
| Branch | `politicianwatch-sa` `dev/chg-pw-025-coalitionwatch` from `origin/main` `4c179460508c69d8b4e2828f9a843927f7d450ac` |
| Pre-change commit (rollback SHA) | `4c179460508c69d8b4e2828f9a843927f7d450ac` |
| Numbering | The request named CHG-PW-023. That id is already used on `origin/main` (GoatCounter) and 024 is taken by the data-source expansion RFC branch, so this change uses the next free id, 025. |

## Why

The nightly profiles cover Johannesburg councillors one by one. They do not answer the question people ask after an election: who runs each metro, with which partners, and who is in the mayor's team. CoalitionWatch gives one neutral, sourced page for that. It uses a five-label scheme made for this question, in which a single-outlet report cannot look the same as an official record.

## What changes

1. **Data and schema.** `data/coalitions/coalitions.json` holds the eight metros (Johannesburg, Tshwane, Ekurhuleni, Cape Town, eThekwini, Nelson Mandela Bay, Buffalo City and Mangaung): council seats from the IEC seat calculation (with the file's SHA-256), the governing arrangement, the four council offices, the mayoral team status, and dated events. Johannesburg also lists the ten-member mayoral committee and the chief of staff. `schemas/coalitions.schema.json` states the shape. Unfilled or unverified portfolios are `Not established` with a null name.
2. **Five labels.** `pwatch/coalitions.py` is the gate. Proven needs a tier-1 source. Established needs two independent tier-1 or tier-2 publishers. Disputed needs a `dispute_note`. Only Not established may have no source. Every other claim needs `publisher`, `source_url`, `source_date` and `retrieved_at`. `docs/coalitionwatch.md` explains how the five labels sit beside the six profile labels. The two sets are not mixed, and coalition markup uses its own class (`cw-claim`) so the profile checks are unaffected.
3. **Site.** `pwatch/site_coalitions.py` renders `/coalitions/`: the five labels, a table of the eight metros, and one section per metro. Footer nav becomes "Home · Coalitions · Method · Privacy and corrections". The page keeps noindex, the DRAFT banner, the Watch back-link, the E&OE notice, the `/method/` link and the CSP. `robots.txt` stays `Disallow: /`. The method page gains a "Coalitions and mayoral teams" section, and the privacy page and home placeholder link to the new page.
4. **Checks.** `check_page` requires the `/coalitions/` link. `check_site` requires `coalitions/index.html`, re-checks every `cw-claim` (one of five labels, shown on the page, http(s) source link and source date unless Not established, "Right of reply: pending" on adverse items), and checks coverage of every metro and every claim in the data. `pwatch dq` runs the gate (`--coalitions` overrides the file). `pwatch live-check` applies the claim rules to the live pages and adds `coalitions/index.html` to its fallback list.
5. **Right of reply.** One adverse event is modelled: the ANC's dissatisfaction with the Johannesburg mayoral committee announcement, labelled Disputed, `right_of_reply: pending`, with an unsent draft in `drafts/right-of-reply/CHG-PW-025/`. The draft opens with the NOT SENT marker. The owner sends personally.
6. **Provenance.** Each cited page was fetched with `pwatch fetch-source`, which logs the time and a hash in `data/raw/manifest.jsonl`. Those rows are committed. Video transcripts were treated as leads only. No claim rests on one.
7. **Records and tests.** This RFC, a change-log row, a STATUS entry and history row, `docs/coalitionwatch.md`, and new tests for the schema, the five labels, POPIA, the right-of-reply pending rule, the `/coalitions/` HTML and the site check.

## What stays

noindex and `robots.txt` `Disallow: /`, the DRAFT banner, the CSP, the E&OE notice, the CHG-PW-019 Watch back-link, the `/method/` page, profile data and its six labels, the source registry (`data/sources.json`), collectors, workflows, the publish gate, and the `politicianwatch-site` repository. No site output is committed.

## Evidence rules and judgement calls

- Seat counts come from the IEC seat-calculation PDFs, so they are Proven. The IEC addresses returned HTTP 526 (origin certificate) on 3 December 2026, so the figures were read from copies saved on 29 November 2026 and each is identified by its SHA-256. Those sources show a date-only `retrieved_at`. The links should be re-checked when the IEC site recovers. No TLS check was bypassed.
- Office-bearers and coalitions are Established where two independent outlets agree, and Alleged where one outlet is all that was found (for example the Tshwane speaker and the Mangaung deputy mayor). Where outlets conflict, the item is Disputed (the Tshwane partner list) or the conflicting detail is left out (the eThekwini vote tally, the first names of the eThekwini chief whip and the Mangaung speaker, the Cape Town deputy vote).
- The three ANC Johannesburg portfolios are Proven because the City's own media statement of 1 December 2026 names them.
- Education and experience claims for mayoral team members are shown only as public claims with their source, at Alleged or Established. They are not treated as checked.
- No family, health or contact details are recorded. Nothing from reference works about anyone's family was used.

## POPIA

Only public figures and the public offices they hold are recorded. The gate rejects private-detail field names, e-mail addresses, phone numbers, 13-digit numbers, family or health wording and machine paths in any text. Profile links need two matching details. The adverse event concerns an office-holder's public conduct in office and carries a right-of-reply notice.

## How to revert

On this branch, revert the implementation commit or commits (`git revert <sha>`). After a later squash-merge, `git revert <squash commit>` restores `4c179460508c69d8b4e2828f9a843927f7d450ac` behaviour: the page, the nav link, the data file and the new checks all go together, and nothing outside the repository is changed. If the change has been published, the next nightly publish removes the page.

## Testing (evidence)

Recorded in the STATUS history row and the PR body draft (written outside the repo). Summary at the time of writing:

- `uv run pytest -q`: 233 passed (160 before this change).
- `uv run pwatch dq`: pass (270 roster, 269 CV profiles, 1 on hold, 8 metros, 87 coalition claims, 0 failures, 0 warnings).
- `uv run pwatch render --check`: pass.
- `uv run pwatch site build` and `uv run pwatch site check`: pass, 274 HTML pages (home, privacy, method, coalitions, 404 and 269 profiles).

## Seen, not touched

- The Zille and Malema court interdict reports are not recorded. No second independent source was seen, and the item is about private litigation rather than an office. Left for a later review.
- Claims that appear only in video transcripts (for example about Johannesburg portfolios and the Common Sense reports) are not recorded.
- Per-metro pages (the earlier RFC draft suggested one page per metro) are future work. One page with per-metro sections is built now.
- Mayoral committees for Tshwane, Ekurhuleni, eThekwini, Cape Town, Nelson Mandela Bay, Buffalo City and Mangaung are not recorded. Tshwane's announcement was postponed on 1 December 2026.
- The source registry is unchanged. Domains not yet registered would only warn. Registry additions (for example council sites of other metros) need an owner decision.
- `data/raw/` holds fetched pages that are not all cited. They are provenance only.
- PR for CHG-PW-024 and the CHG-PW-017 branch are not modified.

## Approval

The owner's GO as relayed covers this local DEV branch only. Push, PR and merge need a separate owner GO naming the exact head. A merge GO also covers the next nightly publish.
