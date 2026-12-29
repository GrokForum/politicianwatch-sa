"""CHG-PW-053: self-listed social accounts, verified 1:1 only."""

import json
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest

from pwatch.dq import check_profile
from pwatch.profiles import load_all_profile_dirs, render_markdown
from pwatch.site_profiles import profile_body
from pwatch.social import (
    check_site_social,
    check_tracked_skip_logs,
    check_skip_logs,
    check_social_profile,
    is_official_url,
)
from pwatch.sources import TIERS, tier_of

ROOT = Path(__file__).resolve().parents[1]
CPT = ROOT / "data" / "profiles" / "cape-town-2026"


def _load(slug):
    return json.loads((CPT / f"{slug}.json").read_text(encoding="utf-8"))


def _fixture():
    """In-memory synthetic example; it is not published profile data."""
    p = _load("geordin-gwyn-hill-lewis")
    xb = {
        "platform": "x",
        "account_url": "https://x.com/examplemayor",
        "display_name": "Geordin Hill-Lewis",
        "verification_test": "b",
        "platform_verified": True,
        "verification_badge": "x_grey_government",
        "matched_details": [
            {"kind": "name", "detail": "Example name match."},
            {"kind": "role", "detail": "Example role match."},
            {"kind": "municipality", "detail": "Example municipality match."},
        ],
        "evidence_url": None,
        "evidence_note": "Synthetic test account.",
        "retrieved_at": "2026-12-29",
    }
    lc = deepcopy(xb)
    lc.update(
        platform="linkedin",
        account_url="https://www.linkedin.com/in/example-mayor",
        verification_test="c",
        platform_verified=False,
        evidence_url="https://www.da.org.za/people/example",
        evidence_page_type="profile",
    )
    lc.pop("verification_badge")
    p["social_accounts"] = [xb, lc]

    def claim(value, acc):
        return {
            "value": value,
            "label": "Reported",
            "source_url": acc["account_url"],
            "source_date": "2026-12-29",
            "retrieved_at": "2026-12-29",
            "self_reported": True,
            "verification_test": acc["verification_test"],
        }

    p["positions"] = claim("Example mayoral position", xb)
    p["education"] = claim("Example education", lc)
    p["identity_match"] = {
        "matched_details": ["Example name match.", "Example role match."],
        "note": "Synthetic test.",
    }
    return p


def _fails(p):
    return check_social_profile(p, "t")


def test_registry_has_self_reported_source_type():
    assert "self_reported" in TIERS
    for url in (
        "https://za.linkedin.com/in/example",
        "https://x.com/example",
        "https://twitter.com/example",
        "https://www.facebook.com/example",
    ):
        assert tier_of(url) == "self_reported", url
    # platforms are not promoted to a citable tier for anything else
    assert tier_of("https://en.wikipedia.org/wiki/X") == "not_allowed"


def test_pilot_profiles_pass_social_gate_and_dq():
    for slug in ("geordin-gwyn-hill-lewis", "brett-norton-herron"):
        p = _load(slug)
        assert not p.get("social_accounts")
        assert _fails(p) == []
        assert check_profile(p, drafts_root=ROOT) == []
        assert "Self-listed" not in profile_body(p)


def test_fixture_passes_social_gate_and_dq():
    p = _fixture()
    assert _fails(p) == []
    assert check_profile(p, drafts_root=ROOT) == []
    for c in (p["positions"], p["education"]):
        assert c["label"] == "Reported"
        assert c["verification_test"] in ("a", "b", "c")
        assert c["retrieved_at"]


def test_pilot_counts():
    docs = [d for _, d in load_all_profile_dirs()]
    with_accounts = [d for d in docs if d.get("social_accounts")]
    assert with_accounts == []
    assert check_skip_logs(docs) == []


def test_rendering_marks_self_reported_and_lists_accounts():
    p = _fixture()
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
    "c_unofficial_evidence": lambda p: p["social_accounts"][1].__setitem__("evidence_url", "https://en.wikipedia.org/wiki/Example"),
    "c_missing_evidence_note": lambda p: p["social_accounts"][1].pop("evidence_note"),
    "account_not_registered": lambda p: p["social_accounts"][0].__setitem__("account_url", "https://example.org/examplemayor"),
    "http_account": lambda p: p["social_accounts"][0].__setitem__("account_url", "http://x.com/examplemayor"),
    "email_in_value": lambda p: p["positions"].__setitem__("value", "Mayor, contact name@example.org"),
    "phone_in_value": lambda p: p["positions"].__setitem__("value", "Mayor, 082 123 4567"),
    "family_in_value": lambda p: p["positions"].__setitem__("value", "Mayor of Cape Town, husband and father"),
    "no_identity_match": lambda p: p.pop("identity_match"),
    "unused_account": lambda p: p["social_accounts"].append(dict(p["social_accounts"][0], account_url="https://x.com/other")),
    "duplicate_account": lambda p: p["social_accounts"].append(deepcopy(p["social_accounts"][0])),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_social_gate_fails_closed(name):
    p = _fixture()
    MUTATIONS[name](p)
    social = _fails(p)
    dq = check_profile(p, drafts_root=ROOT)
    assert social or dq, name


