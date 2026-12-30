"""Static draft site for politicianwatch.grokforum.site (CHG-PW-006; profiles CHG-PW-007).

`build_site` writes a plain static site (HTML, CSS, and one same-origin health-line script) into an output
directory. That directory is what a publish would copy into the public `politicianwatch-site`
repository; nothing here publishes anything.

Every page carries:
- the robots `noindex, nofollow` meta (robots.txt is `Disallow: /`);
- a visible DRAFT banner with a link to the privacy page;
- a meta Content-Security-Policy (same-origin styles, images, and one self-hosted script).

GitHub Pages cannot set response headers, so an `X-Robots-Tag` header is not possible on this
host; robots.txt plus the per-page meta are the controls (recorded in the CHG-PW-006 RFC).

`check_site` re-reads a built directory and returns failures; `pwatch site check` exits 2 on any.
"""

from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from pwatch import health_line as H
from pwatch.geo import load_geo_ref_lock

ASSETS_DIR = Path(__file__).resolve().parent / "site_assets"

SITE_ID = "politicianwatch"
SITE_NAME = "PoliticianWatch SA"
SITE_URL = "https://politicianwatch.grokforum.site"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
LICENCE_LINE = "Software: AGPL-3.0. Data and text: CC BY-SA 4.0."
LLMS_DRAFT_STATUS = "Status: DRAFT (not indexed; robots.txt Disallow: /; noindex, nofollow)"
WATCH_DIRECTORY_URL = "https://watch.grokforum.site/"
WATCH_BACKLINK = (
    f'<p><a href="{WATCH_DIRECTORY_URL}">Part of the Watch network — watch.grokforum.site</a></p>'
)
PRIVACY_EMAIL = "privacy@grokforum.site"
METHOD_PATH = "/method/"
COALITIONS_PATH = "/coalitions/"
UPDATES_PATH = "/updates/"
EOE_NOTICE = (
    f'<p><abbr title="Errors and omissions excepted">E&amp;OE</abbr>. '
    f"Findings are subject to the source data. "
    f'Our methodology is published on the <a href="{METHOD_PATH}">method</a> page. '
    f'Report errors to <a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>; '
    "confirmed errors will be retracted.</p>"
)
RESPONSIBLE_PARTY = "GrokForum"
INFO_REGULATOR_URL = "https://inforegulator.org.za/"

ROBOTS_TXT = "User-agent: *\nDisallow: /\n"
ROBOTS_META = '<meta name="robots" content="noindex, nofollow">'
CSP = (
    "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' https://grokforum.goatcounter.com; "
    "base-uri 'none'; form-action 'none'"
)
GC_PIXEL_SRC = "https://grokforum.goatcounter.com/count?p=/politicianwatch/"
GC_BADGE_SRC = "https://grokforum.goatcounter.com/counter//politicianwatch/.svg?no_branding=1"
GC_PIXEL_IMG = f'<img src="{GC_PIXEL_SRC}" alt="">'
GC_BADGE_IMG = f'<img src="{GC_BADGE_SRC}" alt="Views for this page">'
GC_HOME_MARKUP = f"<p>{GC_PIXEL_IMG}{GC_BADGE_IMG}</p>"
CSP_META = f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
DRAFT_MARK = "DRAFT."
DRAFT_BANNER = (
    '<div class="draft" role="note"><p><strong>DRAFT.</strong> This site is an unfinished draft. '
    "Profiles cover elected representatives' public role only. Every item shows an evidence label; "
    'every item except an Unknown one links a dated source. <a href="/privacy/">Privacy and corrections</a></p></div>'
)
# Jekyll (GitHub Pages "legacy" build) would otherwise turn README.md into a page without the
# noindex meta. HTML files without front matter are copied unchanged.
JEKYLL_CONFIG = "# Exclude repository documentation and tests from the website.\nexclude:\n  - README.md\n  - changes/\n  - tests/\n"
JEKYLL_CONFIG += "  - .github/\n"
SAST = timezone(timedelta(hours=2))

# Rough personal-information patterns for the fail-closed scan of built pages.
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SA_PHONE_RE = re.compile(r"(?<!\d)(?:\+27|0)[1-8]\d(?:[ -]?\d){7}(?!\d)")
SA_ID_RE = re.compile(r"(?<!\d)\d{13}(?!\d)")


