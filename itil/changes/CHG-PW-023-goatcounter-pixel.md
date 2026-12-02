# CHG-PW-023 — GoatCounter no-JS traffic pixel and official no-JS SVG badge (DEV)

**Status:** DRAFT — not implemented, not reviewed, not merged, not deployed.
**Environment:** DEV — branch `rfc/CHG-PW-023` (or `dev/chg-pw-023-goatcounter-pixel` if this repo prefers its existing `dev/chg-pw-*` names). This RFC is for later DEV work. Placing the pixel or the visible counter on the live site (politicianwatch.grokforum.site) is PROD and will need CAB plus a quoted owner GO later. This RFC does not write a CAB and does not ask the owner for a GO.
**Pre-change SHA (rollback base):** `5701d1f64619b8295533e9df06d612b1420accda` (`main` of GrokForum/politicianwatch-sa as of 2 Dec 2026, Africa/Johannesburg; CHG-PW-022 preserve licence files during nightly publish).
**Publish-target SHA (GrokForum/politicianwatch-site `main`, unchanged by this RFC):** `0c701125ca42615b74cd87204195f94978e949eb` (nightly publish B20261201T173531Z from politicianwatch-sa `5701d1f6`).
**Date:** 24 Nov 2026 (Africa/Johannesburg); refreshed 29 Nov 2026, again later that day (t873), 30 Nov 2026, and 2 Dec 2026.
**Repo:** https://github.com/GrokForum/politicianwatch-sa (PUBLIC, generator). Live host (unchanged by this RFC): https://politicianwatch.grokforum.site/  (published from GrokForum/politicianwatch-site).

**Why 023:** the 24 Nov draft used CHG-PW-015, then the 27 Nov refresh used **CHG-PW-018**, and the 29/30 Nov GoatCounter draft used **CHG-PW-022** on local branch `rfc/CHG-PW-022`. By 2 Dec 2026 `main` already has CHG-PW-018 (pdfminer CVE pin), CHG-PW-019/020/021 (watch back-link, E&OE notice, and `/method/` page), and **CHG-PW-022** (preserve licence files during nightly publish). This draft is renumbered to the next free id, **CHG-PW-023**.

The live site is **DRAFT, not indexed** (`noindex, nofollow` and `robots.txt` `Disallow: /`). This RFC must not change that.

**Revised 27 Nov 2026 (Africa/Johannesburg), local only, not pushed:** the owner named site code `grokforum` (pixel only).

**Revised 29 Nov 2026 (Africa/Johannesburg), local only, not pushed:** rebased onto current `main` `1b015315`; renumbered off the 018–021 clash; recorded that the account is verified and was tested (test path `/cavus-test`, to be purged before go-live); pixel and visible counter go on the **index page only**, with path `p=/politicianwatch/`; visible line is `visits nnn` from the public counter (t870u, t871u). This is not a CAB and not a live-pixel GO. DEV builds must not point at the production GoatCounter site until that is explicitly agreed. Reviews, CAB and a quoted PROD GO are still required before any live pixel or visible counter. Turning on "Allow adding visitor counts on your website" is an owner GO step at go-live.

**Revised 29 Nov 2026, later the same day (Africa/Johannesburg), local only, not pushed (t873; reviewer follow-up):** the visible counter is GoatCounter's official no-JS `.svg` badge via a plain `<img>`, with GoatCounter's own wording ("Views for this page"); t871u's `visits nnn` line and any JSON fetch are dropped. "No JavaScript is used" stays true. Exact CSP is `img-src` plus `https://grokforum.goatcounter.com` only (no `script-src`, `connect-src`, or `frame-src`). Purging `/cavus-test` is an owner GO step at go-live, like the public-counter setting. The privacy or method page must say the visible badge is fetched from GoatCounter on each home-page view. The badge must not be published until the public-counter setting is on (the image cannot hide a 403). Jekyll/Pages exposure is recorded below, and is fixed in this branch where a `_config.yml` exclude is the safe fix.