def test_social_source_on_adverse_item_fails():
    p = _fixture()
    p["scandals"] = [
        {
            "value": "something",
            "label": "Alleged",
            "source_url": "https://x.com/examplemayor",
            "source_date": "2026-12-29",
            "retrieved_at": "2026-12-29",
            "right_of_reply": {"status": "pending"},
        }
    ]
    assert any("adverse" in f for f in _fails(p))


def test_social_source_on_seat_field_fails():
    p = _fixture()
    p["known_as"] = {
        "value": "Geordin",
        "label": "Reported",
        "source_url": "https://x.com/examplemayor",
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
    docs = [d for d in docs if d.get("slug") != "geordin-gwyn-hill-lewis"] + [_fixture()]
    bad = {"attempts": [{"slug": "beverley-van-reenen", "outcome": "skipped"}]}
    (tmp_path / "social-profile-skips-test.json").write_text(json.dumps(bad), encoding="utf-8")
    fails = check_skip_logs(docs, tmp_path)
    assert any("skip_reason" in f for f in fails)
    bad = {"attempts": [{"slug": "beverley-van-reenen", "outcome": "accepted"}]}
    (tmp_path / "social-profile-skips-test.json").write_text(json.dumps(bad), encoding="utf-8")
    assert any("no social_accounts" in f for f in check_skip_logs(docs, tmp_path))
    bad = {"attempts": [{"slug": "geordin-gwyn-hill-lewis", "outcome": "skipped", "skip_code": "no_account_found", "skip_reason": "x"}]}
    (tmp_path / "social-profile-skips-test.json").write_text(json.dumps(bad), encoding="utf-8")
    assert any("skipped but profile" in f for f in check_skip_logs(docs, tmp_path))


def test_site_check_catches_missing_marker_and_skip_log_leak(tmp_path):
    docs = load_all_profile_dirs()
    p = _fixture()
    page = tmp_path / "profiles" / "geordin-gwyn-hill-lewis" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text(profile_body(p), encoding="utf-8")
    priv = tmp_path / "priv"
    priv.mkdir()
    assert check_site_social(tmp_path, [(CPT / "geordin-gwyn-hill-lewis.json", p)], priv) == []
    page.write_text(profile_body(p).replace('data-self-reported="c"', ""), encoding="utf-8")
    assert any("self-reported marker" in f for f in check_site_social(tmp_path, [(CPT / "geordin-gwyn-hill-lewis.json", p)], priv))
    (tmp_path / "social-profile-skips-chg-pw-053.json").write_text("{}", encoding="utf-8")
    assert any("skip log" in f for f in check_site_social(tmp_path, [], priv))
    assert docs


@pytest.mark.parametrize(
    "platform,url,badge,visible",
    [
        ("x", "https://x.com/examplemayor", "x_grey_government", None),
        ("x", "https://twitter.com/examplemayor", "x_gold_organisation", None),
        ("linkedin", "https://www.linkedin.com/in/example-mayor-verified", "linkedin_identity_verified", True),
    ],
)
def test_b_accepts_identity_or_affiliation_badges(platform, url, badge, visible):
    p = _fixture()
    acc = p["social_accounts"][0]
    acc.update(platform=platform, account_url=url, verification_badge=badge)
    if visible is not None:
        acc["badge_publicly_visible"] = visible
    p["positions"]["source_url"] = url
    assert _fails(p) == []


@pytest.mark.parametrize(
    "platform,url,badge,visible",
    [
        ("x", "https://x.com/examplemayor", "blue", None),
        ("x", "https://x.com/examplemayor", "x_blue", None),
        ("x", "https://x.com/examplemayor", None, None),
        ("x", "https://x.com/examplemayor", "X_GREY_GOVERNMENT ", None),
        ("x", "https://x.com/examplemayor", "linkedin_identity_verified", True),
        ("linkedin", "https://www.linkedin.com/in/example-mayor-verified", "linkedin_identity_verified", False),
        ("linkedin", "https://www.linkedin.com/in/example-mayor-verified", "linkedin_identity_verified", None),
        ("facebook", "https://www.facebook.com/examplemayor", "x_grey_government", True),
        ("x", "https://www.facebook.com/examplemayor", "x_grey_government", True),
    ],
)
def test_b_rejects_other_verification_marks(platform, url, badge, visible):
    p = _fixture()
    acc = p["social_accounts"][0]
    acc.update(platform=platform, account_url=url)
    acc.pop("verification_badge")
    if badge is not None:
        acc["verification_badge"] = badge
    if visible is not None:
        acc["badge_publicly_visible"] = visible
    p["positions"]["source_url"] = url
    assert any("test b needs" in f for f in _fails(p))
    assert check_profile(p, drafts_root=ROOT)


@pytest.mark.parametrize(
    "url",
    [
        "https://forgood.org.za/",
        "https://www.da.org.za",
        "https://www.da.org.za/index.html",
        "https://www.da.org.za/en-za/",
        "https://www.da.org.za/?ref=profile#leader",
        "https://www.da.org.za/%2F",
    ],
)
def test_c_rejects_homepages(url):
    p = _fixture()
    p["social_accounts"][1]["evidence_url"] = url
    assert any("not a homepage" in f for f in _fails(p))


@pytest.mark.parametrize("kind", [None, "homepage", "news", "document"])
def test_c_needs_profile_or_people_page(kind):
    p = _fixture()
    acc = p["social_accounts"][1]
    if kind is None:
        acc.pop("evidence_page_type")
    else:
        acc["evidence_page_type"] = kind
    assert any("evidence_page_type" in f for f in _fails(p))


def test_c_accepts_people_page_and_needs_role():
    p = _fixture()
    acc = p["social_accounts"][1]
    acc.update(evidence_url="https://forgood.org.za/good-team/", evidence_page_type="people_page")
    assert _fails(p) == []
    acc["matched_details"] = [m for m in acc["matched_details"] if m["kind"] != "role"]
    assert any("test c needs a role match" in f for f in _fails(p))


def test_repository_tracks_no_skip_logs():
    assert check_tracked_skip_logs(ROOT) == []


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "README.md").write_text("Example repository.\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    return repo


@pytest.mark.parametrize(
    "name,content",
    [
        ("private/social-profile-skips-test.json", "{}"),
        ("data/SOCIAL-PROFILE-SKIPS-test.csv", "a,b\n"),
        ("notes/skip_log.txt", "nothing\n"),
        ("data/records.json", json.dumps({"attempts": [{"slug": "example", "skip_reason": "not verified"}]})),
        ("data/records.jsonl", json.dumps({"slug": "example", "skip_code": "no_account_found"}) + "\n"),
        ("data/escaped.json", '{"skip_' + chr(92) + 'u0072eason": "not verified"}'),
    ],
)
def test_tracked_skip_logs_fail(tmp_path, name, content):
    repo = _repo(tmp_path)
    assert check_tracked_skip_logs(repo) == []
    f = repo / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "-f", name], check=True)
    assert any(name in fail for fail in check_tracked_skip_logs(repo))
    # Removing only the working copy does not untrack the file.
    f.unlink()
    assert any(name in fail for fail in check_tracked_skip_logs(repo))
    subprocess.run(["git", "-C", str(repo), "rm", "-q", "--cached", name], check=True)
    assert check_tracked_skip_logs(repo) == []