def page(title: str, body: str, *, canonical_path: str, build_id: str | None = None,
         data_refreshed: datetime | None = None, cadence: str = H.DEFAULT_CADENCE,
         grace_hours: int = H.DEFAULT_GRACE) -> str:
    """Full HTML page with the DRAFT banner, health line, noindex meta, CSP and footer."""
    stamp = f" · Build {escape(build_id)}" if build_id else ""
    if data_refreshed is None:
        data_refreshed, cadence, grace_hours = H.load_refresh()
    health = H.markup(data_refreshed, cadence=cadence, grace_hours=grace_hours)
    return "\n".join(
        [
            "<!doctype html>",
            '<html lang="en-ZA">',
            "<head>",
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            ROBOTS_META,
            CSP_META,
            '<meta name="referrer" content="no-referrer">',
            '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
            '<link rel="stylesheet" href="/assets/site.css">',
            H.script_tag(),
            f"<title>DRAFT · {escape(title)} · {SITE_NAME}</title>",
            f'<link rel="canonical" href="{SITE_URL}{canonical_path}">',
            "</head>",
            "<body>",
            '<a class="skip" href="#main">Skip to content</a>',
            DRAFT_BANNER,
            health,
            '<main id="main">',
            body,
            "</main>",
            f'<footer><p>{SITE_NAME} (draft) · <a href="/">Home</a> · '
            f'<a href="{COALITIONS_PATH}">Coalitions</a> · '
            f'<a href="{UPDATES_PATH}">Weekly updates</a> · '
            f'<a href="{METHOD_PATH}">Method</a> · '
            f'<a href="/privacy/">Privacy and corrections</a>{stamp}</p>'
            f"{WATCH_BACKLINK}"
            f"<p>{LICENCE_LINE}</p>"
            f"{EOE_NOTICE}"
            f"{GC_HOME_MARKUP if canonical_path == '/' else ''}</footer>",
            "</body>",
            "</html>",
            "",
        ]
    )


def privacy_body() -> str:
    mail = f'<a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>'
    return f"""<h1>Privacy and corrections</h1>
<p><a href="/">Back to {SITE_NAME}</a></p>

<section id="what">
<h2>1. What this site is</h2>
<p>{SITE_NAME} is a draft register of South Africa's elected representatives. It starts with the councillors of the City of Johannesburg elected on 4 November 2026. It aims to be neutral and sourced. It is not linked to any political party, the Electoral Commission or any council.</p>
</section>

<section id="data">
<h2>2. What it shows</h2>
<p>It shows information about a representative's <strong>public role only</strong>: the name and seat as published in the Government Gazette, party, council, public offices held, career and education as publicly reported, and court matters or reported allegations that concern their public life.</p>
<p>It uses official public records (such as the Government Gazette, the Electoral Commission, the City of Johannesburg and court judgments) and established news media. Every item shows one of these evidence labels. Every item except an Unknown one also links to its source with a date. Unknown means we have found no allowed source yet, so we state no fact about it. A Withheld (POPIA) item is held back because its only source carries personal details, and the fact value is not shown:</p>
<ul>
<li><strong>Confirmed</strong>: shown in an official or primary record.</li>
<li><strong>Reported</strong>: reported by established news media or stated by a party.</li>
<li><strong>Alleged</strong>: an allegation or charge that no court has decided. An allegation is not a finding.</li>
<li><strong>Disputed</strong>: sources conflict, or a finding was challenged or set aside.</li>
<li><strong>Unknown</strong> means we have found no allowed source yet, so we state no fact about it.</li>
<li><strong>Withheld (POPIA)</strong>: a source exists but carries personal details, so the fact value is not shown. Under rule 8, the source link is kept and only our link text is masked, to the outlet and date.</li>
</ul>
<p>The Coalitions page lists the public offices that councillors hold in the eight metropolitan municipalities and the parties that govern together. It uses its own five labels (Proven, Established, Alleged, Disputed and Not established), described on the <a href="/method/#coalitions">method</a> page. It carries the same limits: public role only, with a dated source on every item except a Not established one.</p>
</section>

<section id="never">
<h2>3. What it never shows</h2>
<p>The site never publishes home addresses, identity numbers, personal phone numbers or personal e-mail addresses, family members who are not public figures, or health information. It does not profile private individuals.</p>
</section>

<section id="reply">
<h2>4. Allegations and right of reply</h2>
<p>Court matters and allegations come only from court records or established news reporting, and carry their label. A news report or a court record is linked to a representative only when at least two details match. Each representative concerned will be offered a right of reply. Until a reply is recorded, the item shows "Right of reply: pending".</p>
</section>

<section id="purpose">
<h2>5. Purpose and basis</h2>
<p>The purpose is public accountability: to help people see who represents them and what the public record says about their public role.</p>
<p>The lawful basis is the processing of information about public office-bearers' public role that is already in public records or published by the media, for this accountability purpose.</p>
</section>

<section id="not">
<h2>6. What the site does not do</h2>
<p>The site uses no cookies. It has no forms and no accounts. It uses one self-hosted script that only shows how fresh the page is; it makes no network calls and sets no cookies or storage; the date shows without it. The home page uses a cookie-free, JavaScript-free GoatCounter image pixel and GoatCounter's official "Views for this page" SVG badge. The visible badge is fetched from GoatCounter on each home-page view. GoatCounter stores aggregates only (browser, operating system, country-level location, language, and path counts). It does not store IP addresses in its database. IP address and User-Agent are held in memory for eight hours to count unique visits. Individual pageviews are turned off. The public-counter setting is used to display the badge. GoatCounter is hosted in Finland and Germany, and the operator is in Ireland. While it is a draft, it asks search engines not to index it.</p>
</section>

<section id="corrections">
<h2>7. Corrections, replies and removal</h2>
<p>To ask for a correction or a removal, or to send a reply to an item, e-mail {mail}.</p>
<p>Please give the page link and the item you mean. Do not send identity numbers, phone numbers or home addresses.</p>
</section>

<section id="retention">
<h2>8. How long information stays</h2>
<p>Each build replaces the pages. Earlier versions stay in the site's public version history.</p>
</section>

<section id="responsible">
<h2>9. Who is responsible</h2>
<p>The responsible party is {RESPONSIBLE_PARTY}. Contact: {mail}.</p>
</section>

<section id="rights">
<h2>10. Your rights</h2>
<p>You can ask whether we hold information about you, and ask for a copy of it, by e-mail to {mail}.</p>
<p>You can ask for a correction of your information, or object to its processing, by e-mail to {mail}.</p>
<p>You can also complain to the <a href="{INFO_REGULATOR_URL}">Information Regulator (South Africa)</a>.</p>
</section>

<section id="privacy-rules">
<h2>Privacy rules</h2>
<ol>
<li>Politicians, officials and very public figures are named in their public role, with sources, even when they're accused or caught up in a scandal over public funds. The same rule applies on every site.</li>
<li>People convicted by a court may be named.</li>
<li>Private people who are accused, arrested or out on bail get initials or a description, like "a man, 34". Junior police officers count as private people here.</li>
<li>Children are never named and their school is never given, whether they're a victim, a witness or accused, living or dead. We only link the article.</li>
<li>Dead adults may be named the way the source names them.</li>
<li>Places stay at town or police-station level, with no suburb, village, street, farm name or mall.</li>
<li>Private people are never doxxed. That means no home address, phone, email, ID number, account details or family members.</li>
<li>Source links are always kept and never dropped. If a link's address or headline breaks these rules, only our link text changes, to the outlet and date.</li>
<li>Claims stay marked Alleged until they're proven or a court rules, and every fact has a source.</li>
<li>Anything naming a private person gets a privacy review before it's published. Corrections and removal requests go to privacy@grokforum.site.</li>
</ol>
</section>"""


