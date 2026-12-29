"""City of Ekurhuleni 2026 councillor roster (CHG-PW-050)."""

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

NOW = datetime(2026, 12, 28, 14, 0, tzinfo=timezone.utc)
AS_OF = date(2026, 12, 28)

SYNTHETIC_EKU = (
    "Gauteng   EKU - Ekurhuleni   SYNTHETIC PARTY   79700001   EKURHULENIWARD   SIPHO   MC Ward\n"
    "Gauteng   EKU - Ekurhuleni   SYNTHETIC PARTY   PR(1)      EKURHULENIPR     AMINA   MC PR\n"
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


def test_ekurhuleni_is_an_active_metro() -> None:
    assert "ekurhuleni-2026" in ACTIVE_METROS
    spec = METRO_SPECS["EKU"]
    assert spec["slug"] == "ekurhuleni-2026"
    assert (spec["mdb_code"], spec["mdb_vintage"], spec["province_code"]) == ("EKU", "2021", "GP")
    assert (spec["expected_seats"], spec["expected_wards"], spec["majority"]) == (224, 112, 113)


def test_parse_metro_text_reads_synthetic_ekurhuleni_lines() -> None:
    rows = parse_metro_text(SYNTHETIC_EKU, "EKU")
    assert len(rows) == 2
    ward, pr = rows
    assert ward["name"] == "SIPHO EKURHULENIWARD"
    assert (ward["seat_type"], ward["ward_number"], ward["ward_id"]) == ("ward", 1, "79700001")
    assert ward["council"] == "City of Ekurhuleni"
    assert (pr["seat_type"], pr["pr_list_rank"], pr["ward_id"]) == ("PR", 1, None)
    with pytest.raises(ParseError):
        parse_metro_text("Gauteng   EKU - Ekurhuleni   BROKEN LINE", "EKU")


def test_committed_ekurhuleni_roster_and_council_match_gazette_55741() -> None:
    rows = list(csv.DictReader((ROSTER_DIR / "ekurhuleni-2026.csv").open(encoding="utf-8")))
    assert len(rows) == 224
    wards = sorted(int(r["ward_number"]) for r in rows if r["seat_type"] == "ward")
    assert wards == list(range(1, 113))
    assert sum(1 for r in rows if r["seat_type"] == "PR") == 112
    assert all(r["council"] == "City of Ekurhuleni" for r in rows)
    assert all(r["ward_id"] == f"79700{int(r['ward_number']):03d}" for r in rows if r["seat_type"] == "ward")
    assert {int(r["source_page"]) for r in rows} <= {40, 41, 42, 43}

    council = json.loads((ROSTER_DIR / "ekurhuleni-2026-council.json").read_text(encoding="utf-8"))
    assert council["municipality_id"] == "EKU"
    assert (council["mdb_code"], council["mdb_vintage"], council["province_code"]) == ("EKU", "2021", "GP")
    assert (council["seats"], council["wards"], council["majority"]) == (224, 112, 113)
    assert (council["roster_rows"], council["roster_ward_seats"], council["roster_pr_seats"]) == (224, 112, 112)
    assert council["primary_sources"]["gazette"]["sha256"] == GAZETTE_SHA256
    assert council["primary_sources"]["gazette"]["pages"] == "40-43"
    assert council["coalition_status"]["value"] == "hung"
    assert council["executive_mayor"]["label"] == "Unknown"
    parties: dict[str, int] = {}
    for r in rows:
        parties[r["party"]] = parties.get(r["party"], 0) + 1
    assert parties["DEMOCRATIC ALLIANCE"] == 66
    assert parties["AFRICAN NATIONAL CONGRESS"] == 59
    assert parties["ACTIONSA"] == 40
    assert sum(parties.values()) == 224
    assert max(parties.values()) < council["majority"]


def test_committed_ekurhuleni_profiles_are_gazette_only_and_geo_tagged(repo_root: Path) -> None:
    eku_dir = PROFILES_ROOT / "ekurhuleni-2026"
    docs = load_profile_dir(eku_dir)
    assert len(docs) == 224
    slugs = {d["slug"] for _, d in docs}
    assert len(slugs) == 224
    roster = roster_index(load_metro_roster("ekurhuleni-2026"))
    for path, doc in docs:
        assert path.stem == doc["slug"] == slug_from_gazetted_name(doc["name"]["value"])
        assert doc["change"] == "CHG-PW-050"
        assert doc["council"]["value"] == "City of Ekurhuleni"
        assert (doc["mdb_code"], doc["mdb_vintage"], doc["province_code"]) == ("EKU", "2021", "GP")
        assert set(doc) == PUBLIC_ROLE_KEYS
        assert doc["court_matters"] == [] and doc["scandals"] == []
        assert check_profile(doc, drafts_root=repo_root, as_of=AS_OF, roster=roster) == []
        md = path.with_suffix(".md")
        assert md.is_file()

    others = {
        d["slug"]
        for slug in ("joburg-2026", "cape-town-2026", "tshwane-2026")
        for _, d in load_profile_dir(PROFILES_ROOT / slug)
    }
    held = {p.stem for p in (PROFILES_ROOT / "joburg-2026" / "_hold").glob("*.json")}
    assert slugs.isdisjoint(others | held)
    assert len(load_all_profile_dirs()) == 1165


def test_ekurhuleni_site_build_lists_council_and_keeps_draft_guardrails(tmp_path: Path) -> None:
    profiles = load_all_profile_dirs()
    out = tmp_path / "_site"
    manifest = build_site(out, profiles=profiles, now=NOW)
    assert manifest["profiles"] == 1165
    assert check_site(out, profiles=profiles) == []
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "City of Ekurhuleni: 224" in home
    assert "<td>City of Ekurhuleni</td>" in home
    assert "Disallow: /" in (out / "robots.txt").read_text(encoding="utf-8")
    for name in ("sitemap.xml", "llms.txt", "manifest.json"):
        assert (out / name).is_file()
    pages = list(out.rglob("*.html"))
    assert pages
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert 'content="noindex, nofollow"' in html
    eku_pages = [p for p in pages if p.parent.name in {d["slug"] for _, d in load_profile_dir(PROFILES_ROOT / "ekurhuleni-2026")}]
    assert len(eku_pages) == 224


def test_duplicate_ekurhuleni_slug_fails_dq(repo_root: Path) -> None:
    row = {
        "name": "AMINA EKURHULENIPR",
        "party": "SYNTHETIC PARTY",
        "seat_type": "PR",
        "ward_number": "",
        "ward_id": "",
        "pr_list_rank": "1",
        "council": "City of Ekurhuleni",
        "source_url": "https://example.test/gazette.pdf",
        "source_date": "2026-11-13",
        "source_page": "40",
        "retrieved_at": "2026-11-15T16:10:03+00:00",
    }
    from pwatch.dq import run

    p1 = stub_cv_profile(row, change="CHG-PW-050")
    p2 = stub_cv_profile(row, change="CHG-PW-050")
    assert p1["mdb_code"] == "EKU"
    res = run([p1, p2], drafts_root=repo_root, as_of=AS_OF)
    assert res["status"] == "fail"
    assert any("duplicate slug" in f for f in res["failures"])
