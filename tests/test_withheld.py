"""Withheld-register leak matching and the site-side missing-register guard (CHG-PW-013)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pwatch.settings import WITHHELD_LABEL, WITHHELD_PUBLIC_TEXT
from pwatch.withheld import (
    check_tree_for_withheld_urls,
    check_withheld_register_for_profiles,
    normalize_title,
    normalize_url,
    title_is_leaked,
)


def test_normalize_url_casefold_and_www_strip() -> None:
    assert normalize_url("HTTPS://WWW.Example.COM/Path/") == "example.com/path"
    assert normalize_url("http://www.example.com/path") == "example.com/path"
    assert normalize_url("https://example.com/path") == "example.com/path"
    assert normalize_url("WWW.EXAMPLE.COM/Path") == "example.com/path"


def test_normalize_url_needle_casefold_matches_haystack() -> None:
    needle = normalize_url("https://News.Example.TEST/Held/Private")
    haystack = "See HTTPS://NEWS.EXAMPLE.TEST/HELD/PRIVATE for the interview."
    # Haystack side of the leak check: decode + casefold, as in check_tree_for_withheld_urls.
    from pwatch.withheld import _decode_text

    assert needle in _decode_text(haystack).casefold()


def test_normalize_title_strips_tags_including_split_titles() -> None:
    assert normalize_title("Exam<b>ple inter</b>view") == "example interview"
    assert normalize_title("Example<br>interview") == "example interview"
    assert normalize_title("Example</p><p>interview") == "example interview"


def test_normalize_title_nfkc_and_non_ascii_hyphens() -> None:
    # Fullwidth characters collapse under NFKC; en/em dashes fold to spaces.
    assert normalize_title("Ｅｘａｍｐｌｅ ｉｎｔｅｒｖｉｅｗ") == "example interview"
    assert normalize_title("Example–interview") == "example interview"  # en dash
    assert normalize_title("Example—interview") == "example interview"  # em dash
    assert normalize_title("Example‐interview") == "example interview"  # hyphen
    assert normalize_title("Example interview") == normalize_title("Example-interview")


def test_normalize_title_casefold_and_whitespace() -> None:
    assert normalize_title("  Example\n\tINTERVIEW  ") == "example interview"
    assert normalize_title("Example  interview") == "example interview"


def _profile(slug: str, *, withheld: bool = True) -> dict:
    fact = (
        {
            "value": None,
            "label": WITHHELD_LABEL,
            "source_url": "https://news.example.test/held/private",
            "source_date": "2023-06-17",
            "retrieved_at": "2026-11-19",
            "outlet": "Example News",
        }
        if withheld
        else {
            "value": None,
            "label": "Unknown",
            "source_url": None,
            "source_date": None,
            "retrieved_at": None,
        }
    )
    return {
        "slug": slug,
        "name": {"value": "SYNTH PERSON", "label": "Confirmed", "source_url": "https://example.test/g.pdf", "source_date": "2026-11-13", "retrieved_at": "2026-11-15"},
        "education": fact,
        "court_matters": [],
        "scandals": [],
    }


def _write_register(path: Path, slug: str = "synth-person", fact: str = "education") -> Path:
    path.write_text(
        json.dumps(
            [
                {
                    "slug": slug,
                    "fact": fact,
                    "source_url": "https://news.example.test/held/private",
                    "source_date": "2023-06-17",
                    "title": "Example interview",
                }
            ]
        ),
        encoding="utf-8",
    )
    return path


def test_register_guard_passes_without_sidecar_under_option_a_when_fields_valid(tmp_path: Path) -> None:
    missing = tmp_path / "no-such.json"
    assert check_withheld_register_for_profiles([_profile("synth-person")], path=missing) == []

    bad = _profile("synth-person")
    bad["education"]["outlet"] = None
    fails = check_withheld_register_for_profiles([bad], path=missing)
    assert any("outlet" in f for f in fails)


def test_register_guard_fails_when_entry_is_for_a_different_fact(tmp_path: Path) -> None:
    reg = _write_register(tmp_path / "withheld-sources.json", fact="career")
    fails = check_withheld_register_for_profiles([_profile("synth-person")], path=reg)
    assert any("no matching entry" in f for f in fails)


def test_register_guard_passes_when_entry_matches(tmp_path: Path) -> None:
    reg = _write_register(tmp_path / "withheld-sources.json")
    assert check_withheld_register_for_profiles([_profile("synth-person")], path=reg) == []


def test_register_guard_ignores_privacy_page_wording_without_withheld_facts(tmp_path: Path) -> None:
    """A page that only names the label (as the privacy page does) must not require a register."""
    missing = tmp_path / "no-such.json"
    page = tmp_path / "site" / "privacy" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text(
        f"<p>Labels include {WITHHELD_LABEL}. {WITHHELD_PUBLIC_TEXT}</p>",
        encoding="utf-8",
    )
    profiles = [_profile("synth-person", withheld=False)]
    assert check_withheld_register_for_profiles(profiles, path=missing) == []
    # The leak check also stays quiet when there is no register to leak from.
    assert check_tree_for_withheld_urls(page.parent.parent, path=missing) == []


def test_register_guard_can_be_disabled(tmp_path: Path) -> None:
    missing = tmp_path / "no-such.json"
    assert check_withheld_register_for_profiles([_profile("synth-person")], path=missing, require_register=False) == []


def test_title_leak_catches_tag_split_and_en_dash(tmp_path: Path) -> None:
    site = tmp_path / "site"
    site.mkdir()
    # The title is its own phrase (tag-split, en dash). It must not rely on a raw substring
    # of a longer clause.
    (site / "index.html").write_text("<p>Exam<b>ple inter</b>view.</p><p>Example–interview.</p>", encoding="utf-8")
    entries = [{"source_url": "https://news.example.test/x", "title": "Example interview"}]
    fails = check_tree_for_withheld_urls(site, entries)
    assert any("withheld-source title" in f for f in fails)


def test_title_leak_uses_phrase_boundaries_not_a_raw_substring(tmp_path: Path) -> None:
    """A short register title must not match inside a longer clause (CHG-PW-013 review)."""
    needle = normalize_title("The Citizen")
    assert not title_is_leaked(needle, "a 2019 The Citizen interview")
    # True positives: the title as a whole phrase, including with punctuation around it.
    assert title_is_leaked(needle, "The Citizen")
    assert title_is_leaked(needle, "The Citizen.")
    assert title_is_leaked(needle, "See also: The Citizen.")

    site = tmp_path / "site"
    site.mkdir()
    entries = [{"source_url": "https://news.example.test/held/private", "title": "The Citizen"}]
    (site / "ok.html").write_text("<p>a 2019 The Citizen interview</p>", encoding="utf-8")
    assert check_tree_for_withheld_urls(site, entries) == []
    (site / "leak.html").write_text("<p>The Citizen.</p>", encoding="utf-8")
    fails = check_tree_for_withheld_urls(site, entries)
    assert any("withheld-source title" in f for f in fails), fails


def test_url_leak_strips_html_tags_in_the_haystack(tmp_path: Path) -> None:
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text(
        "<p>https://news.example.test/held/<b>private</b></p>",
        encoding="utf-8",
    )
    entries = [{"source_url": "https://news.example.test/held/private", "title": "Unrelated unique title xyz"}]
    fails = check_tree_for_withheld_urls(site, entries)
    assert any("withheld-source URL" in f for f in fails), fails


def test_withheld_url_allowed_only_as_href_on_its_own_masked_claim(tmp_path: Path) -> None:
    site = tmp_path / "site"
    prof_dir = site / "profiles" / "synth-person"
    prof_dir.mkdir(parents=True)
    entries = [
        {
            "slug": "synth-person",
            "fact": "education",
            "source_url": "https://news.example.test/held/private",
            "source_date": "2023-06-17",
            "title": "Example interview",
            "outlet": "Example News",
        }
    ]
    good_html = (
        '<ul><li class="claim" data-fact="education" data-label="Withheld (POPIA)">'
        '<span class="label label-Withheld-POPIA">Withheld (POPIA)</span>'
        '<strong>Education:</strong> withheld.<br>'
        '<span class="src">Source: <a class="src-link" href="https://news.example.test/held/private" '
        'rel="noopener noreferrer">Example News</a>, <time datetime="2023-06-17">2023-06-17</time></span></li></ul>'
    )
    (prof_dir / "index.html").write_text(good_html, encoding="utf-8")
    assert check_tree_for_withheld_urls(site, entries) == []

    # Same URL as visible text on the same page must fail.
    (prof_dir / "index.html").write_text(good_html + "<p>https://news.example.test/held/private</p>", encoding="utf-8")
    assert any("withheld-source URL" in f for f in check_tree_for_withheld_urls(site, entries))

    # Same URL as href on a different claim on the same page must fail.
    wrong_claim = good_html.replace('data-fact="education"', 'data-fact="career"')
    (prof_dir / "index.html").write_text(wrong_claim, encoding="utf-8")
    assert any("outside its masked Withheld claim" in f for f in check_tree_for_withheld_urls(site, entries))

    # Same URL as href on another page must fail.
    (prof_dir / "index.html").write_text(good_html, encoding="utf-8")
    other_dir = site / "profiles" / "other-person"
    other_dir.mkdir(parents=True)
    (other_dir / "index.html").write_text(good_html, encoding="utf-8")
    assert any("other-person" in f and "outside its masked Withheld claim" in f for f in check_tree_for_withheld_urls(site, entries))

    # Same URL in an HTML comment must fail.
    (other_dir / "index.html").unlink()
    (prof_dir / "index.html").write_text(good_html + "<!-- https://news.example.test/held/private -->", encoding="utf-8")
    assert any("HTML comment" in f for f in check_tree_for_withheld_urls(site, entries))
