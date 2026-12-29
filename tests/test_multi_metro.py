"""Multi-metro expansion and City of Cape Town 2026 councillor roster (CHG-PW-047)."""

from __future__ import annotations

import csv
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from pwatch.dq import check_profile, run
from pwatch.parsers.gazette import ParseError, parse_metro_text
from pwatch.profiles import (
    load_all_held_profiles,
    load_all_profile_dirs,
    load_profile_dir,
    roster_index,
    slug_from_gazetted_name,
    stub_cv_profile,
)
from pwatch.roster import load_all_rosters, load_metro_roster, row_to_profile
from pwatch.settings import PROFILES_DIR, PROFILES_ROOT, ROSTER_DIR
from pwatch.site import build_site, check_site

NOW = datetime(2026, 12, 19, 14, 0, tzinfo=timezone.utc)
AS_OF = date(2026, 12, 19)


SYNTHETIC_CPT_AND_TSH = (
    "Header page 1\f"
    "Western Cape   CPT - City of Cape Town   SYNTHETIC PARTY   19100001   CAPEWARD   SIPHO   MC Ward\n"
    "Western Cape   CPT - City of Cape Town   SYNTHETIC PARTY   PR(1)      CAPEPR     AMINA   MC PR\n"
    "Gauteng        TSH - City of Tshwane     SYNTHETIC PARTY   79900005   TSHWARD    LERATO  MC Ward\n"
)


def test_parse_metro_text_parses_cpt_and_tsh_independently() -> None:
    cpt_rows = parse_metro_text(SYNTHETIC_CPT_AND_TSH, "CPT")
    assert len(cpt_rows) == 2
    by_name = {r["name"]: r for r in cpt_rows}
    w = by_name["SIPHO CAPEWARD"]
    assert w["council"] == "City of Cape Town"
    assert w["seat_type"] == "ward"
    assert w["ward_number"] == 1
    assert w["ward_id"] == "19100001"
    assert w["pr_list_rank"] is None
    assert w["source_page"] == 2
    pr = by_name["AMINA CAPEPR"]
    assert pr["seat_type"] == "PR"
    assert pr["ward_number"] is None
    assert pr["ward_id"] is None
    assert pr["pr_list_rank"] == 1

    tsh_rows = parse_metro_text(SYNTHETIC_CPT_AND_TSH, "TSH")
    assert len(tsh_rows) == 1
    assert tsh_rows[0]["council"] == "City of Tshwane"
    assert tsh_rows[0]["ward_id"] == "79900005"


def test_parse_metro_text_rejects_unknown_metro_and_malformed_lines() -> None:
    with pytest.raises(ValueError, match="unknown metro code"):
        parse_metro_text(SYNTHETIC_CPT_AND_TSH, "ZZZ")
    with pytest.raises(ParseError):
        parse_metro_text("Western Cape   CPT - City of Cape Town   BROKEN LINE", "CPT")


def test_committed_cape_town_roster_and_profiles_match_gazette_55741(repo_root: Path) -> None:
    csv_path = ROSTER_DIR / "cape-town-2026.csv"
    council_path = ROSTER_DIR / "cape-town-2026-council.json"
    cpt_dir = PROFILES_ROOT / "cape-town-2026"

    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 235
    wards = sorted(int(r["ward_number"]) for r in rows if r["seat_type"] == "ward")
    prs = [r for r in rows if r["seat_type"] == "PR"]
    assert wards == list(range(1, 119))
    assert len(prs) == 117
    assert all(r["council"] == "City of Cape Town" for r in rows)
    assert all(r["ward_id"].startswith("19100") for r in rows if r["seat_type"] == "ward")

    council_doc = json.loads(council_path.read_text(encoding="utf-8"))
    assert council_doc["municipality_id"] == "CPT"
    assert council_doc["seats"] == 235
    assert council_doc["wards"] == 118
    assert council_doc["majority"] == 118
    assert council_doc["roster_rows"] == 235

    cpt_active = load_profile_dir(cpt_dir)
    assert len(cpt_active) == 235
    cpt_slugs = {d["slug"] for _, d in cpt_active}
    assert len(cpt_slugs) == 235
    assert all(d.get("change") == "CHG-PW-047" for _, d in cpt_active)
    assert all(p.stem == slug_from_gazetted_name(d["name"]["value"]) for p, d in cpt_active)

    jhb_slugs = {d["slug"] for _, d in load_profile_dir(PROFILES_DIR)}
    assert cpt_slugs.isdisjoint(jhb_slugs)

    roster = roster_index(load_metro_roster("cape-town-2026"))
    assert check_profile(cpt_active[0][1], drafts_root=repo_root, as_of=AS_OF, roster=roster) == []