def method_body() -> str:
    mail = f'<a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>'
    return f"""<h1>Method</h1>
<p><a href="/">Back to {SITE_NAME}</a></p>
<p>This page describes how {SITE_NAME} is put together. It covers only what the published site actually does.</p>

<section id="scope">
<h2>1. Scope</h2>
<p>The site currently covers councillors elected on 4 November 2026 in the City of Johannesburg, the City of Cape Town, the City of Tshwane, the City of Ekurhuleni and eThekwini Municipality, as published in the Government Gazette, and is expanding across South Africa's remaining metropolitan municipalities. The site is a draft. It aims to be a neutral, sourced register of elected representatives in their public role. It is not linked to any political party, the Electoral Commission or any council.</p>
</section>

<section id="sources">
<h2>2. Sources</h2>
<p>Primary sources are the Electoral Commission (IEC) and the Government Gazette. The 2026 metropolitan councillor rosters are taken from Government Gazette 55741 (13 November 2026).</p>
<p>City of Johannesburg official statements and newsroom pages are used for council information. If an official source has not yet published a fact, it is left Unknown. Nothing is guessed.</p>
<p>Court judgments are taken from official court records. SAFLII is consulted by hand only and is never fetched automatically.</p>
<p>Established news media can support a Reported fact. A public source list records which domains may be used, and at what tier.</p>
<p>ElectionSePush may be linked. It is not scraped, and its data is not reused.</p>
</section>

<section id="profiles">
<h2>3. How profiles are built</h2>
<p>Each profile is a CV-style public-role record. It can include the gazetted name and seat, party, council, public offices, career and education, and court matters or reported allegations that concern the person's public life.</p>
<p>Every item shows one of these evidence labels:</p>
<ul>
<li><strong>Confirmed</strong>: shown in an official or primary record.</li>
<li><strong>Reported</strong>: reported by established news media or stated by a party.</li>
<li><strong>Alleged</strong>: an allegation or charge that no court has decided. An allegation is not a finding.</li>
<li><strong>Disputed</strong>: sources conflict, or a finding was challenged or set aside.</li>
<li><strong>Unknown</strong> means we have found no allowed source yet, so we state no fact about it. Gaps are shown as visible placeholders.</li>
<li><strong>Withheld (POPIA)</strong>: a source exists but carries personal details, so the fact value is not shown. Under rule 8, the source link is kept and only our link text is masked, to the outlet and date.</li>
</ul>
<p>Every item except an Unknown one also links to its source with a date.</p>
<p>A news report or a court record is linked to a representative only when at least two details match.</p>
<p>Each representative concerned will be offered a right of reply. Until a reply is recorded, an adverse item shows "Right of reply: pending".</p>
</section>

<section id="updates">
<h2>4. How the site is updated</h2>
<p>A scheduled weekly run starts at 09:00 UTC (11:00 SAST) on Monday. Information is checked for quality before it appears here.</p>
<p>If a check fails, the site keeps its previous version.</p>
</section>

<section id="limits">
<h2>5. Neutrality, limits and corrections</h2>
<p>The site uses a factual tone. Profiles cover a representative's public role only. The site never publishes home addresses, identity numbers, personal phone numbers or personal e-mail addresses, family members who are not public figures, or health information.</p>
<p><abbr title="Errors and omissions excepted">E&amp;OE</abbr>. Findings are subject to the source data. Confirmed errors will be retracted.</p>
<p>To report an error or ask for a correction, e-mail {mail}. Please give the page link and the item you mean. Do not send identity numbers, phone numbers or home addresses. See also <a href="/privacy/">Privacy and corrections</a>.</p>
</section>

<section id="coalitions">
<h2>6. Coalitions and mayoral teams</h2>
<p>The <a href="{COALITIONS_PATH}">Coalitions</a> page records, for South Africa's eight metropolitan municipalities, who holds the executive mayor, deputy mayor, speaker and chief whip offices, which parties govern together, and the mayoral team where one has been announced. It covers public offices and public roles only.</p>
<p>Seats come from the Electoral Commission's seat calculation for each council. Office-bearers and arrangements come from official municipal statements where they exist and from established news media otherwise. A public claim about someone's education or experience is shown only as the claim that was made, with its source, and is not treated as checked unless a primary record was seen.</p>
<p>Every item on that page shows one of five labels. These five labels belong to the Coalitions page. Profile pages use their own six labels, and the two sets are not converted into each other.</p>
<ul>
<li><strong>Proven</strong>: direct primary evidence was checked, such as an official record (an IEC seat calculation or a City statement).</li>
<li><strong>Established</strong>: at least two independent mainstream outlets agree and no primary record was seen.</li>
<li><strong>Alleged</strong>: asserted by one source, by unnamed sources or by a party, and not independently confirmed.</li>
<li><strong>Disputed</strong>: credible sources conflict. The conflict is written next to the item.</li>
<li><strong>Not established</strong>: not enough evidence, not yet announced or not yet found. Nothing is guessed.</li>
</ul>
<p>A label may be lower than the evidence supports; it is never higher. Every item except a Not established one links a dated source. An item that attributes a negative claim to a named person shows "Right of reply: pending" until a reply is recorded. The page is updated periodically, so it can lag the news.</p>
</section>"""


