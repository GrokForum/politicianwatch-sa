# CHG-PW-047 — Multi-metro foundation and City of Cape Town 2026 councillor roster

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner's GO t1357u, 19 December 2026: extend PoliticianWatch beyond Johannesburg (other metros first, then MPs). Named change per metro. |
| Type | Normal-medium (multi-metro pipeline generalization, City of Cape Town 2026 councillor roster and 235 gazette-only draft profiles, tests) |
| Environment | DEV. Draft pull request only. No merge, publish, or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-047-cape-town-roster` from `origin/main` `3cff5b0019fd78f45e3eb29cae3b6432aaeb9966` |
| Pre-change commit (rollback SHA) | `3cff5b0019fd78f45e3eb29cae3b6432aaeb9966` |
| Numbering | `CHG-PW-047`: next free number after 044 (merged), 045 (reserved for #37 follow-ups), and 046 (Withheld masked links, running in parallel). |

## Goal

Start the multi-metro expansion beyond Johannesburg cleanly:

1. Generalize the Gazette 55741 parser, roster loaders, profile directory loaders, CLI defaults, DQ gate, and static site index so multiple metropolitan municipalities plug in without per-metro code rewrites.
2. Ingest the first additional metro — **City of Cape Town (CPT)** — from Government Gazette 55741 (13 November 2026, Notice 8183, pages 137–141): 235 councillors (118 ward seats, 117 PR seats; 0 parse errors, 0 missing wards, 0 duplicate slugs, 0 slug collisions with Johannesburg).

## Gazette 55741 audit across all eight metros

All eight metropolitan municipalities are present and complete in the committed Government Gazette 55741 PDF (SHA-256 `cd544faf2a703a81eb4466bbfcd3618f5ade03c7b456538116b385c266058798`):

| Code | Municipality | Province | Gazette pages | Total seats | Ward seats | PR seats | Ward ID prefix | Status |
|---|---|---|---|---:|---:|---:|---|---|
| JHB | City of Johannesburg | Gauteng | 43–47 | 270 | 135 | 135 | `79800` | Live (269 active, 1 on hold) |
| CPT | City of Cape Town | Western Cape | 137–141 | 235 | 118 | 117 | `19100` | **Added in CHG-PW-047** |
| TSH | City of Tshwane | Gauteng | 47–50 | 214 | 107 | 107 | `79900` | Next (CHG-PW-048) |
| EKU | City of Ekurhuleni | Gauteng | 40–43 | 224 | 112 | 112 | `79700` | Planned (CHG-PW-049) |
| ETH | eThekwini Municipality | KwaZulu-Natal | 75–78 | 223 | 112 | 111 | `59500` | Planned (CHG-PW-050) |
| NMA | Nelson Mandela Bay | Eastern Cape | 22–23 | 120 | 60 | 60 | `29300` | Planned (CHG-PW-051) |
| BUF | Buffalo City | Eastern Cape | 23–25 | 100 | 50 | 50 | `29200` | Planned (CHG-PW-052) |
| MAN | Mangaung | Free State | 33–34 | 101 | 51 | 50 | `49400` | Planned (CHG-PW-053) |

## Scope (files changed)

- `pwatch/settings.py`: add `PROFILES_ROOT`, `METRO_SPECS` (all 8 metros), and `ACTIVE_METROS = ("joburg-2026", "cape-town-2026")`. Keep `PROFILES_DIR` for backwards compatibility.
- `pwatch/parsers/gazette.py`: add `parse_metro_pages` / `parse_metro_text` driven by `METRO_SPECS`; keep `parse_joburg_pages` / `parse_joburg_text` as wrappers.
- `pwatch/roster.py`: add `roster_path`, `load_metro_roster`, `load_all_rosters`; keep `load_joburg_roster`.
- `pwatch/profiles.py`: add `load_all_profile_dirs`, `load_all_held_profiles`; disambiguate `roster_key` by council + name; allow custom `unknown_fields` in `stub_cv_profile`.
- `pwatch/dq.py`: add duplicate-slug failure check in `run()`.
- `pwatch/cli.py`: default `dq`, `render`, `site build`, and `site check` to all `ACTIVE_METROS` when `--profiles-dir` is omitted.
- `pwatch/site_profiles.py` and `pwatch/site.py`: add a `Council` column and per-council breakdown to the home index table; update Method sections 1–2 to reflect both metros.
- `data/roster/cape-town-2026.csv` and `data/roster/cape-town-2026-council.json`: 235 CPT councillors and council metadata from Gazette 55741.
- `data/profiles/cape-town-2026/*.json` and `*.md`: 235 gazette-only draft CV profiles (`change: "CHG-PW-047"`) and rendered markdown.
- `tests/test_multi_metro.py` and `tests/test_profiles.py`: unit tests for multi-metro parsing, CPT roster/profiles, cross-metro roster disambiguation, duplicate-slug gate, and multi-metro site rendering.
- `itil/changes/CHG-PW-047-cape-town-roster.md` and `itil/registers/change-log.md`: this change record and register row.

## What stays untouched

- All 269 active Johannesburg profiles and 1 held profile in `data/profiles/joburg-2026/`.
- CoalitionWatch data (`data/coalitions/`) and council scorecard.
- Withheld (POPIA) rendering and wording (handled separately in CHG-PW-046).
- Privacy notice (`/privacy/`) and the ten watch-site privacy rules.
- Site indexing controls (`noindex, nofollow`, `robots.txt` `Disallow: /`, `DRAFT` banner, CSP).
- Workflows and `changes/` history.

## Privacy and POPIA check

- All 235 City of Cape Town records contain only public official seat data published in Government Gazette 55741 (gazetted name, party, seat type, ward number/ID or PR list rank, council, and gazette page number).
- Public figures in their public elected role are named in full under watch-site privacy rule 1.
- No home addresses, ID numbers, personal phone numbers or emails, private family members, or health information are recorded.

## Rollout sequence (follow-up named changes)

Each remaining metro plugs into `ACTIVE_METROS` via the same pipeline, one named change per metro:

1. **CHG-PW-048:** City of Tshwane (TSH — 214 seats)
2. **CHG-PW-049:** City of Ekurhuleni (EKU — 224 seats)
3. **CHG-PW-050:** eThekwini Municipality (ETH — 223 seats)
4. **CHG-PW-051:** Nelson Mandela Bay (NMA — 120 seats)
5. **CHG-PW-052:** Buffalo City (BUF — 100 seats)
6. **CHG-PW-053:** Mangaung (MAN — 101 seats)
7. **Phase 2 (MPs and 2029 module):** National Assembly and NCOP members via the PMG API (`/member/`, `/bill/`, `/question_reply/`) and the Register of Members' Interests (existing RFCs CHG-PW-017 and CHG-PW-024, with family items withheld and private third parties masked under the ten watch-site privacy rules).

## Verification

- `uv run pytest -q`
- `uv run pwatch dq` (505 roster rows, 504 active CV profiles, 1 on hold, 0 failures)
- `uv run pwatch render --check`
- `uv run pwatch site build --out _site`
- `uv run pwatch site check _site`
- `review_kit.py` clean (exit 0)

## Rollback

Leave the draft pull request unmerged, or revert the merge commit to pre-change SHA `3cff5b0019fd78f45e3eb29cae3b6432aaeb9966`. Git is the rollback.
