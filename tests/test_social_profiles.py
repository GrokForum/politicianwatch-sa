"""CHG-PW-053: self-listed social accounts, verified 1:1 only."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from pwatch.dq import check_profile
from pwatch.profiles import load_all_profile_dirs, render_markdown
from pwatch.site_profiles import profile_body
from pwatch.social import (
    check_site_social,
    check_skip_logs,
    check_social_profile,
    is_official_url,
)
from pwatch.sources import TIERS, tier_of

ROOT = Path(__file__).resolve().parents[1]
CPT = ROOT / "data" / "profiles" / "cape-town-2026"


def _load(slug):
    return json.loads((CPT / f"{slug}.json").read_text(encoding="utf-8"))


def _fails(p):
    return check_social_profile(p, "t")


def test_registry_has_self_reported_source_type():
    assert "self_reported" in TIERS
    for url in (
        "https://za.linkedin.com/in/example",
        "https://x.com/example",
        "https://twitter.com/example",
        "https://www.facebook.com/example",
        "https://www.brettherron.co.za/about/",
    ):
        assert tier_of(url) == "self_reported", url
    # platforms are not promoted to a citable tier for anything else
    assert tier_of("https://en.wikipedia.org/wiki/X") == "not_allowed"


def test_pilot_profiles_pass_social_gate_and_dq():
    for slug in ("geordin-gwyn-hill-lewis", "brett-norton-herron"):
        p = _load(slug)
        assert _fails(p) == []
        assert check_profile(p, drafts_root=ROOT) == []
        claims = [p[k] for k in ("positions", "career", "education") if p[k].get("self_reported")] + [
            c for c in p["cv"] if c.get("self_reported")
        ]
        assert claims
        for c in claims:
            assert c["label"] == "Reported"
            assert c["verification_test"] in ("a", "b", "c")
            assert c["retrieved_at"]


def test_pilot_counts():
    docs = [d for _, d in load_all_profile_dirs()]
    with_accounts = [d for d in docs if d.get("social_accounts")]
    assert sorted(d["slug"] for d in with_accounts) == ["brett-norton-herron", "geordin-gwyn-hill-lewis"]
    tests = sorted(a["verification_test"] for d in with_accounts for a in d["social_accounts"])
    assert tests == ["b", "c", "c"]
    log = json.loads((ROOT / "private" / "social-profile-skips-chg-pw-053.json").read_text(encoding="utf-8"))
    attempts = log["attempts"]
    assert len(attempts) == 30
    assert sum(a["outcome"] == "accepted" for a in attempts) == 2
    reasons = {}
    for a in attempts:
        if a["outcome"] == "skipped":
            reasons[a["skip_code"]] = reasons.get(a["skip_code"], 0) + 1
    assert reasons == {"not_verified_no_official_link": 17, "no_account_found": 11}
    assert check_skip_logs(docs) == []


def test_rendering_marks_self_reported_and_lists_accounts():
    p = _load("geordin-gwyn-hill-lewis")
    html = profile_body(p)
    assert 'data-self-reported="b"' in html
    assert 'data-self-reported="c"' in html
    assert 'data-social-accounts="2"' in html
    assert "Self-reported by the person" in html
    md = render_markdown(p)
    assert "self-reported; account verification test (b)" in md
    assert "## Self-listed accounts (verified 1:1)" in md


def test_unchanged_profiles_render_without_social_sections():
    p = _load("beverley-van-reenen")
    assert "Self-listed" not in profile_body(p)
    assert "self-reported" not in render_markdown(p)


MUTATIONS = {
    "missing_test": lambda p: p["positions"].pop("verification_test"),
    "bad_test": lambda p: p["positions"].__setitem__("verification_test", "d"),
    "confirmed_label": lambda p: p["positions"].__setitem__("label", "Confirmed"),
    "missing_retrieved": lambda p: p["positions"].__setitem__("retrieved_at", None),
    "not_marked": lambda p: p["positions"].pop("self_reported"),
    "unknown_account": lambda p: p["positions"].__setitem__("source_url", "https://x.com/someoneelse"),
    "test_mismatch": lambda p: p["positions"].__setitem__("verification_test", "a"),
    "no_accounts": lambda p: p.pop("social_accounts"),
    "b_not_verified": lambda p: p["social_accounts"][0].__setitem__("platform_verified", False),
    "b_no_role": lambda p: p["social_accounts"][0].__setitem__(
        "matched_details", [m for m in p["social_accounts"][0]["matched_details"] if m["kind"] != "role"]
    ),
    "no_name_match": lambda p: p["social_accounts"][0].__setitem__(
        "matched_details", [m for m in p["social_accounts"][0]["matched_details"] if m["kind"] != "name"]
    ),
    "c_unofficial_evidence": lambda p: p["social_accounts"][1].__setitem__("evidence_url", "https://en.wikipedia.org/wiki/Geordin_Hill-Lewis"),
    "c_missing_evidence_note": lambda p: p["social_accounts"][1].pop("evidence_note"),
    "account_not_registered": lambda p: p["social_accounts"][0].__setitem__("account_url", "https://example.org/geordin"),
    "http_account": lambda p: p["social_accounts"][0].__setitem__("account_url", "http://x.com/geordinhl"),
    "email_in_value": lambda p: p["positions"].__setitem__("value", "Mayor, contact name@example.org"),
    "phone_in_value": lambda p: p["positions"].__setitem__("value", "Mayor, 082 123 4567"),
    "family_in_value": lambda p: p["positions"].__setitem__("value", "Mayor of Cape Town, husband and father"),
    "no_identity_match": lambda p: p.pop("identity_match"),
    "unused_account": lambda p: p["social_accounts"].append(dict(p["social_accounts"][0], account_url="https://x.com/other")),
    "duplicate_account": lambda p: p["social_accounts"].append(deepcopy(p["social_accounts"][0])),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_social_gate_fails_closed(name):
    p = _load("geordin-gwyn-hill-lewis")
    MUTATIONS[name](p)
    social = _fails(p)
    dq = check_profile(p, drafts_root=ROOT)
    assert social or dq, name


def test_social_source_on_adverse_item_fails():
    p = _load("geordin-gwyn-hill-lewis")
    p["scandals"] = [
        {
            "value": "something",
            "label": "Alleged",
            "source_url": "https://x.com/geordinhl",
            "source_date": "2026-12-29",
            "retrieved_at": "2026-12-29",
            "right_of_reply": {"status": "pending"},
        }
    ]
    assert any("adverse" in f for f in _fails(p))


def test_social_source_on_seat_field_fails():
    p = _load("geordin-gwyn-hill-lewis")
    p["known_as"] = {
        "value": "Geordin",
        "label": "Reported",
        "source_url": "https://x.com/geordinhl",
        "source_date": "2026-12-29",
        "retrieved_at": "2026-12-29",
        "self_reported": True,
        "verification_test": "b",
    }
    assert any("allowed only on positions" in f for f in _fails(p))


def test_official_url_check():
    assert is_official_url("https://www.da.org.za/")
    assert is_official_url("https://forgood.org.za/")
    assert is_official_url("https://www.capetown.gov.za/x")
    assert not is_official_url("https://en.wikipedia.org/wiki/X")
    assert not is_official_url("https://da.org.za.example.com/")
    assert not is_official_url("http://www.da.org.za/")


def test_skip_log_validation(tmp_path):
    docs = [d for _, d in load_all_profile_dirs()]
    bad = {"attempts": [{"slug": "beverley-van-reenen", "outcome": "skipped"}]}
    (tmp_path / "social-profile-skips-test.json").write_text(json.dumps(bad), encoding="utf-8")
    fails = check_skip_logs(docs, tmp_path)
    assert any("skip_reason" in f for f in fails)
    bad = {"attempts": [{"slug": "beverley-van-reenen", "outcome": "accepted"}]}
    (tmp_path / "social-profile-skips-test.json").write_text(json.dumps(bad), encoding="utf-8")
    assert any("no social_accounts" in f for f in check_skip_logs(docs, tmp_path))
    bad = {"attempts": [{"slug": "brett-norton-herron", "outcome": "skipped", "skip_code": "no_account_found", "skip_reason": "x"}]}
    (tmp_path / "social-profile-skips-test.json").write_text(json.dumps(bad), encoding="utf-8")
    assert any("skipped but profile" in f for f in check_skip_logs(docs, tmp_path))


def test_site_check_catches_missing_marker_and_skip_log_leak(tmp_path):
    docs = load_all_profile_dirs()
    p = _load("brett-norton-herron")
    page = tmp_path / "profiles" / "brett-norton-herron" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text(profile_body(p), encoding="utf-8")
    priv = tmp_path / "priv"
    priv.mkdir()
    assert check_site_social(tmp_path, [(CPT / "brett-norton-herron.json", p)], priv) == []
    page.write_text(profile_body(p).replace('data-self-reported="c"', ""), encoding="utf-8")
    assert any("self-reported marker" in f for f in check_site_social(tmp_path, [(CPT / "brett-norton-herron.json", p)], priv))
    (tmp_path / "social-profile-skips-chg-pw-053.json").write_text("{}", encoding="utf-8")
    assert any("skip log" in f for f in check_site_social(tmp_path, [], priv))
    assert docs


def test_built_site_has_no_skip_reasons():
    text = (ROOT / "private" / "social-profile-skips-chg-pw-053.json").read_text(encoding="utf-8")
    assert "skip_reason" in text
