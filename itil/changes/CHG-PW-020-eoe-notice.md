# CHG-PW-020 — E&OE footer notice

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner instruction on 28 November 2026, relayed by the orchestrator: bias on watch sites is E&OE, subject to source data, methodology is published, report errors and confirmed errors will be retracted; the notice should be on each site. That instruction covers this DEV branch only. |
| Author / builder | author bot |
| Reviewers | two reviewers |
| Change authority | Owner (GO on the exact head to push or merge). Push and merge need a separate owner GO naming the exact head. |
| Type | Standard — low (footer chrome only; no profile facts, no indexing change) |
| Environment | DEV. The publish gate and `PW_PUBLISH_ENABLED` are unchanged. Nothing is deployed. Because nightly publish is already enabled, a later merge GO for this head must also cover the next nightly (or a same-day) publish to `politicianwatch-site`. |
| CIs affected | Site builder (`pwatch/site.py` `page()`), used by every built HTML page (home, privacy, 404, and profile pages). No workflow, CNAME, robots.txt or CSP change. |
| Linked records | CHG-PW-019 (watch-directory footer back-link) is the parent commit of this branch and is not amended. PR #18 (CHG-PW-018) is awaiting merge and is not in this branch. |
| Branch | `politicianwatch-sa` `dev/chg-pw-020-eoe-notice`, stacked on `dev/chg-pw-019-watch-backlink` `399e0fc1520fa314c51852a5493bcabf9eac60eb` |
| Pre-change commit (rollback SHA) | `399e0fc1520fa314c51852a5493bcabf9eac60eb` (CHG-PW-019 on this stack). `origin/main` remains `a365913e6abc43e510135b97f1e18055ff8be8bf`. |
| Numbering | Next free `CHG-PW` number after 019. `itil/changes` on `origin/main` has 001–017. 018 is taken by `dev/chg-pw-018-pdfminer-cve` (PR #18). 019 is taken by `dev/chg-pw-019-watch-backlink`. No other `020` branch was present when this branch was created. |

## No public methodology page (do not invent one)

The owner's wording included "methodology is published" and asked for a link to this site's methodology page if one exists.

A check of the builder and a built site tree at the parent head found **no public methodology (or about) page**:

- `pwatch/site.py` `build_site` emits only `index.html`, `privacy/index.html`, `404.html`, and one page per active profile under `profiles/<slug>/`. There is no `method/`, `methodology/`, or `about/` path, and `extra_pages` adds only profiles.
- A full `pwatch site build` of 269 profiles produced 272 HTML pages in those same locations only (plus `robots.txt`, assets, favicon, `_config.yml`, and `manifest.json`). No methodology file was written.
- Repo `docs/` holds internal notes (roadmap, source notes, ADRs). Those files are not copied onto the public site.

This change therefore **does not invent a methodology page or a methodology link**, and the notice **does not say** that methodology is published. Adding such a page would be a later, separately named change.

The privacy page remains a privacy-and-corrections page, not a methodology page, and is not linked as one.

## What changes

1. **`pwatch/site.py` `page()`.** After the existing footer nav paragraph and before the CHG-PW-019 Watch-directory back-link, append:

   ```html
   <p><abbr title="Errors and omissions excepted">E&amp;OE</abbr>. Findings are subject to the source data. Report errors to <a href="mailto:privacy@grokforum.site">privacy@grokforum.site</a>; confirmed errors will be retracted.</p>
   ```

   The role contact is the existing approved address. The expansion of E&OE is in the `abbr` title. The 019 back-link paragraph is unchanged.

2. **`tests/test_site.py`.** `test_every_page_has_noindex_draft_banner_csp_and_privacy_link` now also requires the exact E&OE paragraph on every built HTML page, and asserts that the page does not claim "Our methodology is published" or link to `/method` or `/methodology`. Existing noindex, DRAFT banner, CSP, privacy-link and 019 back-link assertions stay.

3. **Records.** This RFC, STATUS, and the change log.

## What stays

noindex (`<meta name="robots" content="noindex, nofollow">`), `robots.txt` (`User-agent: *` / `Disallow: /`), the DRAFT banner, CSP, CNAME, DNS, Pages settings, workflows, the publish gate, profile data, collectors, the CHG-PW-019 back-link, and `politicianwatch-site`. No site output is committed. The 019 commit `399e0fc1520fa314c51852a5493bcabf9eac60eb` is not amended.

## POPIA

Chrome only: a disclaimer and a `mailto:` of the existing role contact `privacy@grokforum.site` (already used on the privacy page). No personal details, new profile facts, or new sources are added.

## How to revert

On this branch, revert the implementation commit (this leaves the 019 back-link in place). After a later squash-merge of this change alone: `git revert <squash commit>`. This change does not revert CHG-PW-019.

## Testing (evidence)

Recorded in the STATUS history row and the PR body draft (written outside the repo):

- `uv run pytest -q`: 151 passed in 14.36s. The E&OE assertions were added to an existing test, so the collected count is unchanged.
- `uv run pwatch dq`: pass (270 roster + 269 CV profiles, 1 on hold, 0 failures, 0 warnings, `as_of` 2026-11-28).
- `uv run pwatch render --check`: pass (exit 0).
- `uv run pwatch site build --out <temp> --commit <HEAD>` and `uv run pwatch site check <temp>`: pass. 272 HTML pages (home, privacy, 404, and 269 profiles); every page contained the E&OE notice, the 019 href, and the noindex meta; `robots.txt` was unchanged. The built tree had no methodology page. The site output was not committed.
- `gitleaks detect --log-opts=--all --redact`, `actionlint` and `zizmor --offline` on `nightly.yml`: recorded in the PR body draft (workflow unchanged).
- Review kit on the committed head versus `origin/main` and versus the 019 parent, including the agent-names-file variant.

## Seen, not touched

- STATUS and the change-log outcome for CHG-PW-017 still describe that RFC as awaiting a push GO, even though `origin/main` is `a365913` (PR #17 squash). Those 017 records are left as they stand.
- The CHG-PW-019 commit and branch are not modified or amended.
- PR #18 (CHG-PW-018, dependency pins) is awaiting merge. This stack does not include those pins. A rebase will be needed after it lands; this change does not wait for that merge.
- Indexing policy, robots, DRAFT banner copy, CSP, CNAME, DNS, Pages settings, workflows, and the publish gate.
- The `politicianwatch-site` repository (no publish as part of this change).
- No methodology or about page is added.

## Approval

The owner's instruction as relayed covers this DEV branch only. Push and merge need a separate owner GO naming the exact head.