def test_exported_tree_skip_log_fails(tmp_path):
    export = tmp_path / "export"
    export.mkdir()
    (export / "README.md").write_text("Example export.\n", encoding="utf-8")
    assert check_tracked_skip_logs(export) == []
    (export / "records.json").write_text('{"skip_reason": "not verified"}', encoding="utf-8")
    assert check_tracked_skip_logs(export)


def test_repository_check_fails_closed_on_broken_git(tmp_path):
    repo = tmp_path / "broken"
    repo.mkdir()
    (repo / ".git").write_text("gitdir: missing\n", encoding="utf-8")
    assert any("could not run" in f for f in check_tracked_skip_logs(repo))


def test_dq_and_site_checks_run_repository_skip_log_gate(monkeypatch, tmp_path, capsys):
    import pwatch.social as social
    from pwatch import cli
    from pwatch.site import check_site

    message = "example: skip log is tracked in the repository"
    monkeypatch.setattr(social, "check_tracked_skip_logs", lambda *a, **k: [message])
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    assert message in check_site(tmp_path)

    args = cli.build_parser().parse_args(["dq"])
    assert cli.cmd_dq(args) != 0
    assert message in capsys.readouterr().out


# --- Extended test (a), 29 December 2026: an official source names the person and points to the account ---

from pwatch.social import official_social_post_account  # noqa: E402