def not_found_body() -> str:
    return """<h1>Page not found</h1>
<p>There is no page at this address.</p>
<ul>
<li><a href="/">Go to the home page</a></li>
<li><a href="/coalitions/">Coalitions and mayoral teams</a></li>
<li><a href="/privacy/">Privacy and corrections</a></li>
</ul>"""


def placeholder_index_body() -> str:
    return f"""<h1>{SITE_NAME}</h1>
<p>Neutral, sourced public profiles of South Africa's elected representatives, starting with the City of Johannesburg councillors elected on 4 November 2026.</p>
<p><strong>Coming soon.</strong> Draft profiles are being reviewed before they appear here.</p>
<p><a href="/coalitions/">Coalitions and mayoral teams</a> (draft): who holds the council offices in the eight metros.</p>
<p><a href="/updates/">Weekly updates</a> (draft): weekly checks of council, coalition and office-bearer news.</p>"""


def index_body(profiles: list[tuple[Path, dict[str, Any]]] | None) -> str:
    """Home page: the profile list (CHG-PW-007), or the labelled placeholder when there are none."""
    if not profiles:
        return placeholder_index_body()
    from pwatch.site_profiles import index_body as profiles_index

    return profiles_index(profiles, SITE_NAME)


def extra_pages(profiles: list[tuple[Path, dict[str, Any]]] | None) -> dict[str, tuple[str, str]]:
    """Pages beyond the fixed ones: {relative path: (title, body)}. One page per active profile."""
    from pwatch.site_profiles import profile_body, profile_path

    return {profile_path(d["slug"]): (str(d["name"]["value"]), profile_body(d)) for _, d in profiles or []}


def _cadence_days(cadence: str) -> int:
    return {"daily": 1, "weekly": 7, "monthly": 30}.get(cadence.strip().lower(), 7)