**Revised 30 Nov 2026 (Africa/Johannesburg), local only, not pushed:** the owner confirmed that `privacy@grokforum.site` may be published as the contact on every watch site, so a privacy or method page (and the footer) may name it. Rollback must remove the visible badge if GoatCounter's "Allow adding visitor counts on your website" setting is ever turned off.

**Revised 2 Dec 2026 (Africa/Johannesburg), local only, not pushed:** cut a fresh branch `rfc/CHG-PW-023` from current `main` `5701d1f6`; renumbered off the CHG-PW-022 clash (licence-preserve change now on `main`). Publish-target SHA refreshed to politicianwatch-site `0c701125`. Privacy contact remains `privacy@grokforum.site`. This is still not a CAB and not a live-pixel GO.

## Goal

Add a cookie-free, JavaScript-free GoatCounter traffic pixel to the PoliticianWatch **home page only**, widen the shared CSP so `img-src` allows the count pixel and the official SVG badge, show that discreet official "Views for this page" badge in or next to the footer on that same page, and replace the privacy-page sentence that currently says the site uses "no analytics" with an accurate description of this counter (including that the visible badge is fetched from GoatCounter on each home-page view). Use the shared `grokforum` account and endpoint `https://grokforum.goatcounter.com/count`. No `count.js`, no JSON fetch, and no JavaScript. "No scripts" wording on the privacy page stays true.

## Official GoatCounter docs verified (24 Nov 2026, rechecked 29 Nov 2026)

Sources opened, not from memory:

- Pixel (no JavaScript): https://www.goatcounter.com/help/pixel
- Visitor counter (public count, SVG/HTML/PNG/JSON): https://www.goatcounter.com/help/visitor-counter
- Getting started (default is JavaScript): https://www.goatcounter.com/help
- Product / pricing: https://www.goatcounter.com/
- Privacy policy (8 June 2025): https://www.goatcounter.com/privacy
- GDPR notes: https://www.goatcounter.com/help/gdpr
- API sites (one account, many sites): https://www.goatcounter.com/help/api

### Markup (owner constraint: pixel only, no `count.js`)

Official no-JS tracker: a 1×1 GIF from `GET https://MYCODE.goatcounter.com/count`, for example:

```html
<img src="https://grokforum.goatcounter.com/count?p=/SITE-SLUG/" alt="">
```

The `p` query is the page path and must be set in the HTML source (the official pixel page says this explicitly). This RFC sets one path per site, `p=/<site-slug>/`, so the six sites can be told apart in the single `grokforum` GoatCounter account (owner decision 29 Nov 2026, t870u). Optional documented query keys (`t` title, `r` referrer, `s` screen size, `q` campaign, `e` event, `b` bot flag, `rnd` cache buster) are **not** required: the sites send `Referrer-Policy: no-referrer`, and screen size would need script. The distinguishing site slug is in the path.

If a Content-Security-Policy exists, it must allow both the count pixel and the official SVG badge as images from the GoatCounter origin. **Exact CSP rule:** add `https://grokforum.goatcounter.com` to `img-src` only. Do **not** add `script-src`, `connect-src`, or `frame-src` for GoatCounter. The full existing CSP string for this site, with that origin added to `img-src`, is given in Scope.

### Discrepancy with "image pixel, no script"

