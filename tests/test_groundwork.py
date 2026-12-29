"""CHG-PW-048: Wave 2 shared groundwork tests (geo key, sitemap.xml, llms.txt, manifest.json, guardrails)."""

from __future__ import annotations

import copy
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from pwatch.coalitions import check_coalitions, load_coalitions
from pwatch.dq import run as run_dq
from pwatch.geo import (
    ACTIVE_MDB_VINTAGE,
    COALITION_ID_TO_MDB,
    GEO_REF_LOCK_PATH,
    METRO_GEO,
    PROVINCE_CODES,
    check_geo_fields,
    check_geo_ref_lock,
    geo_for_council,
    load_geo_ref_lock,
)
from pwatch.profiles import load_all_profile_dirs, stub_cv_profile
from pwatch.roster import row_to_profile
from pwatch.settings import METRO_SPECS, REPO_ROOT
from pwatch.site import (
    LICENCE_LINE,
    LLMS_DRAFT_STATUS,
    PRIVACY_EMAIL,
    ROBOTS_TXT,
    SITE_ID,
    SITE_NAME,
    SITE_URL,
    SITEMAP_NS,
    build_site,
    check_llms_txt,
    check_manifest,
    check_site,
    check_sitemap,
)

NOW = datetime(2026, 12, 20, 8, 30, tzinfo=timezone.utc)


def test_geo_ref_lock_pinned_to_geo_v1_0_0() -> None:
    assert GEO_REF_LOCK_PATH.is_file()
    assert check_geo_ref_lock() == []
    lock = load_geo_ref_lock()
    assert lock["tag"] == "geo-v1.0.0"
    assert lock["commit_sha"] == "5174759ec5e18638d671f523521a4ebffddc5503"
    assert lock["mdb_vintage"] == "2021"


def test_geo_ref_lock_fails_closed_on_missing_or_bad_fields(tmp_path: Path) -> None:
    missing = tmp_path / "geo-ref.lock.json"
    assert any("missing" in f for f in check_geo_ref_lock(missing))

    bad = tmp_path / "bad.lock.json"
    bad.write_text(json.dumps({"tag": "v1", "commit_sha": "abc", "mdb_vintage": "2016"}), encoding="utf-8")
    fails = check_geo_ref_lock(bad)
    assert any("tag" in f for f in fails)
    assert any("commit_sha" in f for f in fails)
    assert any("mdb_vintage" in f for f in fails)


def test_metro_specs_and_roster_inherit_geo_keys() -> None:
    assert len(METRO_SPECS) == 8
    for code, spec in METRO_SPECS.items():
        assert spec["mdb_code"] == code
        assert spec["mdb_vintage"] == ACTIVE_MDB_VINTAGE
        assert spec["province_code"] in PROVINCE_CODES
        assert spec["province_code"] == METRO_GEO[code]["province_code"]

    prof = row_to_profile({"name": "JANE DOE", "party": "DA", "seat_type": "PR", "council": "City of Cape Town"})
    assert prof["mdb_code"] == "CPT"
    assert prof["mdb_vintage"] == "2021"
    assert prof["province_code"] == "WC"

    stub = stub_cv_profile(prof)
    assert stub["mdb_code"] == "CPT"
    assert stub["mdb_vintage"] == "2021"
    assert stub["province_code"] == "WC"

    # Non-municipal entities stay explicit JSON null.
    non_muni = geo_for_council("National Assembly")
    assert non_muni == {"mdb_code": None, "mdb_vintage": None, "province_code": None}
    assert check_geo_fields(non_muni, locator="mp[0]", require_municipal=False) == []


def test_committed_profiles_and_coalitions_are_geo_tagged() -> None:
    docs = load_all_profile_dirs()
    assert len(docs) == 1165
    for _, doc in docs:
        assert doc["mdb_code"] in {"JHB", "CPT", "TSH", "EKU", "ETH"}
        assert doc["mdb_vintage"] == "2021"
        assert doc["province_code"] in PROVINCE_CODES

    coal = load_coalitions()
    assert len(coal["metros"]) == 8
    for m in coal["metros"]:
        want_mdb = COALITION_ID_TO_MDB[m["id"]]
        assert m["mdb_code"] == want_mdb
        assert m["mdb_vintage"] == "2021"
        assert m["province_code"] == METRO_GEO[want_mdb]["province_code"]


