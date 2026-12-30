"""CHG-PW-006: draft site shell, DRAFT banner, privacy page, robots/noindex, fail-closed site check."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import pytest

from pwatch.cli import main
from pwatch.site import (
    CSP,
    GC_BADGE_IMG,
    GC_BADGE_SRC,
    GC_PIXEL_IMG,
    GC_PIXEL_SRC,
    PRIVACY_EMAIL,
    ROBOTS_TXT,
    build_site,
    check_site,
    scan_html,
)

NOW = datetime(2026, 11, 19, 1, 30, tzinfo=timezone.utc)


@pytest.fixture
def built(tmp_path: Path) -> Path:
    out = tmp_path / "_site"
    build_site(out, commit="0" * 40, now=NOW)
    return out


def html_pages(out: Path) -> list[Path]:
    return sorted(out.rglob("*.html"))


def test_built_site_passes_check(built: Path) -> None:
    assert check_site(built) == []


def test_robots_txt_disallows_everything(built: Path) -> None:
    assert (built / "robots.txt").read_text(encoding="utf-8") == ROBOTS_TXT == "User-agent: *\nDisallow: /\n"
    assert (built / "sitemap.xml").is_file()
    assert (built / "llms.txt").is_file()


def test_every_page_has_noindex_draft_banner_csp_and_privacy_link(built: Path) -> None:
    pages = html_pages(built)
    assert {str(p.relative_to(built)) for p in pages} >= {"index.html", "privacy/index.html", "method/index.html", "404.html"}
    for p in pages:
        html = p.read_text(encoding="utf-8")
        s = scan_html(html)
        assert s.robots == ["noindex, nofollow"], p
        assert s.draft_banner, p
        assert s.privacy_link, p
        assert s.method_link, p
        assert s.csp == [CSP], p
        assert s.script_srcs == ["/assets/health-line.js"], p
        assert 'class="health-line"' in html, p
        assert "count.js" not in html and "gc.zgo.at" not in html, p
        assert "<title>DRAFT · " in html, p
        assert 'href="https://watch.grokforum.site/"' in html, p
        assert (
            '<p><a href="https://watch.grokforum.site/">'
            "Part of the Watch network — watch.grokforum.site</a></p>"
        ) in html, p
        assert (
            '<p><abbr title="Errors and omissions excepted">E&amp;OE</abbr>. '
            "Findings are subject to the source data. "
            'Our methodology is published on the <a href="/method/">method</a> page. '
            f'Report errors to <a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>; '
            "confirmed errors will be retracted.</p>"
        ) in html, p
        assert 'href="/method/"' in html, p
        # Root-relative /method/ resolves to the method page from any depth.
        page_url = "https://politicianwatch.grokforum.site/" + str(p.relative_to(built)).replace("index.html", "")
        assert urljoin(page_url, "/method/").endswith("/method/"), p


def test_privacy_page_role_contact_and_popia_wording(built: Path) -> None:
    html = (built / "privacy" / "index.html").read_text(encoding="utf-8")
    assert f'href="mailto:{PRIVACY_EMAIL}"' in html
    assert "public role only" in html
    for never in ("home addresses", "identity numbers", "personal phone numbers", "health information"):
        assert never in html
    assert "Right of reply: pending" in html
    assert "https://inforegulator.org.za/" in html
    assert "correction" in html
    assert (
        "The lawful basis is the processing of information about public office-bearers' public role "
        "that is already in public records or published by the media, for this accountability purpose.</p>"
    ) in html
    assert "[legal wording unverified]" not in html


def test_method_page_exists_with_noindex_and_core_wording(built: Path) -> None:
    path = built / "method" / "index.html"
    assert path.is_file()
    html = path.read_text(encoding="utf-8")
    s = scan_html(html)
    assert s.robots == ["noindex, nofollow"]
    assert s.draft_banner
    assert s.method_link
    assert "How profiles are built" in html
    assert "Government Gazette 55741" in html
    assert "ElectionSePush may be linked" in html
    assert "SAFLII is consulted by hand only" in html
    assert "at least two details match" in html
    assert "Right of reply: pending" in html
    assert "09:00 UTC" in html and "11:00 SAST" in html and "Monday" in html
    assert f'href="mailto:{PRIVACY_EMAIL}"' in html
    assert 'href="/method/"' in html


def test_check_fails_on_missing_method_page(built: Path) -> None:
    (built / "method" / "index.html").unlink()
    fails = check_site(built)
    assert any("method/index.html" in f for f in fails), fails


def test_manifest_and_jekyll_config(built: Path) -> None:
    import json

    m = json.loads((built / "manifest.json").read_text(encoding="utf-8"))
    assert m["status"] == "draft" and m["build_id"] == "B20261119T013000Z"
    assert m["generated_at_sast"] == "2026-11-19T03:30:00+02:00"
    from pwatch.health_line import iso_sast, load_refresh
    stamp, _, _ = load_refresh()
    assert m["data_refreshed_sast"] == iso_sast(stamp)
    assert m["data_cadence"] == "weekly"
    assert m["data_refreshed_sast"] != m["generated_at_sast"]
    assert "index.html" in m["files"] and "robots.txt" in m["files"]
    assert "assets/health-line.js" in m["files"]
    import yaml

    cfg = yaml.safe_load((built / "_config.yml").read_text(encoding="utf-8"))
    exclude = cfg.get("exclude") if isinstance(cfg, dict) else None
    assert isinstance(exclude, list), exclude
    assert "README.md" in exclude
    assert "changes/" in exclude


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda h: h.replace('<meta name="robots" content="noindex, nofollow">', ""), "noindex"),
        (lambda h: h.replace("<strong>DRAFT.</strong>", "<strong>Note.</strong>"), "DRAFT banner"),
        (lambda h: h.replace("</main>", "<script>alert(1)</script></main>"), "unexpected <script>"),
        (lambda h: h.replace("</main>", "<p>someone@example.com</p></main>"), "e-mail address"),
        (lambda h: h.replace("</main>", "<p>Call 082 555 1234</p></main>"), "phone"),
        (lambda h: h.replace("</main>", "<p>8001015009087</p></main>"), "13-digit"),
        (lambda h: h.replace('href="/privacy/"', 'href="/x/"'), "/privacy/"),
        (lambda h: h.replace('href="/method/"', 'href="/x/"'), "/method/"),
        (lambda h: h.replace("</main>", '<img src="https://tracker.example/p.gif"></main>'), "external resource"),
    ],
)
def test_check_fails_closed_on_broken_page(built: Path, mutate, expected: str) -> None:
    p = built / "index.html"
    p.write_text(mutate(p.read_text(encoding="utf-8")), encoding="utf-8")
    fails = check_site(built)
    assert any(expected in f for f in fails), fails


def test_check_fails_on_changed_robots_or_sitemap(built: Path) -> None:
    (built / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    (built / "sitemap.xml").write_text("<urlset/>", encoding="utf-8")
    fails = check_site(built)
    assert any("robots.txt" in f for f in fails) and any("sitemap" in f for f in fails)


def test_cli_build_and_check(tmp_path: Path) -> None:
    out = tmp_path / "s"
    assert main(["site", "build", "--out", str(out)]) == 0
    assert main(["site", "check", str(out)]) == 0
    (out / "privacy" / "index.html").unlink()
    assert main(["site", "check", str(out)]) == 2


def test_source_wording_excludes_unknown_items_and_reply_is_future(built: Path) -> None:
    """Janus on PR #6: Unknown items have no source, and the right of reply is still to be offered."""
    privacy = (built / "privacy" / "index.html").read_text(encoding="utf-8")
    assert "Every item except an Unknown one also links to its source with a date" in privacy
    assert "Withheld items show no link today" not in privacy
    assert "only our link text is masked, to the outlet and date" in privacy
    method = (built / "method" / "index.html").read_text(encoding="utf-8")
    assert "Every item except an Unknown one also links to its source with a date" in method
    assert "Withheld items show no link today" not in method
    assert "only our link text is masked, to the outlet and date" in method
    assert "Every item shows one of these evidence labels and links to its source" not in privacy
    assert "will be offered a right of reply" in privacy and "is offered a right of reply" not in privacy
    for p in html_pages(built):
        html = p.read_text(encoding="utf-8")
        assert "every item except an Unknown one links a dated source" in html, p
        assert "Every item shows an evidence label and a dated source" not in html, p


