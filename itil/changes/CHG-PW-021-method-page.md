# CHG-PW-021 — Public method page

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner instruction on 28 November 2026, relayed by the orchestrator: add a public method page that describes only what the site actually does, and link it from the E&OE notice and the footer nav. That instruction covers this DEV branch only. |
| Author / builder | author bot |
| Reviewers | two reviewers |
| Change authority | Owner (GO on the exact head to push or merge). Push and merge need a separate owner GO naming the exact head. |
| Type | Standard — low (site chrome and one new static page; no profile facts or indexing change) |
| Environment | DEV. The publish gate and `PW_PUBLISH_ENABLED` are unchanged. Nothing is deployed. Because nightly publish is already enabled, a later merge GO for this head must also cover the next nightly (or a same-day) publish to `politicianwatch-site`. After that publish, live-check will require the method page and the `/method/` link. |
| CIs affected | Site builder (`pwatch/site.py`), site check, tests, and the live-check fallback page list. No workflow, CNAME, robots.txt or CSP change. |
| Linked records | Parent commit is CHG-PW-020 `7e6ec0a6955c3c02e6e45f9ffb7724c486c575fb`, which itself sits on CHG-PW-019 `399e0fc1520fa314c51852a5493bcabf9eac60eb`. Those commits are not amended. PR #18 (CHG-PW-018) is awaiting merge and is not in this branch. |
| Branch | `politicianwatch-sa` `dev/chg-pw-021-method-page`, stacked on `dev/chg-pw-020-eoe-notice` `7e6ec0a6955c3c02e6e45f9ffb7724c486c575fb` |
| Pre-change commit (rollback SHA) | `7e6ec0a6955c3c02e6e45f9ffb7724c486c575fb` (CHG-PW-020 on this stack). `origin/main` remains `a365913e6abc43e510135b97f1e18055ff8be8bf`. |
| Numbering | Next free `CHG-PW` number after 020. `itil/changes` on `origin/main` has 001–017. 018 is taken by PR #18, 019 and 020 by the parent commits on this stack. No other `021` branch was present when this branch was created. |

## What changes

1. **`pwatch/site.py`.** `build_site` writes `method/index.html` from `method_body()`. Every page is still wrapped by `page()`, so the method page has the same noindex meta, DRAFT banner, CSP and footer as the rest of the site. The footer nav adds a Method link (`href="/method/"`, the same root-relative pattern as `/privacy/`, which resolves correctly from nested profile pages). The E&OE notice adds the sentence "Our methodology is published on the method page," with that same href.

2. **Site check and live check.** `check_site` fails if `method/index.html` is missing or does not contain the "How profiles are built" heading. `check_page` fails if a page has no `href="/method/"`. The live-check fallback list (used only when a live manifest is missing) now includes `method/index.html`. When a manifest is present, the method page is already included because it is in `manifest.pages`.

3. **Tests.** Existing every-page tests now require `method/index.html`, the `/method/` href (and that it URL-joins to `/method/` from each page path), and the updated E&OE paragraph. New tests cover method-page wording and noindex, and that `check_site` fails when the method page is removed. The live-check page-count expectation includes the new page (3 chrome pages plus profiles, 404 excluded as before).

4. **Records.** This RFC, STATUS, and the change log.

## Method page contents and sources

The public page does not cite file paths. The wording is drawn only from existing records, as follows.