Official getting-started documents a JavaScript snippet (`count.js` from `gc.zgo.at`) as the default integration, and shows the pixel inside `<noscript>` only as a fallback when the script is also present. Official docs also fully document a standalone no-JS image pixel and a no-JS visitor-counter SVG, PNG, or HTML widget. This RFC follows the owner decision of 29 Nov 2026 (t873): **no GoatCounter script, no `gc.zgo.at`, no `count.js`, no JSON fetch, and no JavaScript at all for this feature.** "No JavaScript is used" (or the site's equivalent wording) stays true.

### One account, several sites

One GoatCounter.com account covers all six watch sites, with the owner-named site code `grokforum` and endpoint `https://grokforum.goatcounter.com/count`. Separate per-site codes, if wanted later, need their own named change. Because the six sites share one code, each site's pixel uses `p=/<site-slug>/` rather than a bare `p=/`.

### Account status (29 Nov 2026)

The `grokforum` account exists, is verified, and was tested on 29 Nov 2026 (Africa/Johannesburg) with a test hit to path `/cavus-test`. Purging that test path from the GoatCounter site, so it does not pollute the public counts, is an **owner GO step at go-live**, like turning on "Allow adding visitor counts on your website". This RFC does not take that step. This is not a CAB and not a GO to put the pixel or the visible badge on a live host. DEV builds must not point at the production GoatCounter site until that is explicitly agreed.

### Free plan

GoatCounter.com "is currently offered for free for reasonable public usage" (personal sites and small-to-medium use; not millions of pageviews a day). Donations are optional. Paying is **out of scope** and needs a later owner GO. The only contact named in the account and in these pages is `privacy@grokforum.site`. Never put the owner's personal mailbox in an RFC, the repo, or the GoatCounter account form.

### What the pixel causes GoatCounter to store (privacy / POPIA)

From the official privacy policy:

- No cookies, localStorage, or other storage in the visitor's browser.
- No IP address or full User-Agent stored in the database; those headers are used to derive aggregates (browser name/version, OS, country-level location, language).
- Counts are stored in separate aggregate tables per day or hour, not as a joinable person profile.
- To count repeat visits, site name + IP + User-Agent is held **in memory for up to 8 hours** and mapped to a random id; that mapping is not written to the database unless "collect individual pageviews" is on.
- "Collect individual pageviews" is **disabled by default** and must stay off.
- Hosted data is on Hetzner servers in Finland and Germany; the service is operated from Ireland. That is a cross-border transfer and must be disclosed on the privacy note.
- Sites may disable collecting some aggregates (for example screen size, which this pixel will not send anyway).

Account-side cookies (login / flash messages) apply only to people who sign in to GoatCounter.com, not to watch-site visitors.

### Visible official SVG badge (owner decision 29 Nov 2026, t873, which replaces the `visits nnn` wording in t871u)

On the same main page only, show GoatCounter's official no-JS counter **SVG badge**, with GoatCounter's own wording ("Views for this page"). Place it small and low-contrast, in the footer or next to it. `no_branding=1` and the documented `style=` query may be used to keep it discreet (official default size is 200×80, or 200×60 with `no_branding`). Do not pass `start` or `end` (those would make a per-period count).

Use a plain `<img>` pointing at the `.svg` URL. Do **not** use the official HTML widget (typically an iframe, which would need `frame-src`), and do not use `.png` or `.json`. There is no JSON fetch and no JavaScript.

Example markup (the path must be exactly the pixel `p=` value, including the leading `/`):

```html
<img src="https://grokforum.goatcounter.com/counter//politicianwatch/.svg?no_branding=1" alt="Views for this page">
```

So `p=/politicianwatch/` becomes `/counter//politicianwatch/.svg`. A trailing-slash mismatch can 404. Official docs: https://www.goatcounter.com/help/visitor-counter (rechecked 29 Nov 2026). Official responses may be cached for up to four hours.

The setting **"Allow adding visitor counts on your website"** defaults to off, to prevent unintentional leaking of data.

**Go-live ordering** (owner GO steps; this RFC does not take them):

1. Owner GO to turn on "Allow adding visitor counts on your website". The SVG badge is an `<img>` and cannot hide a 403; **do not publish the visible badge until this setting is on**.
2. Owner GO to purge the `/cavus-test` test path from the GoatCounter site, so it does not pollute the public counts.
3. CAB plus a quoted PROD GO to place the pixel and the visible badge on the live host.

The home page ships the pixel and the badge together, so neither is published until steps 1 and 3 are done.

**CSP (exact):** `img-src` adds `https://grokforum.goatcounter.com`, which covers both `/count` (pixel) and `/counter/…` (SVG badge). No `script-src`, `connect-src`, or `frame-src` is added for GoatCounter.

The privacy page (or, where the site has no privacy page, the method page) must say that the visible badge is fetched from GoatCounter on each home-page view.

Per-page counters on sub-pages are out of scope. Add them later only if the counts show a sub-page is popular, under a new RFC (t870u).



## GoatCounter site code and path

Owner-named site code (27 Nov 2026, Africa/Johannesburg): `grokforum`. Endpoint: `https://grokforum.goatcounter.com/count`.

This site's slug is `politicianwatch`. The only tracking path is:

`https://grokforum.goatcounter.com/count?p=/politicianwatch/`

The matching public-counter URL is:

`https://grokforum.goatcounter.com/counter//politicianwatch/.svg?no_branding=1`

Do **not** put a pixel or a visible badge on `/privacy/`, `404` pages, profile pages under `/profiles/…`, a later `/method/` page, or any other sub-page.

## Scope — files that change (DEV)

| Path | Change |
|---|---|
| `pwatch/site.py` | Set `CSP` to exactly `default-src 'none'; style-src 'self'; img-src 'self' https://grokforum.goatcounter.com; base-uri 'none'; form-action 'none'` (today it is the same string with `img-src 'self'` only). Do not add `script-src`, `connect-src`, or `frame-src`. In `page()`, add the no-JS pixel with `p=/politicianwatch/` and the official SVG badge as a plain `<img src="https://grokforum.goatcounter.com/counter//politicianwatch/.svg?no_branding=1" alt="Views for this page">` (optional discreet `style=`) **only when rendering the home page** (canonical path `/`). Other pages may inherit the widened `img-src` but must not get the pixel or the badge. In `privacy_body()`, rewrite section 6 ("What the site does not do"): keep "no cookies", "no forms", "no accounts", "no scripts", and the draft noindex sentence; replace "no analytics and no trackers" with a short, accurate account of the GoatCounter image pixel and official SVG badge on the home page, and state that the visible badge is fetched from GoatCounter on each home-page view (aggregates, no visitor cookies, no IP in the GoatCounter database, 8-hour in-memory IP/User-Agent, individual pageviews off, public-counter setting used to display the badge, hosting in Finland and Germany, operator in Ireland). Contact remains `privacy@grokforum.site`. |
| `pwatch/site.py` `check_page()` / `check_site()` | Today the scan requires a CSP with `default-src 'none'` and a privacy link. Keep those; also require the pixel and official SVG badge on the home page only, forbid them elsewhere, forbid a GoatCounter `count.js` script, and require the exact CSP string above. |
| Tests under `tests/` that build or scan the site | Update any pinned CSP string and any assertion that the privacy page says "no analytics". Add coverage for the home-page pixel and official SVG badge, their absence on other pages, the privacy-page sentence that the badge is fetched from GoatCounter on each home-page view, and unchanged noindex/robots. |
| `itil/changes/CHG-PW-023-goatcounter-pixel.md` | This RFC. |
| `STATUS.md` | Implementation row when the code change is made. |

The later publish to GrokForum/politicianwatch-site is PROD and is not done by this RFC. Do not hand-edit the site repo as the lasting change. Parked CHG-PW-019 / 020 / 021 work is out of scope; rebase this branch if those land first, and do not take those ids.

## What stays

- `noindex, nofollow` on every page and `robots.txt` `Disallow: /`.
- DRAFT banner, profile content, fact labels, right-of-reply wording, and the rest of the privacy page (sections 1–5 and 7–10).
- No GoatCounter `count.js`, no `gc.zgo.at`. Public pages stay script-free. "No scripts" on the privacy page stays true.
- `Referrer-Policy: no-referrer`.
- Role contact `privacy@grokforum.site` only.

## Out of scope

Implementation in this draft; review or merge; paying for GoatCounter; the go-live owner GOs in the ordering section above (public-counter setting, `/cavus-test` purge, CAB + PROD GO); DNS; live HTML edits; changing robots or indexing; per-page counters on sub-pages (new RFC later, only if a sub-page is popular); parked CHG-PW-019 / 020 / 021 work.

## POPIA / privacy

Same processing as the shared docs section. The public counter, once enabled, exposes the cumulative visit total for `p=/politicianwatch/`. Update the privacy page so it does not claim "no analytics" after the pixel is added. Leave individual pageviews off. popia-review on the built site before publish: public-role facts only; the only email is `privacy@grokforum.site`; no keys or account ids.

Owner decision, 30 Nov 2026 (Africa/Johannesburg): `privacy@grokforum.site` may be published as the contact on every watch site. Naming it on a privacy page, a method page, or in the footer is intended and allowed. It remains the only email these pages may name. Never publish the owner's personal mailbox, or any key, token, or account id.

## robots / noindex

Unchanged. The site stays noindex with `Disallow: /`. The pixel still fires for human visitors and may be requested by crawlers (official bot-count caveat).

## Success proof (DEV)

- The usual PoliticianWatch test run passes.
- The home page has one GoatCounter count `<img>` with `p=/politicianwatch/` and one official SVG badge `<img>` (`/counter//politicianwatch/.svg`, optional `no_branding=1` / discreet `style=`), no `count.js`, and no script. CSP is exactly `default-src 'none'; style-src 'self'; img-src 'self' https://grokforum.goatcounter.com; base-uri 'none'; form-action 'none'`.
- Other built HTML pages (privacy, 404, profiles, and a method page if present) have **no** count pixel and **no** visible badge.
- Privacy page describes this home-page counter and states that the visible badge is fetched from GoatCounter on each home-page view; noindex and `Disallow: /` unchanged.
- No secrets or personal mailbox in the diff. The public site code `grokforum` may appear.
- popia-review: PASS.

## Rollback

Rollback is git. Do not make `.bkp` files.

- Before merge: close the branch or pull request; `main` is unchanged.
- After merge, before publish: revert the merge commit on the code repo.
- After a PROD publish (only once CAB and a quoted owner GO exist): revert the publish commit in the site repo (and the generator commit if it would republish the pixel) to the pre-change SHA recorded above, or to the revert of the implementation commit, and republish that tree.

- If the GoatCounter setting "Allow adding visitor counts on your website" is ever turned off after the badge is live, rollback must remove the visible badge from the published home page and republish. Git remains the mechanism (revert to the pre-change SHA, or a forward commit that drops the badge `<img>`). The badge is an `<img>` and cannot hide a 403. A full rollback of this RFC also removes the count pixel, which this change ships together with the badge.

Success of a later rollback drill belongs in a CAB, which this RFC does not write.

## Seen, not touched

Unrelated dead code, already-merged CHG-PW-018 through CHG-PW-022 work, content, DRAFT banners, fact labels, and profile data are left alone. This RFC does not change robots.txt or `noindex` / `index` metas. It does not turn on the public-counter setting, and it does not put keys, tokens, account ids, or any personal mailbox in the tree.


## Pages / Jekyll exposure (checked 29 Nov 2026)

This repo (politicianwatch-sa) is the generator, not the GitHub Pages source. It has no `_config.yml` and no `.nojekyll`. This RFC file lives under `itil/changes/` and is not published from this repo. The publish target is GrokForum/politicianwatch-site; the generator writes a `_config.yml` there that currently excludes only `README.md`. Do not copy this RFC or `itil/` into the site repo. If a later publish ever added those paths, they would need a Jekyll exclude (or equivalent) first.

## Approval

| Role | Name | Commit approved | Date | Result |
|---|---|---|---|---|
| Author | (DEV implementation, later) | | | |
| Reviewer | | | | |
| Second reviewer | | | | |
