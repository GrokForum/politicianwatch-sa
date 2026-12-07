# PoliticianWatch SA

A **neutral, sourced** public register of South African elected representatives. Every fact carries an evidence label (`Confirmed`, `Reported`, `Alleged`, `Disputed`, `Unknown`, or `Withheld (POPIA)`) and, unless it is Unknown or Withheld (POPIA), a dated source URL. Unknown means no source was found. Withheld (POPIA) means a source exists but carries personal details, so it is not published here. Missing values are explicit `null`s.

This repository is public. Sites stay labelled DRAFT. Nothing new is published until a named change is reviewed and the owner gives a GO.

**Pilot:** City of Johannesburg, 2026 local government elections — 270 seats, 135 wards. The executive mayor is **Unknown** (first sitting expected around 19 November 2026; City directory pages returned 404 on 20 November 2026 — not guessed). **269** active CV profiles and 1 on hold, of 270 gazetted seats.

## Contents

| Path | What |
|---|---|
| `pwatch/` | Pipeline package: httpx fetcher, raw store, IEC/gazette connector, gazette parser, profile schema helpers, right-of-reply rules, DQ gate, DuckDB loader, CLI |
| `schemas/profile.schema.json` | Profile contract, including `right_of_reply` on adverse items |
| `data/roster/joburg-2026.csv` | TEST roster from Gazette 55741 (public office-holders, public-role fields only) |
| `data/raw/` | Provenance (`manifest.jsonl`, `.sha256`). Raw PDFs are gitignored |
| `data/profiles/joburg-2026/` | CV-style public-role profiles (CHG-PW-002), JSON plus generated markdown (`pwatch render`) |
| `drafts/right-of-reply/` | Unsent right-of-reply drafts. **The bot never sends these. The owner sends them personally.** |
| `docs/adr/` | Architecture decision records (ADR-0001: stack reuse from PublicFunds) |
| `docs/coalitionwatch.md` | CoalitionWatch (`/coalitions/`): the five labels, how they sit beside the profile labels, public-role-only and right-of-reply rules; data in `data/coalitions/`, schema in `schemas/coalitions.schema.json` |
| `docs/party-funding.md` | Party-funding declarations: official IEC disclosure rows and related reports, entity donors only, CoalitionWatch labels, right of reply on adverse items; data in `data/party-funding/`, schema in `schemas/party-funding.schema.json`. No public funding page in CHG-PW-035. |
| `docs/sources-joburg-lge-2026.md` | Gazette and IEC URLs, hashes, 270-row counts, ⚠ secondary-source discrepancies |
| `itil/` | Change enablement, CHG-PW-001, and the change, incident, CI and risk registers |
| `tests/` | pytest, synthetic fixtures only |
| `AGENTS.md`, `REVIEW.md`, `STATUS.md` | Agent rules, review checklist, change status |

## Running

```bash
uv sync                          # Python 3.13; pinned deps in uv.lock
uv run pytest -q                 # synthetic fixture tests
uv run pwatch dq                 # DQ gate on the Joburg roster and CV profiles (exit 2 = not releasable)
uv run pwatch render --check     # CV profile markdown renderings are current
uv run pwatch site build --out _site   # static draft site (269 active profiles, never _hold/); publishes nothing
uv run pwatch site check _site         # exit 2 if a page lacks noindex/DRAFT/privacy link, or a claim lacks a label, source link or date
uv run pwatch live-check --out r.json   # check the deployed site; one nightly record (exit 2 = red). Nightly: .github/workflows/nightly.yml (publish gated, see CHG-PW-008)
```

Exit code 2 means a data-quality check failed and the result is not releasable.

## Sources

Primary sources are the Electoral Commission and Government Gazette 55741 (13 November 2026). ElectionSePush may be linked; it must not be scraped. SAFLII must not be fetched automatically.

## Public role only

Profiles cover a person's public office. They must not include ID numbers, home addresses, personal phone numbers or emails, private family, or health information. A `popia-review` PASS is required before any publish.

## Right of reply

Every adverse item (a court or criminal matter, a scandal, or an allegation) carries a `right_of_reply` object. The default status is `pending`. The profile shows **Right of reply: pending** and a blank reply field until the owner records a send, a reply, or no response after the deadline. Drafts live in `drafts/right-of-reply/` and are never sent by the bot.

## Change process

DEV work happens on a branch. Cavus and Janus must each give a plain PASS on the **same exact head**. The owner then GOes that head before any merge, deploy, publish or outward message. Rollback is git. See `itil/change-enablement.md` and `itil/changes/CHG-PW-001-joburg-pilot-scaffold.md`.

## Status

See `STATUS.md`. CHG-PW-001 (PR #1) was merged into `main` as `3f3043a` on 17 Nov 2026 11:00 SAST.


## Licence

Copyright (c) 2026 grokforum.site

This is a not-for-profit project.

- **Software** (source, scripts, templates, HTML/CSS/JS and other code) is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). You may use, fork, modify and redistribute it, including commercially, on the AGPL-3.0 terms; if you run a modified version as a network service you must offer its source to the users of that service. Credit: grokforum.site (https://grokforum.site). Code paths are listed under “Code paths under AGPL-3.0” below.
- **Project editorial material** — only this project's editorial text, methodology, scores and commentary, and the arrangement and presentation of the site — is licensed under [CC BY-SA 4.0](LICENSE-DATA). Attribution: Credit: grokforum.site (https://grokforum.site). Adaptations must be shared under CC BY-SA 4.0 or a compatible licence. Paths are listed under “Scope by path” in `LICENSE-DATA`.
- Official and third-party source material remains under its own terms and is not relicensed by this repository. Official-source figures, including derived aggregates and extracts, stay under the source's terms. That includes, where present, government datasets and workbooks (including from SAPS, National Treasury and AGSA), Official Gazette instruments, Electoral Commission (IEC) data, eTenders / OCDS releases, municipal award registers, audit publications, news-outlet quotations and extracts, and public-domain basemaps such as Natural Earth. SAFLII material is not licensed by this project. SAFLII is a manual-citation source only and must not be fetched automatically. The gazettefinder.co.za mirror of Official Gazette instruments is a third-party copy. Those instruments, and extracts from them, stay under the official source's terms. Link-only source data is excluded, including ElectionSePush as recorded in `config/sources.yaml` (the licence line at `config/sources.yaml:33`: personal or internal use only; no redistribution; no derivative works). This project does not license that source or any copy of it. Official IEC and Gazette source data, including in `data/raw/`, `data/roster/` and `data/sources.json`, stays under the source's terms.
- These are open licences: they allow use, forking and redistribution, including commercial use, on their terms. Anyone who wants closed or proprietary use outside the AGPL-3.0 and CC BY-SA terms can ask for a separate written licence. See [COMMERCIAL.md](COMMERCIAL.md). Contact: privacy@grokforum.site.
- **Earlier versions:** copies published before the change to these licences, under the PolyForm Noncommercial License 1.0.0 and CC BY-NC-SA 4.0, stay under the terms they were published under. The AGPL-3.0 and CC BY-SA 4.0 apply to material published from the change onward. This is not legal advice.

### Code paths under AGPL-3.0

These paths are software under the AGPL-3.0 (`LICENSE`), except for the official and third-party material named above:

- `pwatch/`
- `scripts/`
- `tests/`
- `schemas/`
- `.github/`
- `pyproject.toml`
- `uv.lock`