def render_sitemap(pages: dict[str, tuple[str, str]], *, lastmod: str) -> str:
    """Standard Sitemap 0.9 XML for public HTML pages (excludes 404.html, changes/, data/)."""
    urls: list[str] = []
    for rel in sorted(pages):
        norm = rel.lstrip("/")
        if norm == "404.html" or norm.startswith("changes/") or norm.startswith("data/"):
            continue
        if not norm.endswith(".html"):
            continue
        canonical = "/" + norm.removesuffix("index.html")
        urls.append(f"{SITE_URL}{canonical}")
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<urlset xmlns="{SITEMAP_NS}">']
    for loc in sorted(set(urls)):
        lines.append("  <url>")
        lines.append(f"    <loc>{escape(loc)}</loc>")
        lines.append(f"    <lastmod>{escape(lastmod)}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def render_llms_txt() -> str:
    """Machine-readable site summary at /llms.txt (CHG-PW-048, owner GO t1357u)."""
    lock = load_geo_ref_lock()
    return (
        f"# {SITE_NAME}\n\n"
        "> Neutral, sourced public-role profiles of South Africa's elected representatives and "
        "CoalitionWatch records for the eight metropolitan municipalities. Every fact carries an "
        "evidence label and dated source link; placeholders mark gaps.\n\n"
        f"- {LLMS_DRAFT_STATUS}\n"
        f"- Licence: {LICENCE_LINE} Closed or proprietary use requires a written agreement "
        "(see COMMERCIAL.md). Official and third-party source material remains under its own terms.\n"
        "- Static HTML with one same-origin health-line script. Drafts are labelled. "
        "Findings are subject to the source data (E&OE).\n"
        f"- Contact: {PRIVACY_EMAIL}\n\n"
        "## Key pages\n\n"
        f"- Home: {SITE_URL}/\n"
        f"- Coalitions and mayoral teams: {SITE_URL}{COALITIONS_PATH}\n"
        f"- Weekly updates: {SITE_URL}{UPDATES_PATH}\n"
        f"- Methodology: {SITE_URL}{METHOD_PATH}\n"
        f"- Privacy and corrections: {SITE_URL}/privacy/\n"
        f"- Sitemap: {SITE_URL}/sitemap.xml\n\n"
        "## Machine-readable endpoints\n\n"
        f"- Site manifest: {SITE_URL}/manifest.json\n"
        f"- Watch network dataset catalogue: {WATCH_DIRECTORY_URL}data/index.json\n"
        f"- Shared SA geography key ({lock['tag']}, mdb_vintage {lock['mdb_vintage']}): "
        f"{WATCH_DIRECTORY_URL}data/v1/geo/manifest.json\n"
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_site(
    out: Path,
    *,
    profiles: list[tuple[Path, dict[str, Any]]] | None = None,
    commit: str | None = None,
    now: datetime | None = None,
    coalitions: dict[str, Any] | None = None,
    updates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Write the static site into `out` (created; existing generated files overwritten).

    `coalitions` is the CoalitionWatch document (CHG-PW-025). When omitted it is read from data/coalitions/.
    `updates` is the list of weekly updates, newest first (CHG-PW-052). When omitted it is read from
    data/updates/; invalid weekly updates data stops the build (fail closed).
    """
    from pwatch.coalitions import load_coalitions, summary as coalition_summary
    from pwatch.internal_names import load_rules, require_clean_site
    from pwatch.site_coalitions import COALITIONS_REL, coalitions_body

    load_rules()  # Fail before writing if the internal-name list is unavailable.

    coalitions = coalitions if coalitions is not None else load_coalitions()
    from pwatch.site_updates import updates_pages
    from pwatch.updates import UpdatesError, check_updates, load_updates, summary as updates_summary, weeks_newest_first

    if updates is None:
        update_fails = check_updates()
        if update_fails:
            raise UpdatesError("weekly updates data is not valid: " + "; ".join(update_fails))
        updates = weeks_newest_first(load_updates()[0])
    now = (now or datetime.now(timezone.utc)).astimezone(SAST)
    build_id = "B" + now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    refreshed, cadence, grace_hours = H.load_refresh()
    out.mkdir(parents=True, exist_ok=True)
    pages: dict[str, tuple[str, str]] = {
        "index.html": ("Home" if profiles else "Coming soon", index_body(profiles)),
        "privacy/index.html": ("Privacy and corrections", privacy_body()),
        "method/index.html": ("Method", method_body()),
        COALITIONS_REL: ("Coalitions and mayoral teams", coalitions_body(coalitions)),
        "404.html": ("Page not found", not_found_body()),
    }
    pages.update(updates_pages(updates))
    pages.update(extra_pages(profiles))
    for rel, (title, body) in pages.items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        canonical = "/" + rel.removesuffix("index.html") if rel != "404.html" else "/404.html"
        target.write_text(page(title, body, canonical_path=canonical, build_id=build_id, data_refreshed=refreshed, cadence=cadence, grace_hours=grace_hours), encoding="utf-8")
    data_as_of = refreshed.date().isoformat()
    (out / "robots.txt").write_text(ROBOTS_TXT, encoding="utf-8")
    (out / "sitemap.xml").write_text(render_sitemap(pages, lastmod=data_as_of), encoding="utf-8")
    (out / "llms.txt").write_text(render_llms_txt(), encoding="utf-8")
    (out / "_config.yml").write_text(JEKYLL_CONFIG, encoding="utf-8")
    (out / "assets").mkdir(exist_ok=True)
    (out / "assets" / "site.css").write_text((ASSETS_DIR / "site.css").read_text(encoding="utf-8"), encoding="utf-8")
    (out / "assets" / "health-line.js").write_text((ASSETS_DIR / "health-line.js").read_text(encoding="utf-8"), encoding="utf-8")
    (out / "favicon.svg").write_text((ASSETS_DIR / "favicon.svg").read_text(encoding="utf-8"), encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "manifest.json" and ".git" not in p.parts)
    lock = load_geo_ref_lock()
    manifest = {
        "site_id": SITE_ID,
        "site": SITE_URL,
        "status": "draft",
        "indexable": False,
        "data_as_of": data_as_of,
        "cadence_days": _cadence_days(cadence),
        "methodology_url": f"{SITE_URL}{METHOD_PATH}",
        "privacy_url": f"{SITE_URL}/privacy/",
        "sitemap_url": f"{SITE_URL}/sitemap.xml",
        "llms_url": f"{SITE_URL}/llms.txt",
        "licence_code": "AGPL-3.0",
        "licence_data": "CC BY-SA 4.0",
        "commercial_terms": "COMMERCIAL.md",
        "contact": PRIVACY_EMAIL,
        "geo_ref": {
            "tag": lock["tag"],
            "commit_sha": lock["commit_sha"],
            "mdb_vintage": lock["mdb_vintage"],
        },
        "build_id": build_id,
        "generated_at_sast": now.isoformat(timespec="seconds"),
        "data_refreshed_sast": H.iso_sast(refreshed),
        "data_cadence": cadence,
        "commit": commit,
        "profiles": len(profiles or []),
        "coalitions": coalition_summary(coalitions),
        "updates": updates_summary(updates),
        "pages": sorted(pages),
        "files": {str(p.relative_to(out)): _sha256(p) for p in files},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    require_clean_site(out)
    return manifest


class _PageScan(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.robots: list[str] = []
        self.csp: list[str] = []
        self.has_script = False
        self.script_srcs: list[str] = []
        self.draft_banner = False
        self.privacy_link = False
        self.method_link = False
        self.coalitions_link = False
        self.in_draft = 0
        self.external_resources: list[str] = []
        self.text: list[str] = []
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v or "") for k, v in attrs}
        if tag == "meta" and a.get("name", "").lower() == "robots":
            self.robots.append(a.get("content", ""))
        if tag == "meta" and a.get("http-equiv", "").lower() == "content-security-policy":
            self.csp.append(a.get("content", ""))
        if tag == "script":
            self.has_script = True
            self.script_srcs.append(a.get("src", ""))
        if tag == "div" and "draft" in a.get("class", "").split():
            self.in_draft += 1
        if tag == "a":
            href = a.get("href", "")
            self.hrefs.append(href)
            if href == "/privacy/":
                self.privacy_link = True
            if href == METHOD_PATH:
                self.method_link = True
            if href == COALITIONS_PATH:
                self.coalitions_link = True
        if tag in ("link", "img", "iframe", "object", "embed", "source", "video", "audio"):
            src = a.get("src") or (a.get("href") if tag == "link" else "")
            if src and re.match(r"^(https?:)?//", src) and not (tag == "link" and a.get("rel") == "canonical"):
                self.external_resources.append(src)

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self.in_draft:
            self.in_draft -= 1

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self.in_draft and DRAFT_MARK in data:
            self.draft_banner = True


def scan_html(html: str) -> _PageScan:
    s = _PageScan()
    s.feed(html)
    s.close()
    return s


def check_page(rel: str, html: str) -> list[str]:
    s = scan_html(html)
    fails = []
    if not any("noindex" in r and "nofollow" in r for r in s.robots):
        fails.append(f"{rel}: missing robots noindex, nofollow meta")
    if not s.csp or s.csp[0] != CSP:
        fails.append(f"{rel}: missing the exact Content-Security-Policy meta")
    try:
        refreshed, cadence, grace_hours = H.load_refresh()
        expected_health = H.markup(refreshed, cadence=cadence, grace_hours=grace_hours)
    except H.HealthLineError as exc:
        fails.append(f"{rel}: health line: {exc}")
        expected_health = ""
    if expected_health and expected_health not in html:
        fails.append(f"{rel}: missing or incorrect site-wide health line")
    if s.script_srcs != [H.SCRIPT_SRC]:
        fails.append(f"{rel}: unexpected <script> element (want only {H.SCRIPT_SRC})")
    if '<script src="/assets/health-line.js" defer></script>' not in html:
        fails.append(f"{rel}: missing the health-line script tag")
    if "count.js" in html or "gc.zgo.at" in html:
        fails.append(f"{rel}: has a GoatCounter script")
    is_home = rel.strip() in {"index.html", "/", ""}
    if is_home:
        if html.count(GC_PIXEL_IMG) != 1:
            fails.append(f"{rel}: missing the GoatCounter count pixel")
        if html.count(GC_BADGE_IMG) != 1:
            fails.append(f"{rel}: missing the official GoatCounter SVG badge")
        allowed_external = {GC_PIXEL_SRC, GC_BADGE_SRC}
    else:
        if GC_PIXEL_SRC in html or GC_BADGE_SRC in html or "/count?p=" in html or "/counter/" in html:
            fails.append(f"{rel}: must not have a GoatCounter pixel or badge")
        allowed_external = set()
    if not s.draft_banner:
        fails.append(f"{rel}: missing the visible DRAFT banner")
    if not s.privacy_link:
        fails.append(f"{rel}: missing the link to /privacy/")
    if not s.method_link:
        fails.append(f"{rel}: missing the link to /method/")
    if not s.coalitions_link:
        fails.append(f"{rel}: missing the link to /coalitions/")
    if not re.search(r"<title>DRAFT ", html):
        fails.append(f"{rel}: <title> does not start with DRAFT")
    for src in s.external_resources:
        if src not in allowed_external:
            fails.append(f"{rel}: loads an external resource {src}")
    text = " ".join(s.text) + " " + " ".join(s.hrefs)
    for m in EMAIL_RE.findall(text):
        if m.lower() != PRIVACY_EMAIL:
            fails.append(f"{rel}: e-mail address other than the role contact: {m}")
    if SA_PHONE_RE.search(" ".join(s.text)):
        fails.append(f"{rel}: text looks like an SA phone number")
    if SA_ID_RE.search(" ".join(s.text)):
        fails.append(f"{rel}: text has a 13-digit number (possible SA ID)")
    return fails


def check_sitemap(out: Path) -> list[str]:
    """Validate /sitemap.xml: Sitemap 0.9 XML, required HTML pages, no 404/changes/data."""
    path = out / "sitemap.xml"
    if not path.is_file():
        return ["sitemap.xml is missing"]
    try:
        root = ET.fromstring(path.read_text(encoding="utf-8"))
    except ET.ParseError as exc:
        return [f"sitemap.xml: invalid XML ({exc})"]
    if root.tag != f"{{{SITEMAP_NS}}}urlset":
        return [f"sitemap.xml: root tag must be {{{SITEMAP_NS}}}urlset, got {root.tag}"]
    fails: list[str] = []
    locs: list[str] = []
    for url_el in root.findall(f"{{{SITEMAP_NS}}}url"):
        loc = (url_el.findtext(f"{{{SITEMAP_NS}}}loc") or "").strip()
        lastmod = (url_el.findtext(f"{{{SITEMAP_NS}}}lastmod") or "").strip()
        if not loc.startswith(f"{SITE_URL}/"):
            fails.append(f"sitemap.xml: <loc> must start with {SITE_URL}/, got {loc!r}")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", lastmod):
            fails.append(f"sitemap.xml: <lastmod> must be YYYY-MM-DD for {loc}, got {lastmod!r}")
        rel = loc.removeprefix(f"{SITE_URL}/")
        if rel == "404.html" or rel.startswith("changes/") or rel.startswith("data/"):
            fails.append(f"sitemap.xml: forbidden entry {loc}")
        locs.append(loc)
    for req in (f"{SITE_URL}/", f"{SITE_URL}{METHOD_PATH}", f"{SITE_URL}/privacy/", f"{SITE_URL}{COALITIONS_PATH}", f"{SITE_URL}{UPDATES_PATH}"):
        if req not in locs:
            fails.append(f"sitemap.xml: missing required page {req}")
    return fails


def check_llms_txt(out: Path) -> list[str]:
    """Validate /llms.txt: DRAFT/not-indexed status, licences, privacy contact, key links."""
    path = out / "llms.txt"
    if not path.is_file():
        return ["llms.txt is missing"]
    text = path.read_text(encoding="utf-8")
    fails: list[str] = []
    for required in (
        f"# {SITE_NAME}",
        LLMS_DRAFT_STATUS,
        LICENCE_LINE,
        f"Contact: {PRIVACY_EMAIL}",
        f"{SITE_URL}{METHOD_PATH}",
        f"{SITE_URL}/privacy/",
        f"{SITE_URL}/sitemap.xml",
        f"{SITE_URL}/manifest.json",
    ):
        if required not in text:
            fails.append(f"llms.txt: missing required line or URL {required!r}")
    for m in EMAIL_RE.findall(text):
        if m.lower() != PRIVACY_EMAIL:
            fails.append(f"llms.txt: e-mail address other than the role contact: {m}")
    return fails


def check_manifest(out: Path) -> list[str]:
    """Validate /manifest.json RFC-WD-006 catalogue fields."""
    path = out / "manifest.json"
    if not path.is_file():
        return ["manifest.json is missing"]
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"manifest.json: invalid JSON ({exc})"]
    fails: list[str] = []
    if m.get("site_id") != SITE_ID:
        fails.append(f"manifest.json: site_id must be {SITE_ID!r}, got {m.get('site_id')!r}")
    if m.get("indexable") is not False:
        fails.append(f"manifest.json: indexable must be false while draft, got {m.get('indexable')!r}")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(m.get("data_as_of") or "")):
        fails.append(f"manifest.json: data_as_of must be YYYY-MM-DD, got {m.get('data_as_of')!r}")
    if not isinstance(m.get("cadence_days"), int) or m["cadence_days"] <= 0:
        fails.append(f"manifest.json: cadence_days must be a positive integer, got {m.get('cadence_days')!r}")
    if m.get("methodology_url") != f"{SITE_URL}{METHOD_PATH}":
        fails.append(f"manifest.json: methodology_url must be {SITE_URL}{METHOD_PATH}, got {m.get('methodology_url')!r}")
    return fails


def check_site(
    out: Path,
    *,
    profiles: list[tuple[Path, dict[str, Any]]] | None = None,
    held: list[tuple[Path, dict[str, Any]]] | None = None,
    coalitions: dict[str, Any] | None = None,
    updates: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Fail-closed checks on a built site directory.

    CoalitionWatch (CHG-PW-025): every page's `cw-claim` elements must show one of the five labels and link a dated
    source; `coalitions/index.html` must exist, and with `coalitions` the page must render every metro and claim.

    Every page: draft-site rules (`check_page`) and claim rules (`check_claims`: label shown, http(s)
    source link and source date on every non-Unknown claim, masked outlet-and-date links on Withheld (POPIA) claims, RoR line on adverse items). Fails if a withheld-source title appears anywhere, or a withheld-source URL appears outside its masked Withheld claim href. With
    `profiles`, also coverage: every active profile and fact is rendered and no held profile is,
    and every Withheld (POPIA) fact has a matching private-register entry. The missing-register
    guard keys off those fact labels, not the wording on the privacy page.
    """
    from pwatch.coalitions import LABELS as COALITION_LABELS
    from pwatch.site_coalitions import COALITIONS_REL, check_coalition_claims, check_coalition_coverage
    from pwatch.site_profiles import check_claims, check_coverage
    from pwatch.site_updates import check_update_claims, check_updates_coverage
    from pwatch.updates import check_updates, load_updates, weeks_newest_first

    from pwatch.internal_names import check_site_output

    fails: list[str] = check_site_output(out)
    if updates is None:
        update_fails = check_updates()
        fails += [f"updates data: {f}" for f in update_fails]
        docs, _ = load_updates()
        # Invalid weeks are reported above; only valid weeks are used for the coverage check.
        from pwatch.updates import check_week

        if update_fails:
            docs = [
                (p, d) for p, d in docs
                if not check_week(d, f"data/updates/{p.name}", filename=p.name)
            ]
        updates = weeks_newest_first(docs)
    robots = out / "robots.txt"
    if not robots.is_file() or robots.read_text(encoding="utf-8") != ROBOTS_TXT:
        fails.append("robots.txt is missing or is not exactly 'User-agent: * / Disallow: /'")
    fails += check_sitemap(out)
    fails += check_llms_txt(out)
    fails += check_manifest(out)
    privacy = out / "privacy" / "index.html"
    if not privacy.is_file():
        fails.append("privacy/index.html is missing")
    else:
        privacy_html = privacy.read_text(encoding="utf-8")
        if f"mailto:{PRIVACY_EMAIL}" not in privacy_html:
            fails.append(f"privacy page does not give the role contact {PRIVACY_EMAIL}")
        if "no analytics" in privacy_html:
            fails.append("privacy page still claims no analytics")
        if "fetched from GoatCounter on each home-page view" not in privacy_html:
            fails.append("privacy page does not say the visible badge is fetched from GoatCounter on each home-page view")
    method = out / "method" / "index.html"
    if not method.is_file():
        fails.append("method/index.html is missing")
    else:
        method_html = method.read_text(encoding="utf-8")
        if "How profiles are built" not in method_html:
            fails.append("method/index.html does not describe how profiles are built")
        if "Coalitions and mayoral teams" not in method_html or not all(f"<strong>{label}</strong>" in method_html for label in COALITION_LABELS):
            fails.append("method/index.html does not describe the Coalitions page and its five labels")
    if not (out / "assets" / "health-line.js").is_file():
        fails.append("assets/health-line.js is missing")
    css = out / "assets" / "site.css"
    if css.is_file() and ".health-line--stale" not in css.read_text(encoding="utf-8"):
        fails.append("assets/site.css is missing the stale health-line style")
    cfg = out / "_config.yml"
    if cfg.is_file():
        cfg_text = cfg.read_text(encoding="utf-8")
        if "changes/" not in cfg_text:
            fails.append("_config.yml must exclude changes/")
    pages = sorted(out.rglob("*.html"))
    if not pages:
        fails.append("no HTML pages built")
    for p in pages:
        html = p.read_text(encoding="utf-8")
        fails += check_page(str(p.relative_to(out)), html)
        fails += check_claims(str(p.relative_to(out)), html)
        fails += check_coalition_claims(str(p.relative_to(out)), html)
        fails += check_update_claims(str(p.relative_to(out)), html)
    if coalitions is not None:
        fails += check_coalition_coverage(out, coalitions)
    elif not (out / COALITIONS_REL).is_file():
        fails.append(f"{COALITIONS_REL} is missing")
    fails += check_updates_coverage(out, updates)
    if profiles is not None:
        fails += check_coverage(out, profiles, held or [])
    from pwatch.withheld import check_tree_for_withheld_urls, check_withheld_register_for_profiles

    if profiles is not None:
        fails += check_withheld_register_for_profiles(profiles)
    fails += check_tree_for_withheld_urls(out, profiles=profiles)
    if (out / "private").exists():
        fails.append("site output must not contain the private/ directory")
    allowed = {".html", ".css", ".js", ".svg", ".txt", ".json", ".yml", ".xml"}
    for p in out.rglob("*"):
        if p.is_file() and ".git" not in p.parts and p.suffix not in allowed and p.name not in ("CNAME", "README.md"):
            fails.append(f"unexpected file type in site: {p.relative_to(out)}")
    return fails
