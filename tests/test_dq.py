"""DQ gate tests on synthetic profiles."""

from datetime import date
from copy import deepcopy

from pwatch.dq import EXIT_NOT_RELEASABLE, EXIT_OK, check_profile, exit_code, run
from pwatch.schema import fact


def test_clean_and_pending_adverse_profiles_pass(synthetic_profiles, repo_root):
    result = run(synthetic_profiles, drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert result["status"] == "pass"
    assert result["failure_count"] == 0
    assert exit_code(result) == EXIT_OK


def test_missing_label_fails(synthetic_profiles, repo_root):
    profiles = deepcopy(synthetic_profiles)
    profiles[0]["education"] = {
        "value": "a degree",
        "source_url": "https://example.test/x",
        "source_date": "2020-01-01",
        "retrieved_at": "2026-11-15T16:00:00+00:00",
    }  # no label
    failures = check_profile(profiles[0], drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert any("label" in f.lower() for f in failures)


def test_confirmed_fact_missing_source_fails(synthetic_profiles, repo_root):
    profiles = deepcopy(synthetic_profiles)
    profiles[0]["party"] = fact("SYNTHETIC PARTY", "Confirmed", None, "2026-11-13", "2026-11-15T16:00:00+00:00")
    failures = check_profile(profiles[0], drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert any("source URL" in f for f in failures)
    result = run(profiles, drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert result["status"] == "fail"
    assert exit_code(result) == EXIT_NOT_RELEASABLE


def test_unknown_placeholder_is_allowed_without_a_source(synthetic_profiles, repo_root):
    failures = check_profile(synthetic_profiles[0], drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert failures == []
    assert synthetic_profiles[0]["education"]["label"] == "Unknown"
    assert synthetic_profiles[0]["education"]["value"] is None
    assert synthetic_profiles[0]["education"]["source_url"] is None


def test_set_aside_public_protector_finding_must_be_disputed() -> None:
    """CHG-PW-007 (Janus on PR #7): same label for every set-aside PP finding."""
    from pwatch.dq import check_set_aside_label

    item = {"category": "Public Protector finding (review)", "matter_status": "cleared", "label": "Reported"}
    assert check_set_aside_label(item, "x") and "Disputed" in check_set_aside_label(item, "x")[0]
    assert check_set_aside_label(dict(item, label="Disputed"), "x") == []
    assert check_set_aside_label(dict(item, matter_status="unknown"), "x") == []
    assert check_set_aside_label(dict(item, category="Criminal charge"), "x") == []


def test_committed_set_aside_pp_items_are_consistent() -> None:
    from pwatch.profiles import load_profile_dir
    from pwatch.schema import iter_adverse_items

    labels = {
        d["slug"]: it["label"]
        for _, d in load_profile_dir()
        for _, it in iter_adverse_items(d)
        if str(it.get("category", "")).startswith("Public Protector finding") and it.get("matter_status") == "cleared"
    }
    assert labels == {"herman-samtseu-philip-mashaba": "Disputed", "otta-helene-maree": "Disputed"}


# CHG-PW-011: rule 6 owner-approved exception for sources carrying private personal details.
PI_URL = "https://news.example.test/interview"


def _pi_profile():
    from pwatch.settings import PI_SOURCE_NOTE

    approved = {
        "value": "A degree",
        "label": "Reported",
        "source_url": PI_URL,
        "source_date": "2023-06-17",
        "retrieved_at": "2026-11-17",
        "note": PI_SOURCE_NOTE,
        "owner_approved_pi_source": "2026-11-19 16:27 SAST (CHG-PW-011)",
    }
    return {"education": dict(approved), "career": dict(approved, value="A job"), "cv": [], "court_matters": [], "scandals": []}


def test_pi_source_allowance_passes_when_approved_and_noted():
    from pwatch.dq import check_pi_source_allowance

    assert check_pi_source_allowance(_pi_profile(), "p") == []


def test_pi_source_note_without_approval_fails():
    from pwatch.dq import check_pi_source_allowance

    p = _pi_profile()
    for k in ("education", "career"):
        del p[k]["owner_approved_pi_source"]
    assert any("without owner_approved_pi_source" in f for f in check_pi_source_allowance(p, "p"))


def test_pi_source_approval_needs_exact_note_format_and_link():
    from pwatch.dq import check_pi_source_allowance

    p = _pi_profile()
    p["education"]["note"] = "contains personal details"
    p["career"]["owner_approved_pi_source"] = "yes"
    fails = check_pi_source_allowance(p, "p")
    assert any("needs the note" in f for f in fails) and any("must read" in f for f in fails)
    p = _pi_profile()
    p["education"].update(label="Unknown", value=None, source_url=None)
    assert any("http(s) source link" in f for f in check_pi_source_allowance(p, "p"))


def test_pi_source_reuse_without_approval_fails():
    from pwatch.dq import check_pi_source_allowance

    p = _pi_profile()
    p["cv"] = [{"value": "x", "label": "Reported", "source_url": PI_URL, "source_date": "2023-06-17", "retrieved_at": "2026-11-17"}]
    assert any("cv[0]: cites an owner-approved" in f for f in check_pi_source_allowance(p, "p"))


def test_pi_source_approval_not_allowed_on_adverse_items():
    from pwatch.dq import check_pi_source_allowance

    p = _pi_profile()
    p["court_matters"] = [dict(p["education"], value="a matter")]
    assert any("adverse item" in f for f in check_pi_source_allowance(p, "p"))


def test_magwentshu_education_and_career_are_withheld_with_masked_option_a_links(repo_root):
    import json

    from pwatch.settings import WITHHELD_LABEL, WITHHELD_SOURCES_PATH
    from pwatch.withheld import entries_for, load_withheld_sources

    d = json.loads((repo_root / "data/profiles/joburg-2026/lubabalo-cecil-magwentshu.json").read_text(encoding="utf-8"))
    blob = json.dumps(d)
    assert "owner_approved_pi_source" not in blob
    for key in ("education", "career"):
        assert d[key]["label"] == WITHHELD_LABEL
        assert d[key]["value"] is None
        assert d[key]["source_url"] == "https://www.citizen.co.za/news/lubabalo-magwentshu-mmc-interview/"
        assert d[key]["source_date"] == "2023-06-17"
        assert d[key]["outlet"] == "The Citizen"
        also = d[key].get("also_sourced") or []
        assert len(also) == 1
        assert also[0]["source_url"] == "https://joburg.org.za/about_/government/Pages/Executive/MMCs/MMC-Community-Development.aspx"
        assert also[0]["source_date"] == "2026-11-19"
        assert also[0]["outlet"] == "City of Johannesburg"
        assert key not in d["unknown_fields"]
        assert entries_for(d["slug"], key, load_withheld_sources(WITHHELD_SOURCES_PATH))
    first = d["cv"][0]
    assert first["label"] == "Confirmed"
    assert first["source_url"].endswith("government-gazette-45447-2021-11-09.pdf")
    assert first["source_date"] == "2021-11-09" and first.get("source_page") == 50
    assert first["value"] == "Elected ATM PR councillor (City of Johannesburg), 2021 local government elections"
    assert "First year in council" not in first["value"]
    assert len(d["identity_match"]["matched_details"]) >= 2


def test_withheld_fact_option_a_validation_and_register_consistency(synthetic_profiles, repo_root, tmp_path, monkeypatch):
    import json
    from copy import deepcopy

    from pwatch.dq import check_profile
    from pwatch.settings import WITHHELD_LABEL
    from pwatch import withheld as withheld_mod

    private = tmp_path / "withheld-sources.json"
    slug = "synth-withheld"
    private.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "slug": slug,
                        "fact": "education",
                        "source_url": "https://news.example.test/held",
                        "source_date": "2023-06-17",
                        "title": "Example interview",
                        "outlet": "Example News",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(withheld_mod, "WITHHELD_SOURCES_PATH", private)

    p = deepcopy(synthetic_profiles[0])
    p["slug"] = slug
    p["identity_match"] = {"matched_details": ["Name matches gazette", "Party and council match gazette"]}
    p["education"] = {
        "value": None,
        "label": WITHHELD_LABEL,
        "source_url": "https://news.example.test/held",
        "source_date": "2023-06-17",
        "retrieved_at": "2026-11-15",
        "outlet": "Example News",
    }
    assert check_profile(p, drafts_root=repo_root, as_of=date(2026, 11, 15)) == []

    # Missing outlet fails
    p_no_outlet = deepcopy(p)
    del p_no_outlet["education"]["outlet"]
    assert any("outlet" in f for f in check_profile(p_no_outlet, drafts_root=repo_root, as_of=date(2026, 11, 15)))

    # Bad outlet (URL / domain / email / too long / repeats title) fails
    for bad_outlet in (
        "https://news.example.test/held",
        "news.example.test",
        "editor@example.test",
        "A" * 61,
        "Example interview",
    ):
        p_bad = deepcopy(p)
        p_bad["education"]["outlet"] = bad_outlet
        assert any("outlet" in f for f in check_profile(p_bad, drafts_root=repo_root, as_of=date(2026, 11, 15))), bad_outlet

    # Missing source_date fails
    p_no_date = deepcopy(p)
    p_no_date["education"]["source_date"] = None
    assert any("source_date" in f or "source date" in f for f in check_profile(p_no_date, drafts_root=repo_root, as_of=date(2026, 11, 15)))

    # Non-null value fails
    p["education"]["value"] = "a degree"
    assert any("must have a null value" in f for f in check_profile(p, drafts_root=repo_root, as_of=date(2026, 11, 15)))
    p["education"]["value"] = None

    # Private entry pointing at a fact that is no longer withheld fails
    p2 = deepcopy(p)
    p2["education"] = {"value": None, "label": "Unknown", "source_url": None, "source_date": None, "retrieved_at": None}
    assert any("does not match a" in f for f in check_profile(p2, drafts_root=repo_root, as_of=date(2026, 11, 15)))

    # Withheld fact with no matching entry in present register fails
    p3 = deepcopy(p)
    p3["slug"] = "other-slug"
    assert any("no matching entry" in f for f in check_profile(p3, drafts_root=repo_root, as_of=date(2026, 11, 15)))

    # Adverse Withheld item fails
    p4 = deepcopy(p)
    p4["court_matters"] = [
        {
            "value": None,
            "label": WITHHELD_LABEL,
            "source_url": "https://news.example.test/held",
            "source_date": "2023-06-17",
            "retrieved_at": "2026-11-15",
            "outlet": "Example News",
        }
    ]
    fails = check_profile(p4, drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert any("adverse item" in f for f in fails)


def test_withheld_fact_option_a_without_sidecar_passes_and_empty_register_fails(synthetic_profiles, repo_root, tmp_path, monkeypatch):
    import json
    from copy import deepcopy

    from pwatch.dq import check_profile
    from pwatch.settings import WITHHELD_LABEL
    from pwatch import withheld as withheld_mod

    p = deepcopy(synthetic_profiles[0])
    p["slug"] = "synth-withheld"
    p["identity_match"] = {"matched_details": ["Name matches gazette", "Party and council match gazette"]}
    p["education"] = {
        "value": None,
        "label": WITHHELD_LABEL,
        "source_url": "https://news.example.test/held",
        "source_date": "2023-06-17",
        "retrieved_at": "2026-11-15",
        "outlet": "Example News",
    }

    # Option A: missing private sidecar still passes when public fields are valid.
    missing = tmp_path / "no-such-register.json"
    monkeypatch.setattr(withheld_mod, "WITHHELD_SOURCES_PATH", missing)
    assert check_profile(p, drafts_root=repo_root, as_of=date(2026, 11, 15)) == []

    # An existing but empty private register file fails.
    empty = tmp_path / "empty-register.json"
    empty.write_text(json.dumps({"entries": []}), encoding="utf-8")
    monkeypatch.setattr(withheld_mod, "WITHHELD_SOURCES_PATH", empty)
    fails = check_profile(p, drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert any("private withheld-sources file is empty" in f for f in fails)
    assert any("no matching entry" in f for f in fails)