def test_dq_fails_closed_on_bad_geo_fields_or_missing_lock(tmp_path: Path) -> None:
    sample = row_to_profile({"name": "JANE DOE", "party": "DA", "seat_type": "PR", "council": "City of Johannesburg"})

    bad_prov = copy.deepcopy(sample)
    bad_prov["province_code"] = "GT"
    res = run_dq([bad_prov], require_geo=True)
    assert res["status"] == "fail"
    assert any("province_code" in f for f in res["failures"])

    bad_vintage = copy.deepcopy(sample)
    bad_vintage["mdb_vintage"] = "2016"
    res2 = run_dq([bad_vintage], require_geo=True)
    assert res2["status"] == "fail"
    assert any("mdb_vintage" in f for f in res2["failures"])

    res3 = run_dq([sample], require_geo=True, geo_lock_path=tmp_path / "missing.lock.json")
    assert res3["status"] == "fail"
    assert any("geo-ref.lock.json" in f for f in res3["failures"])


def test_coalitions_gate_fails_closed_on_bad_geo() -> None:
    doc = load_coalitions()
    bad = copy.deepcopy(doc)
    bad["metros"][5]["mdb_code"] = "NMB"  # must be official MDB code NMA
    bad["metros"][0]["province_code"] = "GT"  # must be GP
    fails = check_coalitions(bad)
    assert any("NMB.mdb_code" in f for f in fails)
    assert any("JHB.province_code" in f for f in fails)


def test_sitemap_llms_manifest_and_guardrails(tmp_path: Path) -> None:
    out = tmp_path / "_site"
    sample = stub_cv_profile(
        row_to_profile({"name": "JANE DOE", "party": "DA", "seat_type": "PR", "council": "City of Johannesburg"})
    )
    build_site(out, profiles=[(tmp_path / "jane-doe.json", sample)], commit="0" * 40, now=NOW)
    assert check_site(out) == []

    # 1. robots.txt guardrail stays Disallow: /
    assert (out / "robots.txt").read_text(encoding="utf-8") == ROBOTS_TXT

    # 2. sitemap.xml
    sm = (out / "sitemap.xml").read_text(encoding="utf-8")
    root = ET.fromstring(sm)
    assert root.tag == f"{{{SITEMAP_NS}}}urlset"
    locs = [el.findtext(f"{{{SITEMAP_NS}}}loc") for el in root.findall(f"{{{SITEMAP_NS}}}url")]
    assert f"{SITE_URL}/" in locs
    assert f"{SITE_URL}/method/" in locs
    assert f"{SITE_URL}/privacy/" in locs
    assert f"{SITE_URL}/coalitions/" in locs
    assert f"{SITE_URL}/profiles/jane-doe/" in locs
    assert all("404.html" not in (u or "") for u in locs)
    assert all("/changes/" not in (u or "") for u in locs)
    assert all("/data/" not in (u or "") for u in locs)

    # 3. llms.txt
    llms = (out / "llms.txt").read_text(encoding="utf-8")
    assert f"# {SITE_NAME}" in llms
    assert LLMS_DRAFT_STATUS in llms
    assert LICENCE_LINE in llms
    assert f"Contact: {PRIVACY_EMAIL}" in llms
    assert f"{SITE_URL}/method/" in llms
    assert f"{SITE_URL}/privacy/" in llms
    assert f"{SITE_URL}/sitemap.xml" in llms
    assert f"{SITE_URL}/manifest.json" in llms

    # 4. manifest.json
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["site_id"] == SITE_ID
    assert m["indexable"] is False
    assert m["cadence_days"] == 7
    assert m["methodology_url"] == f"{SITE_URL}/method/"
    assert m["geo_ref"]["tag"] == "geo-v1.0.0"
    assert m["geo_ref"]["mdb_vintage"] == "2021"
    assert "sitemap.xml" in m["files"]
    assert "llms.txt" in m["files"]

    # 5. Fail-closed checks on mutated sitemap.xml, llms.txt, manifest.json
    (out / "sitemap.xml").write_text(
        sm.replace("</urlset>", f"  <url><loc>{SITE_URL}/404.html</loc><lastmod>2026-12-20</lastmod></url>\n</urlset>"),
        encoding="utf-8",
    )
    assert any("forbidden entry" in f for f in check_sitemap(out))

    (out / "llms.txt").write_text(llms.replace(PRIVACY_EMAIL, "other@example.com"), encoding="utf-8")
    assert any("e-mail address" in f for f in check_llms_txt(out))

    m["indexable"] = True
    (out / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    assert any("indexable" in f for f in check_manifest(out))

    # 6. changes/ intact in repo
    assert (REPO_ROOT / "itil" / "changes" / "CHG-PW-048-shared-groundwork.md").is_file()
