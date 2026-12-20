# CHG-PW-048 — Wave 2 Shared Groundwork (geo key, sitemap.xml, llms.txt, manifest.json)

- **Change ID:** CHG-PW-048
- **Date:** 2026-12-20
- **Type:** Normal-medium
- **Stage:** DEV (draft PR; publishes nothing until merged)
- **Owner GO:** 19 Dec 2026 (share groundwork across all six Watch sites) and 20 Dec 2026 (Wave 2 rollout across all sites), following `watch-directory` tag `geo-v1.0.0` (`5174759ec5e18638d671f523521a4ebffddc5503`).
- **Pre-change `origin/main`:** `25da8124a1a31eb4cfcee4d3fb2d57adae134f20`

## Scope

1. **Common geography key (`geo-ref.lock.json`, `pwatch/geo.py`, schemas, data, `dq`):**
   - Add `geo-ref.lock.json` pinned to `watch-directory` tag `geo-v1.0.0`, commit `5174759ec5e18638d671f523521a4ebffddc5503`, `mdb_vintage: "2021"`.
   - Integrate `mdb_code`, `mdb_vintage`, and canonical 9-code `province_code` (`EC, FS, GP, KZN, LP, MP, NC, NW, WC`; JSON `null` for non-municipal records) into `METRO_SPECS`, `pwatch/roster.py`, and `pwatch/profiles.py` so all future metros inherit them automatically.
   - Tag all 504 active profiles (`joburg-2026`: 269 as `JHB`/`GP`; `cape-town-2026`: 235 as `CPT`/`WC`), both council JSONs, and all 8 CoalitionWatch metros (`JHB`/`GP`, `TSH`/`GP`, `EKU`/`GP`, `CPT`/`WC`, `ETH`/`KZN`, `NMB` -> `NMA`/`EC`, `BUF`/`EC`, `MAN`/`FS`).
   - Add fail-closed validation in `pwatch dq` and `check_coalitions` for missing/invalid `geo-ref.lock.json`, unknown `province_code`, or invalid `mdb_vintage`.
2. **`sitemap.xml`:**
   - Generate deterministic Sitemap 0.9 XML at site root during `pwatch site build` covering all public HTML pages (`/`, `/coalitions/`, `/method/`, `/privacy/`, profile pages) and excluding `404.html`, `changes/`, and raw `data/`.
   - Update `check_site` to validate `sitemap.xml` while keeping `robots.txt` (`Disallow: /`) and `<meta name="robots" content="noindex, nofollow">` strictly enforced.
3. **`llms.txt`:**
   - Generate `llms.txt` at site root during `pwatch site build` with site title, one-line summary, `Status: DRAFT (not indexed; robots.txt Disallow: /; noindex, nofollow)`, `Software: AGPL-3.0. Data and text: CC BY-SA 4.0.`, `Contact: privacy@grokforum.site`, and links to `/method/`, `/privacy/`, `/sitemap.xml`, and `/manifest.json`.
4. **Manifest (`manifest.json`):**
   - Extend site-root `manifest.json` with RFC-WD-006 catalogue fields (`site_id: "politicianwatch"`, `data_as_of`, `cadence_days`, `indexable: false`, `methodology_url`, licences, `contact`, `geo_ref`) while preserving all existing build fields.
5. **Guardrails:**
   - `robots.txt` (`Disallow: /`), per-page `noindex, nofollow`, visible DRAFT banner, `_config.yml` `changes/` exclusion, `itil/changes/`, and the ten shared privacy rules remain intact.

## Rollback

Leave the draft PR unmerged, or revert the merge commit on `main`. Merge and PROD deploy require the owner's named GO on the exact head SHA.