def _test_a(kind="official_social_post", evidence="https://x.com/CityofCT/status/1234567890"):
    p = _fixture()
    acc = p["social_accounts"][0]
    acc.update(
        verification_test="a",
        platform_verified=False,
        evidence_url=evidence,
        evidence_kind=kind,
        evidence_names_person=True,
        evidence_points_to_account=True,
        evidence_note="Synthetic official post naming the person and mentioning the account.",
    )
    acc.pop("verification_badge", None)
    if kind == "official_social_post":
        acc["evidence_is_repost"] = False
    p["positions"]["verification_test"] = "a"
    return p


def test_a_accepts_official_social_post():
    p = _test_a()
    assert _fails(p) == []
    assert check_profile(p, drafts_root=ROOT) == []
    assert 'data-self-reported="a"' in profile_body(p)


def test_a_accepts_official_page_including_party_person_page():
    for url in ("https://www.da.org.za/people/example", "https://www.capetown.gov.za/x", "https://forgood.org.za/good-team/"):
        p = _test_a("official_page", url)
        assert _fails(p) == [], url


A_MUTATIONS = {
    "no_kind": lambda a: a.pop("evidence_kind"),
    "bad_kind": lambda a: a.__setitem__("evidence_kind", "party_homepage"),
    "not_named": lambda a: a.__setitem__("evidence_names_person", False),
    "named_missing": lambda a: a.pop("evidence_names_person"),
    "not_pointing": lambda a: a.__setitem__("evidence_points_to_account", False),
    "pointing_missing": lambda a: a.pop("evidence_points_to_account"),
    "repost": lambda a: a.__setitem__("evidence_is_repost", True),
    "repost_missing": lambda a: a.pop("evidence_is_repost"),
    "repost_string": lambda a: a.__setitem__("evidence_is_repost", "false"),
    "unlisted_account": lambda a: a.__setitem__("evidence_url", "https://x.com/randomfan/status/1234567890"),
    "persons_own_post": lambda a: a.__setitem__("evidence_url", "https://x.com/examplemayor/status/1234567890"),
    "profile_not_post": lambda a: a.__setitem__("evidence_url", "https://x.com/CityofCT"),
    "official_page_as_post": lambda a: a.__setitem__("evidence_url", "https://www.capetown.gov.za/x"),
    "http_post": lambda a: a.__setitem__("evidence_url", "http://x.com/CityofCT/status/1234567890"),
    "lookalike_host": lambda a: a.__setitem__("evidence_url", "https://x.com.example.org/CityofCT/status/1234567890"),
    "missing_evidence": lambda a: a.pop("evidence_url"),
    "missing_note": lambda a: a.pop("evidence_note"),
}


@pytest.mark.parametrize("name", sorted(A_MUTATIONS))
def test_a_official_social_post_fails_closed(name):
    p = _test_a()
    A_MUTATIONS[name](p["social_accounts"][0])
    assert _fails(p) or check_profile(p, drafts_root=ROOT), name


def test_a_official_page_rejects_social_post_and_unofficial_pages():
    for url in ("https://x.com/CityofCT/status/1234567890", "https://en.wikipedia.org/wiki/Example", "https://example.org/"):
        p = _test_a("official_page", url)
        assert _fails(p), url


def test_official_social_post_account_parsing():
    assert official_social_post_account("https://x.com/CityofCT/status/2130180928794140734") == "x:cityofct"
    assert official_social_post_account("https://twitter.com/Our_DA/status/1") == "x:our_da"
    assert official_social_post_account("https://www.instagram.com/cityofct/p/DhCfB2qFDEg/") == "instagram:cityofct"
    assert official_social_post_account("https://www.facebook.com/CityofCT/posts/123") == "facebook:cityofct"
    assert official_social_post_account("https://www.linkedin.com/posts/cityofct_meet-activity-1-abcd") == "linkedin:cityofct"
    for bad in (
        "https://x.com/i/status/1",
        "https://x.com/CityofCT",
        "https://x.com/CityofCT/status/abc",
        "https://www.instagram.com/cityofct/",
        "https://www.facebook.com/CityofCT",
        "https://x.com/someone/status/1",
        None,
        "not a url",
    ):
        assert official_social_post_account(bad) is None, bad
