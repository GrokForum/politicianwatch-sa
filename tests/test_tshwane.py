"""City of Tshwane 2026 councillor roster (CHG-PW-049)."""

from __future__ import annotations

import csv
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from pwatch.dq import check_profile
from pwatch.parsers.gazette import ParseError, parse_metro_text
from pwatch.profiles import (
    load_all_profile_dirs,
    load_profile_dir,
    roster_index,
    slug_from_gazetted_name,
    stub_cv_profile,
)
from pwatch.roster import load_metro_roster
from pwatch.settings import ACTIVE_METROS, GAZETTE_SHA256, METRO_SPECS, PROFILES_ROOT, ROSTER_DIR
from pwatch.site import build_site, check_site

NOW = datetime(2026, 12, 27, 14, 0, tzinfo=timezone.utc)
AS_OF = date(2026, 12, 27)

SYNTHETIC_TSH = (
    "Gauteng   TSH - City of Tshwane   SYNTHETIC PARTY   79900001   TSHWANEWARD   SIPHO   MC Ward\n"
    "Gauteng   TSH - City of Tshwane   SYNTHETIC PARTY   PR(1)      TSHWANEPR     AMINA   MC PR\n"
)

PUBLIC_ROLE_KEYS = {
    "slug",
    "change",
    "name",
    "party",
    "seat_type",
    "ward_number",
    "council",
    "mdb_code",
    "mdb_vintage",
    "province_code",
    "ward_id",
    "pr_list_rank",
    "positions",
    "career",
    "education",
    "cv",
    "court_matters",
    "scandals",
    "unknown_fields",
}


def test_tshwane_is_an_active_metro() -> None:
    assert "tshwane-2026" in ACTIVE_METROS
    spec = METRO_SPECS["TSH"]
    assert spec["slug"] == "tshwane-2026"
    assert (spec["mdb_code"], spec["mdb_vintage"], spec["province_code"]) == ("TSH", "2021", "GP")
    assert (spec["expected_seats"], spec["expected_wards"], spec["majority"]) == (214, 107, 108)


def test_parse_metro_text_reads_synthetic_tshwane_lines() -> None:
    rows = parse_metro_text(SYNTHETIC_TSH, "TSH")
    assert len(rows) == 2
    ward, pr = rows
    assert ward["name"] == "SIPHO TSHWANEWARD"
    assert (ward["seat_type"], ward["ward_number"], ward["ward_id"]) == ("ward", 1, "79900001")
    assert ward["council"] == "City of Tshwane"
    assert (pr["seat_type"], pr["pr_list_rank"], pr["ward_id"]) == ("PR", 1, None)
    with pytest.raises(ParseError):
        parse_metro_text("Gauteng   TSH - City of Tshwane   BROKEN LINE", "TSH")


def test_committed_tshwane_roster_and_council_match_gazette_55741() -> None:
    rows = list(csv.DictReader((ROSTER_DIR / "tshwane-2026.csv").open(encoding="utf-8")))
    assert len(rows) == 214
    wards = sorted(int(r["ward_number"]) for r in rows if r["seat_type"] == "ward")
    assert wards == list(range(1, 108))
    assert sum(1 for r in rows if r["seat_type"] == "PR") == 107
    assert all(r["council"] == "City of Tshwane" for r in rows)
    assert all(r["ward_id"] == f"79900{int(r['ward_number']):03d}" for r in rows if r["seat_type"] == "ward")
    assert {int(r["source_page"]) for r in rows} <= {47, 48, 49, 50}

    council = json.loads((ROSTER_DIR / "tshwane-2026-council.json").read_text(encoding="utf-8"))
    assert council["municipality_id"] == "TSH"
    assert (council["mdb_code"], council["mdb_vintage"], council["province_code"]) == ("TSH", "2021", "GP")
    assert (council["seats"], council["wards"], council["majority"]) == (214, 107, 108)
    assert (council["roster_rows"], council["roster_ward_seats"], council["roster_pr_seats"]) == (214, 107, 107)
    assert council["primary_sources"]["gazette"]["sha256"] == GAZETTE_SHA256
    assert council["primary_sources"]["gazette"]["pages"] == "47-50"
    assert council["coalition_status"]["value"] == "hung"
    assert council["executive_mayor"]["label"] == "Unknown"


def test_committed_tshwane_profiles_are_gazette_only_and_geo_tagged(repo_root: Path) -> None:
    tsh_dir = PROFILES_ROOT / "tshwane-2026"
    docs = load_profile_dir(tsh_dir)
    assert len(docs) == 214
    slugs = {d["slug"] for _, d in docs}
    assert len(slugs) == 214
    roster = roster_index(load_metro_roster("tshwane-2026"))
    for path, doc in docs:
        assert path.stem == doc["slug"] == slug_from_gazetted_name(doc["name"]["value"])
        assert doc["change"] == "CHG-PW-049"
        assert doc["council"]["value"] == "City of Tshwane"
        assert (doc["mdb_code"], doc["mdb_vintage"], doc["province_code"]) == ("TSH", "2021", "GP")
        assert set(doc) == PUBLIC_ROLE_KEYS
        assert doc["court_matters"] == [] and doc["scandals"] == []
        assert check_profile(doc, drafts_root=repo_root, as_of=AS_OF, roster=roster) == []
        md = path.with_suffix(".md")
        assert md.is_file()

    others = {
        d["slug"]
        for slug in ("joburg-2026", "cape-town-2026")
        for _, d in load_profile_dir(PROFILES_ROOT / slug)
    }
    held = {p.stem for p in (PROFILES_ROOT / "joburg-2026" / "_hold").glob("*.json")}
    assert slugs.isdisjoint(others | held)
    assert len(load_all_profile_dirs()) == 1165


def test_tshwane_site_build_lists_council_and_keeps_draft_guardrails(tmp_path: Path) -> None:
    profiles = load_all_profile_dirs()
    out = tmp_path / "_site"
    manifest = build_site(out, profiles=profiles, now=NOW)
    assert manifest["profiles"] == 1165
    assert check_site(out, profiles=profiles) == []
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "City of Tshwane: 214" in home
    assert "<td>City of Tshwane</td>" in home
    assert "Disallow: /" in (out / "robots.txt").read_text(encoding="utf-8")
    for name in ("sitemap.xml", "llms.txt", "manifest.json"):
        assert (out / name).is_file()
    pages = list(out.rglob("*.html"))
    assert pages
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert 'content="noindex, nofollow"' in html
    tsh_pages = [p for p in pages if p.parent.name in {d["slug"] for _, d in load_profile_dir(PROFILES_ROOT / "tshwane-2026")}]
    assert len(tsh_pages) == 214


def test_duplicate_tshwane_slug_fails_dq(repo_root: Path) -> None:
    row = {
        "name": "AMINA TSHWANEPR",
        "party": "SYNTHETIC PARTY",
        "seat_type": "PR",
        "ward_number": "",
        "ward_id": "",
        "pr_list_rank": "1",
        "council": "City of Tshwane",
        "source_url": "https://example.test/gazette.pdf",
        "source_date": "2026-11-13",
        "source_page": "47",
        "retrieved_at": "2026-11-15T16:10:03+00:00",
    }
    from pwatch.dq import run

    p1 = stub_cv_profile(row, change="CHG-PW-049")
    p2 = stub_cv_profile(row, change="CHG-PW-049")
    assert p1["mdb_code"] == "TSH"
    res = run([p1, p2], drafts_root=repo_root, as_of=AS_OF)
    assert res["status"] == "fail"
    assert any("duplicate slug" in f for f in res["failures"])