def test_load_all_rosters_and_profiles_span_active_metros() -> None:
    assert len(load_all_rosters()) == 1166
    assert len(load_all_profile_dirs()) == 1165
    assert len(load_all_held_profiles()) == 1


def test_roster_index_disambiguates_same_name_across_councils(repo_root: Path) -> None:
    jhb_row = {
        "name": "SIPHO SHAREDNAME",
        "party": "SYNTHETIC PARTY",
        "seat_type": "ward",
        "ward_number": "1",
        "ward_id": "79800001",
        "pr_list_rank": "",
        "council": "City of Johannesburg",
        "source_url": "https://example.test/gazette.pdf",
        "source_date": "2026-11-13",
        "source_page": "43",
        "retrieved_at": "2026-11-15T16:10:03+00:00",
    }
    cpt_row = dict(jhb_row, ward_number="2", ward_id="19100002", council="City of Cape Town", source_page="137")
    idx = roster_index([row_to_profile(jhb_row), row_to_profile(cpt_row)])
    assert len(idx) == 2
    p_jhb = stub_cv_profile(jhb_row, change="CHG-PW-047")
    p_cpt = stub_cv_profile(cpt_row, change="CHG-PW-047")
    assert check_profile(p_jhb, drafts_root=repo_root, as_of=AS_OF, roster=idx) == []
    assert check_profile(p_cpt, drafts_root=repo_root, as_of=AS_OF, roster=idx) == []


def test_dq_run_fails_on_duplicate_slugs(repo_root: Path) -> None:
    row = {
        "name": "THABO DUPLICATE",
        "party": "SYNTHETIC PARTY",
        "seat_type": "ward",
        "ward_number": "1",
        "ward_id": "19100001",
        "pr_list_rank": "",
        "council": "City of Cape Town",
        "source_url": "https://example.test/gazette.pdf",
        "source_date": "2026-11-13",
        "source_page": "137",
        "retrieved_at": "2026-11-15T16:10:03+00:00",
    }
    p1 = stub_cv_profile(row, change="CHG-PW-047")
    p2 = stub_cv_profile(row, change="CHG-PW-047")
    res = run([p1, p2], drafts_root=repo_root, as_of=AS_OF)
    assert res["status"] == "fail"
    assert any("duplicate slug" in f for f in res["failures"])


def test_multi_metro_site_build_renders_council_column_and_breakdown(tmp_path: Path) -> None:
    jhb_row = {
        "name": "THABO JOBURG",
        "party": "SYNTHETIC PARTY",
        "seat_type": "ward",
        "ward_number": "1",
        "ward_id": "79800001",
        "pr_list_rank": "",
        "council": "City of Johannesburg",
        "source_url": "https://example.test/gazette.pdf",
        "source_date": "2026-11-13",
        "source_page": "43",
        "retrieved_at": "2026-11-15T16:10:03+00:00",
    }
    cpt_row = dict(
        jhb_row,
        name="AMINA CAPETOWN",
        ward_number="2",
        ward_id="19100002",
        council="City of Cape Town",
        source_page="137",
    )
    profiles = [
        (tmp_path / "thabo-joburg.json", stub_cv_profile(jhb_row, change="CHG-PW-013")),
        (tmp_path / "amina-capetown.json", stub_cv_profile(cpt_row, change="CHG-PW-047")),
    ]
    out = tmp_path / "_site"
    manifest = build_site(out, profiles=profiles, now=NOW)
    assert manifest["profiles"] == 2
    assert check_site(out, profiles=profiles) == []
    home = (out / "index.html").read_text(encoding="utf-8")
    assert '<th scope="col">Council</th>' in home
    assert "City of Cape Town: 1; City of Johannesburg: 1" in home
    assert "<td>City of Cape Town</td>" in home
    assert "<td>City of Johannesburg</td>" in home