- **Scope.** Pilot is the City of Johannesburg councillors elected on 4 November 2026, as gazetted; the site is a draft; it aims to be a neutral, sourced public-role register and is not linked to any party, the Electoral Commission or any council. Sources: README, the privacy page (`privacy_body()`), STATUS.
- **Sources.** IEC and Government Gazette as primary; Johannesburg 2026 roster from Gazette 55741 (13 November 2026); City of Johannesburg official statements and newsroom; facts not yet in an official source are left Unknown and are not guessed; court judgments from official court records; SAFLII consulted by hand only and never fetched automatically; established news media can support a Reported fact; a public source list records domains and tiers; ElectionSePush may be linked and is not scraped or reused. Sources: README, `docs/allowed-sources.md`, `data/sources.json` (including `esp.info` as `link_only` and `saflii.org` as hand-only), `pwatch/settings.py` (`GAZETTE_NUMBER`, gazette date), CHG-PW-014 (offices stay Unknown when unpublished), the privacy page. The planning packet states the same ElectionSePush linking rule; the repo records are the ones used.
- **How profiles are built.** CV-style public-role record (gazetted name and seat, party, council, public offices, career, education, court matters and reported allegations about public life); the six evidence labels and their meanings; dated source links except on Unknown and Withheld (POPIA); visible placeholders for gaps; the two-detail match rule before linking a court or news item; "Right of reply: pending" on adverse items until a reply is recorded. Sources: `schemas/profile.schema.json`, `pwatch/site_profiles.py`, `pwatch/dq.py` / `pwatch/profiles.py` (identity check), `pwatch/ror.py`, the privacy page. Label wording matches the privacy page, which is already public.
- **Updates.** Nightly run at 01:30 UTC (03:30 SAST, as commented in the workflow); it runs tests, the data-quality gate, a render check, a site build and a site check; publish copies a successful build only when the run is on `main` and the publish flag is on, otherwise the night records a live check and publishes nothing. Source: `.github/workflows/nightly.yml` (cron `30 1 * * *`, job steps, publish `if`). The page does not claim that the live site is updated every night, because publish is gated.
- **Neutrality, limits and corrections.** Factual tone; public role only; the list of personal details the site never publishes; E&OE and dependence on source data; confirmed errors will be retracted; corrections via `privacy@grokforum.site`, with a link to `/privacy/`. Sources: the privacy page, README, the schema description, CHG-PW-020.

## What stays

noindex (`<meta name="robots" content="noindex, nofollow">`), `robots.txt` (`User-agent: *` / `Disallow: /`), the DRAFT banner, CSP, CNAME, DNS, Pages settings, workflows, the publish gate, profile data, collectors, the CHG-PW-019 back-link, and `politicianwatch-site`. No site output is committed. The 019 and 020 commits are not amended.

## POPIA

The new page restates already-public rules (public role only, what is never published, the role contact already used on the privacy page and in the E&OE notice). No personal details, new profile facts, or names of private people are added.

## How to revert

On this branch, revert the implementation commit (the 019 back-link and the 020 E&OE notice without the methodology sentence stay). After a later squash-merge of this change alone: `git revert <squash commit>`. This change does not revert CHG-PW-019 or CHG-PW-020.

## Testing (evidence)

Recorded in the STATUS history row and the PR body draft (written outside the repo):

- `uv run pytest -q`: 154 passed in 13.76s (two new tests and one extra fail-closed mutation; collected count was 151 before this change).
- `uv run pwatch dq`: pass (270 roster + 269 CV profiles, 1 on hold, 0 failures, 0 warnings, `as_of` 2026-11-28).
- `uv run pwatch render --check`: pass (exit 0). No render change was required.
- `uv run pwatch site build --out <temp> --commit <HEAD>` and `uv run pwatch site check <temp>`: pass. 273 HTML pages (home, privacy, method, 404, and 269 profiles); every page contained `href="/method/"`, the "Our methodology is published" sentence, and the noindex meta; `robots.txt` was unchanged; `method/index.html` was present and noindexed. The site output was not committed.
- `gitleaks detect --log-opts=--all --redact`, `actionlint` and `zizmor --offline` on `nightly.yml`: recorded in the PR body draft (workflow unchanged).
- Review kit on the committed head versus `origin/main` and versus the 020 parent, including the agent-names-file variant.

## Seen, not touched

- STATUS and the change-log outcome for CHG-PW-017 still describe that RFC as awaiting a push GO. Those records are left as they stand.
- The CHG-PW-019 and CHG-PW-020 commits and branches are not modified or amended.
- PR #18 (CHG-PW-018) is awaiting merge. This stack does not include those pins. A rebase will be needed after it lands.
- Indexing policy, robots, DRAFT banner copy, CSP, CNAME, DNS, Pages settings, workflows, and the publish gate.
- The `politicianwatch-site` repository (no publish as part of this change).
- The full outlet-by-outlet source list is not copied onto the method page (the page describes the primary sources, the news-media rule, ElectionSePush and SAFLII, and that a public source list records domains and tiers).
- Internal change process, reviewer roles, and future modules (national watch-list, 2029, pay context) are not described on the page.

## Approval

The owner's instruction as relayed covers this DEV branch only. Push and merge need a separate owner GO naming the exact head.
