"""CHG-PW-025: the /coalitions/ page, nav link, claim markup and the fail-closed site check."""

from __future__ import annotations

import json
import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from pwatch.cli import main
from pwatch.coalitions import LABELS, iter_claims, load_coalitions
from pwatch.site import ROBOTS_TXT, build_site, check_page, check_site
from pwatch.site_coalitions import (
    COALITIONS_HEADING,
    check_coalition_claims,
    check_coalition_coverage,
    scan_coalition_claims,
)

NOW = datetime(2026, 12, 3, 1, 30, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def doc() -> dict[str, Any]:
    return load_coalitions()


@pytest.fixture
def built(tmp_path: Path, doc) -> Path:
    out = tmp_path / "_site"
    build_site(out, commit="0" * 40, now=NOW, coalitions=doc)
    return out


def page(out: Path) -> str:
    return (out / "coalitions" / "index.html").read_text(encoding="utf-8")


def text_of(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_coalitions_page_is_built_and_site_check_passes(built: Path, doc) -> None:
    assert (built / "coalitions" / "index.html").is_file()
    assert check_site(built, coalitions=doc) == []
    assert check_site(built) == []


def test_page_keeps_draft_site_rules(built: Path) -> None:
    html = page(built)
    assert '<meta name="robots" content="noindex, nofollow">' in html
    assert "DRAFT" in html and COALITIONS_HEADING in html
    assert html.lower().count("<script") == 1
    assert '<script src="/assets/health-line.js" defer></script>' in html
    assert 'href="https://watch.grokforum.site/"' in html
    assert "E&amp;OE" in html and 'href="/method/"' in html
    assert (built / "robots.txt").read_text() == ROBOTS_TXT == "User-agent: *\nDisallow: /\n"
    assert check_page("coalitions/index.html", html) == []


def test_nav_order_is_home_coalitions_updates_method_privacy_on_every_page(built: Path) -> None:
    pages = sorted(built.rglob("*.html"))
    assert pages
    for p in pages:
        footer = re.search(r"<footer><p>(.*?)</p>", p.read_text(encoding="utf-8"), re.S)
        assert footer, p
        nav = re.sub(r"<[^>]+>", "", footer.group(1))
        assert re.search(r"Home · Coalitions · Weekly updates · Method · Privacy and corrections", nav), (p.name, nav)
        assert 'href="/coalitions/"' in footer.group(1)


def test_every_claim_in_the_data_is_rendered_with_its_label(built: Path, doc) -> None:
    claims = {c["fact"]: c for c in scan_coalition_claims(page(built))}
    assert set(claims) == {fid for fid, _ in iter_claims(doc)}
    for fid, c in iter_claims(doc):
        assert claims[fid]["label"] == c["label"]
        assert c["label"] in claims[fid]["badge"]
    assert check_coalition_coverage(built, doc) == []


def test_all_eight_metros_have_a_section_and_the_five_labels_are_explained(built: Path) -> None:
    html = page(built)
    for mid in ("jhb", "tsh", "eku", "cpt", "eth", "nmb", "buf", "man"):
        assert f'<section id="{mid}">' in html
    for label in LABELS:
        assert f"<strong>{label}</strong>" in html
    assert "Profile pages use their own six labels" in text_of(html)


def test_claims_use_their_own_markup_not_profile_claims(built: Path) -> None:
    html = page(built)
    assert 'class="claim"' not in html and 'class="claim ' not in html
    assert "cw-claim" in html


def test_adverse_item_shows_pending_right_of_reply_and_a_blank_reply(built: Path) -> None:
    claims = [c for c in scan_coalition_claims(page(built)) if c["adverse"]]
    assert sorted(c["fact"] for c in claims) == [
        "EKU:event:eku-2026-12-06-partners-dispute",
        "ETH:event:eth-2026-12-01-actionsa-opposition",
        "JHB:event:jhb-2026-12-01-anc-mayco-dispute",
        "JHB:event:jhb-2026-12-04-mg-partner-complaints",
        "TSH:event:tsh-2026-12-04-eff-exit",
    ]
    assert all(c["ror"] == ["pending"] for c in claims)
    assert "Right of reply: pending" in text_of(page(built))
    assert "(blank — no reply recorded)" in page(built)


def test_johannesburg_team_and_not_established_items_render(built: Path) -> None:
    t = text_of(page(built))
    assert "Mayoral committee: announced" in t
    assert "Deputy mayor: not established" in t
    assert "Mayoral committee: partly announced" in text_of(section(built, "man"))


def section(built: Path, mid: str) -> str:
    html = page(built)
    start = html.index(f'<section id="{mid}">')
    end = html.find("<section id=", start + 1)
    return html[start : end if end != -1 else len(html)]


def test_page_has_no_private_details(built: Path) -> None:
    t = text_of(page(built))
    assert not re.search(r"[\w.]+@[\w.]+\.\w+", t.replace("privacy@grokforum.site", ""))
    assert not re.search(r"\b\d{13}\b", t)
    for word in ("home address", "spouse", "husband", "wife"):
        assert word not in t.lower()


def test_manifest_lists_the_page_and_counts(tmp_path: Path, doc) -> None:
    m = build_site(tmp_path / "s", commit="0" * 40, now=NOW, coalitions=doc)
    assert "coalitions/index.html" in m["pages"]
    assert m["coalitions"]["metros"] == 8 and m["coalitions"]["adverse"] == 5


def test_method_page_describes_the_coalitions_page_and_five_labels(built: Path) -> None:
    html = (built / "method" / "index.html").read_text(encoding="utf-8")
    assert "Coalitions and mayoral teams" in html
    for label in LABELS:
        assert f"<strong>{label}</strong>" in html


# --- fail closed ---------------------------------------------------------------------------------------------


def test_check_fails_when_page_is_missing(built: Path, doc) -> None:
    (built / "coalitions" / "index.html").unlink()
    assert any("coalitions/index.html is missing" in f for f in check_site(built, coalitions=doc))
    assert any("coalitions/index.html is missing" in f for f in check_site(built))


def test_check_fails_when_a_page_lacks_the_coalitions_link(built: Path, doc) -> None:
    p = built / "privacy" / "index.html"
    p.write_text(p.read_text(encoding="utf-8").replace('href="/coalitions/"', 'href="/x/"'), encoding="utf-8")
    assert any("missing the link to /coalitions/" in f for f in check_site(built, coalitions=doc))


def _mutate(built: Path, old: str, new: str, count: int = 1) -> None:
    p = built / "coalitions" / "index.html"
    html = p.read_text(encoding="utf-8")
    assert old in html
    p.write_text(html.replace(old, new, count), encoding="utf-8")


def test_check_fails_on_invalid_label(built: Path, doc) -> None:
    _mutate(built, 'data-cw-label="Proven"', 'data-cw-label="Confirmed"')
    assert any("is not one of" in f for f in check_site(built, coalitions=doc))


def test_check_fails_when_label_badge_is_not_shown(built: Path, doc) -> None:
    _mutate(built, '<span class="label label-cw label-Proven">Proven</span>', "")
    assert any("label is not shown" in f for f in check_site(built, coalitions=doc))


def test_check_fails_when_a_source_link_or_date_is_removed(built: Path) -> None:
    html = page(built)
    no_link = html.replace('class="src-link"', 'class="x"')
    assert any("no http(s) source link" in f for f in check_coalition_claims("c", no_link))
    no_date = re.sub(r'<time datetime="\d{4}-\d{2}-\d{2}">', "<time>", html)
    assert any("no source date" in f for f in check_coalition_claims("c", no_date))


def test_check_fails_when_pending_line_is_removed_or_changed(built: Path, doc) -> None:
    html = page(built)
    assert any("no 'Right of reply' line" in f for f in check_coalition_claims("c", html.replace("Right of reply: pending", "")))
    assert any("does not show" in f for f in check_coalition_claims("c", html.replace("Right of reply: pending", "Right of reply: pending (soon)")))


def test_check_fails_when_a_metro_or_claim_is_missing(built: Path, doc) -> None:
    _mutate(built, '<section id="cpt">', '<section id="cptx">')
    fails = check_site(built, coalitions=doc)
    assert any("metro CPT has no section" in f for f in fails)
    d = deepcopy(doc)
    d["metros"][3]["events"].append(
        {"id": "extra", "date": "2026-12-02", "type": "statement", "summary": "x", "label": "Not established", "sources": [], "adverse": False, "right_of_reply": None}
    )
    assert any("claim CPT:event:extra is not rendered" in f for f in check_coalition_coverage(built, d))


def test_check_fails_on_any_page_with_a_bad_cw_claim(built: Path, doc) -> None:
    p = built / "index.html"
    p.write_text(
        p.read_text(encoding="utf-8").replace("</main>", '<ul><li class="cw-claim" data-cw-fact="X" data-cw-label="Likely">x</li></ul></main>'),
        encoding="utf-8",
    )
    assert any("[X]" in f for f in check_site(built, coalitions=doc))


# --- CLI -----------------------------------------------------------------------------------------------------


def test_cli_build_and_check_with_a_custom_file(tmp_path: Path, doc, capsys) -> None:
    d = deepcopy(doc)
    d["metros"][3]["office_bearers"][1]["note"] = "A custom note for this test."
    d["metros"][0]["events"].pop()  # the shipped data has one more claim than this file
    f = tmp_path / "c.json"
    f.write_text(json.dumps(d), encoding="utf-8")
    out = tmp_path / "site"
    assert main(["site", "build", "--out", str(out), "--commit", "1" * 40, "--coalitions", str(f)]) == 0
    capsys.readouterr()
    assert "A custom note for this test." in page(out)
    assert main(["site", "check", str(out), "--coalitions", str(f)]) == 0
    assert main(["site", "check", str(out)]) == 2  # the shipped data has a claim this build lacks


def test_page_shows_last_changed_and_the_national_decision(built: Path) -> None:
    html = page(built)
    t = text_of(html)
    assert t.count("Last changed:") == 8
    assert "Last changed: 2026-12-04" in t
    assert 'data-cw-fact="national:event:national-2026-11-23-anc-nec-coalition-latitude"' in html
    assert "National decisions that affect the metros" in t