def test_home_page_has_goatcounter_pixel_and_badge_only(built: Path) -> None:
    home = (built / "index.html").read_text(encoding="utf-8")
    assert GC_PIXEL_IMG in home and home.count(GC_PIXEL_IMG) == 1
    assert GC_BADGE_IMG in home and home.count(GC_BADGE_IMG) == 1
    assert 'p=/politicianwatch/' in home
    assert "/counter//politicianwatch/.svg" in home
    assert "count.js" not in home and "gc.zgo.at" not in home
    s = scan_html(home)
    assert s.csp == [CSP]
    assert s.script_srcs == ["/assets/health-line.js"]
    assert set(s.external_resources) == {GC_PIXEL_SRC, GC_BADGE_SRC}
    for rel in ("privacy/index.html", "method/index.html", "404.html"):
        html = (built / rel).read_text(encoding="utf-8")
        assert GC_PIXEL_SRC not in html and GC_BADGE_SRC not in html, rel
        assert "count.js" not in html and "gc.zgo.at" not in html, rel
        assert scan_html(html).external_resources == []


def test_privacy_page_describes_home_page_goatcounter_badge(built: Path) -> None:
    html = (built / "privacy" / "index.html").read_text(encoding="utf-8")
    assert "no analytics" not in html
    assert "fetched from GoatCounter on each home-page view" in html
    assert "no cookies" in html and "no forms" in html and "no accounts" in html
    assert "one self-hosted script that only shows how fresh the page is; it makes no network calls and sets no cookies or storage; the date shows without it." in html
    assert "without it.." not in html
    assert "no scripts" not in html
    assert "asks search engines not to index it" in html
    assert f"mailto:{PRIVACY_EMAIL}" in html
    assert (built / "robots.txt").read_text(encoding="utf-8") == ROBOTS_TXT


def test_check_fails_when_goatcounter_is_on_the_wrong_page(built: Path) -> None:
    p = built / "privacy" / "index.html"
    html = p.read_text(encoding="utf-8")
    p.write_text(html.replace("</footer>", GC_PIXEL_IMG + "</footer>"), encoding="utf-8")
    fails = check_site(built)
    assert any("must not have a GoatCounter pixel or badge" in f for f in fails), fails


def test_check_fails_when_home_page_is_missing_the_badge(built: Path) -> None:
    p = built / "index.html"
    html = p.read_text(encoding="utf-8")
    p.write_text(html.replace(GC_BADGE_IMG, ""), encoding="utf-8")
    fails = check_site(built)
    assert any("official GoatCounter SVG badge" in f for f in fails), fails

def test_footer_has_licence_line():
    from pwatch import site
    html = site.page("Test", "<p>Body</p>", canonical_path="/method/")
    assert "<p>Software: AGPL-3.0. Data and text: CC BY-SA 4.0.</p>" in html
    assert html.index("Part of the Watch network") < html.index("Software: AGPL-3.0.") < html.index("confirmed errors will be retracted.")
