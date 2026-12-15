"""CHG-PW-025: CoalitionWatch data, five labels, public-role-only rules and the right-of-reply pending rule."""

from __future__ import annotations

import json
import re
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from pwatch.cli import main
from pwatch.coalitions import (
    COALITIONS_PATH,
    EVENT_TYPES,
    LABELS,
    MEMBER_ROLES,
    METRO_IDS,
    OFFICES,
    TEAM_STATUSES,
    check_coalitions,
    coalition_warnings,
    iter_claims,
    load_coalitions,
    summary,
)
from pwatch.profiles import load_profile_dir
from pwatch.settings import COALITIONS_SCHEMA_PATH, PROFILES_DIR, REPO_ROOT

AS_OF = date(2026, 12, 15)
PROFILE_LABELS = ("Confirmed", "Reported", "Unknown", "Withheld (POPIA)")


@pytest.fixture(scope="module")
def doc() -> dict[str, Any]:
    return load_coalitions()


@pytest.fixture(scope="module")
def profiles() -> dict[str, dict[str, Any]]:
    return {d["slug"]: d for _, d in load_profile_dir(PROFILES_DIR)}


def gate(d: dict[str, Any], profiles=None) -> list[str]:
    return check_coalitions(d, as_of=AS_OF, profiles=profiles, drafts_root=REPO_ROOT)


def metro(d: dict[str, Any], mid: str) -> dict[str, Any]:
    return next(m for m in d["metros"] if m["id"] == mid)


def office(d: dict[str, Any], mid: str, name: str) -> dict[str, Any]:
    return next(o for o in metro(d, mid)["office_bearers"] if o["office"] == name)


def failures_with(fails: list[str], text: str) -> list[str]:
    return [f for f in fails if text in f]


# --- shipped data ---------------------------------------------------------------------------------------------


def test_shipped_data_passes_the_gate(doc, profiles) -> None:
    assert gate(doc, profiles) == []
    assert coalition_warnings(doc) == []


def test_all_eight_metros_and_four_offices_each(doc) -> None:
    assert tuple(m["id"] for m in doc["metros"]) == METRO_IDS
    for m in doc["metros"]:
        assert tuple(o["office"] for o in m["office_bearers"]) == OFFICES
    assert summary(doc)["metros"] == 8


def test_exactly_the_five_labels_are_used_and_never_a_profile_label(doc) -> None:
    assert doc["labels"] == list(LABELS) == ["Proven", "Established", "Alleged", "Disputed", "Not established"]
    used = {c["label"] for _, c in iter_claims(doc)}
    assert used <= set(LABELS)
    assert not used & set(PROFILE_LABELS)
    assert {"Proven", "Established", "Alleged", "Disputed", "Not established"} <= used


def test_johannesburg_team_is_ten_members_and_unfilled_portfolios_are_not_established(doc) -> None:
    team = metro(doc, "JHB")["mayoral_team"]
    assert team["status"] == "announced"
    mmcs = [m for m in team["members"] if m["role"] in ("deputy_mayor", "mmc")]
    assert len(mmcs) == 10
    assert metro(doc, "TSH")["mayoral_team"]["status"] == "partly_announced"
    assert metro(doc, "EKU")["mayoral_team"]["status"] == "partly_announced"
    assert metro(doc, "MAN")["mayoral_team"]["label"] == "Alleged"
    assert metro(doc, "MAN")["mayoral_team"]["status"] == "partly_announced"
    assert office(doc, "EKU", "deputy_mayor")["label"] == "Not established"
    assert office(doc, "EKU", "deputy_mayor")["name"] is None


def test_every_non_not_established_claim_has_a_dated_source(doc) -> None:
    for fid, c in iter_claims(doc):
        if c["label"] == "Not established":
            continue
        assert c["sources"], fid
        for s in c["sources"]:
            assert s["source_url"].startswith("https://"), fid
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", s["source_date"]), fid
            assert s["retrieved_at"], fid


def test_no_machine_paths_or_agent_paths_in_committed_coalition_files() -> None:
    bad = re.compile(r"(/work[s]pace|/ho[m]e/box|/cursor/stores|agent-d[a]ta)")
    files = [COALITIONS_PATH, COALITIONS_SCHEMA_PATH, REPO_ROOT / "docs" / "coalitionwatch.md"]
    files += list((REPO_ROOT / "drafts" / "right-of-reply" / "CHG-PW-025").glob("*.md"))
    files += list((REPO_ROOT / "drafts" / "right-of-reply" / "CHG-PW-033").glob("*.md"))
    files += list((REPO_ROOT / "itil" / "changes").glob("CHG-PW-025-*.md"))
    files += list((REPO_ROOT / "itil" / "changes").glob("CHG-PW-033-*.md"))
    assert files
    for f in files:
        assert not bad.search(f.read_text(encoding="utf-8")), f.name


# --- labels and evidence rules --------------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["Confirmed", "Reported", "Unknown", "Probably", "proven", "", None])
def test_invalid_label_is_rejected(doc, bad) -> None:
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["label"] = bad
    assert failures_with(gate(d), "invalid CoalitionWatch label")


def test_missing_label_is_rejected(doc) -> None:
    d = deepcopy(doc)
    del metro(d, "CPT")["council"]["label"]
    assert failures_with(gate(d), "invalid CoalitionWatch label")


def test_document_must_list_the_five_labels(doc) -> None:
    d = deepcopy(doc)
    d["labels"] = ["Proven", "Established", "Alleged", "Disputed"]
    assert failures_with(gate(d), "labels")


def test_claim_without_source_fails_unless_not_established(doc) -> None:
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["sources"] = []
    assert failures_with(gate(d), "needs at least one dated source")
    d = deepcopy(doc)
    office(d, "MAN", "chief_whip")["sources"] = []
    assert gate(d) == []


def test_source_needs_date_and_https_url(doc) -> None:
    d = deepcopy(doc)
    src = office(d, "CPT", "speaker")["sources"][0]
    src["source_date"] = "27 Nov"
    assert gate(d)
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["sources"][0]["source_url"] = "example.test/no-scheme"
    assert gate(d)
    d = deepcopy(doc)
    del office(d, "CPT", "speaker")["sources"][0]["retrieved_at"]
    assert gate(d)


def test_established_needs_two_independent_publishers(doc) -> None:
    d = deepcopy(doc)
    o = office(d, "CPT", "speaker")
    o["sources"] = [o["sources"][0], dict(o["sources"][0])]
    assert failures_with(gate(d), "Established needs at least two independent")
    o["label"] = "Alleged"
    assert gate(d) == []


def test_proven_needs_a_tier_1_source(doc) -> None:
    d = deepcopy(doc)
    o = office(d, "CPT", "speaker")
    o["label"] = "Proven"
    assert failures_with(gate(d), "Proven needs at least one tier-1")


def test_disputed_needs_a_dispute_note_and_only_disputed_may_have_one(doc) -> None:
    d = deepcopy(doc)
    del metro(d, "TSH")["coalition"]["dispute_note"]
    assert failures_with(gate(d), "needs a dispute_note")
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["dispute_note"] = "x"
    assert failures_with(gate(d), "dispute_note is only for Disputed")


def test_not_established_portfolio_must_not_guess_a_name(doc) -> None:
    d = deepcopy(doc)
    office(d, "EKU", "deputy_mayor")["name"] = "Someone Guessed"
    assert gate(d)


def test_council_seats_must_add_up(doc) -> None:
    d = deepcopy(doc)
    metro(d, "CPT")["council"]["seats"][0]["seats"] += 1
    assert failures_with(gate(d), "not the council size")
    d = deepcopy(doc)
    metro(d, "CPT")["council"]["majority"] = 100
    assert failures_with(gate(d), "majority")
    d = deepcopy(doc)
    metro(d, "CPT")["council"]["pdf_sha256"] = "abc"
    assert failures_with(gate(d), "pdf_sha256")


def test_four_offices_in_order_are_required(doc) -> None:
    d = deepcopy(doc)
    metro(d, "CPT")["office_bearers"].pop()
    assert gate(d)


def test_missing_metro_is_rejected(doc) -> None:
    d = deepcopy(doc)
    d["metros"].pop()
    assert gate(d)


# --- POPIA: public figures and public office roles only -------------------------------------------------------


@pytest.mark.parametrize(
    "key,value",
    [
        ("home_address", "1 Example Street"),
        ("phone", "x"),
        ("email", "x"),
        ("spouse", "x"),
        ("children", ["x"]),
        ("health", "x"),
        ("id_number", "x"),
        ("date_of_birth", "x"),
    ],
)
def test_forbidden_private_fields_are_rejected(doc, key, value) -> None:
    d = deepcopy(doc)
    office(d, "CPT", "speaker")[key] = value
    assert failures_with(gate(d), "not allowed (public role only)")


@pytest.mark.parametrize(
    "text",
    [
        "reach her at councillor@example.test",
        "call 082 123 4567",
        "ID 8001015009087",
        "she is married to a businessman",
        "his children attend school",
        "see /" + "workspace/notes",
    ],
)
def test_private_details_in_text_are_rejected(doc, text) -> None:
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["note"] = text
    assert gate(d)


def test_shipped_data_has_no_family_or_health_details_for_anyone(doc) -> None:
    blob = json.dumps(doc).lower()
    for word in ("spouse", "husband", "wife", "daughter", "son of", "medical", "diagnos", "home address", "britannica"):
        assert word not in blob


def test_profile_link_needs_two_matching_details(doc, profiles) -> None:
    d = deepcopy(doc)
    mem = metro(d, "JHB")["mayoral_team"]["members"][1]
    assert mem.get("profile_slug")
    mem["profile_match"] = ["surname"]
    assert failures_with(gate(d, profiles), "profile_match")
    d = deepcopy(doc)
    metro(d, "JHB")["mayoral_team"]["members"][1]["profile_slug"] = "no-such-profile"
    assert failures_with(gate(d, profiles), "no active profile")
    d = deepcopy(doc)
    metro(d, "JHB")["mayoral_team"]["members"][1]["party"] = "DA"
    assert gate(d, profiles)


# --- right of reply -------------------------------------------------------------------------------------------


def adverse_events(d: dict[str, Any]) -> list[dict[str, Any]]:
    return [e for m in d["metros"] for e in m["events"] if e["adverse"]]


def test_the_adverse_item_is_disputed_with_pending_reply_and_a_draft(doc) -> None:
    ev = adverse_events(doc)
    assert [e["id"] for e in ev] == [
        "jhb-2026-12-01-anc-mayco-dispute",
        "jhb-2026-12-04-mg-partner-complaints",
        "tsh-2026-12-04-eff-exit",
        "eku-2026-12-06-partners-dispute",
        "eth-2026-12-01-actionsa-opposition",
    ]
    assert ev[0]["label"] == "Disputed"
    for e in ev:
        ror = e["right_of_reply"]
        assert ror["status"] == "pending" and ror["reply_text"] is None and ror["sent_at"] is None
        draft = REPO_ROOT / ror["draft_path"]
        first = next(line for line in draft.read_text(encoding="utf-8").splitlines() if line.strip())
        assert first.startswith("DRAFT: NOT SENT.")


def test_adverse_event_without_right_of_reply_fails(doc) -> None:
    d = deepcopy(doc)
    adverse_events(d)[0]["right_of_reply"] = None
    assert failures_with(gate(d), "right_of_reply")


def test_adverse_event_without_a_draft_fails(doc) -> None:
    d = deepcopy(doc)
    adverse_events(d)[0]["right_of_reply"]["draft_path"] = "drafts/right-of-reply/CHG-PW-025/missing.md"
    assert failures_with(gate(d), "draft does not exist")
    d = deepcopy(doc)
    adverse_events(d)[0]["right_of_reply"]["draft_path"] = ""
    assert failures_with(gate(d), "no draft")


def test_bot_cannot_record_a_sent_or_replied_status(doc) -> None:
    d = deepcopy(doc)
    ror = adverse_events(d)[0]["right_of_reply"]
    ror["status"] = "replied"
    ror["sent_at"] = "2026-12-04"
    ror["reply_text"] = "A reply"
    ror["deadline"] = "2026-12-18"
    assert failures_with(gate(d), "owner only")
    d = deepcopy(doc)
    adverse_events(d)[0]["right_of_reply"]["reply_text"] = "A reply"
    assert failures_with(gate(d), "blank reply field")


def test_a_new_adverse_item_must_start_pending(doc) -> None:
    d = deepcopy(doc)
    ev = deepcopy(adverse_events(d)[0])
    ev["id"] = "eku-extra"
    ev["right_of_reply"]["status"] = "sent"
    metro(d, "EKU")["events"].append(ev)
    assert gate(d)


def test_non_adverse_event_does_not_need_a_reply(doc) -> None:
    ev = [e for m in doc["metros"] for e in m["events"] if not e["adverse"]]
    assert ev and all(e["right_of_reply"] is None for e in ev)


def test_event_types_and_statuses_are_closed_sets(doc) -> None:
    d = deepcopy(doc)
    metro(d, "TSH")["events"][0]["type"] = "gossip"
    assert gate(d)
    d = deepcopy(doc)
    metro(d, "TSH")["mayoral_team"]["status"] = "rumoured"
    assert gate(d)


# --- schema ---------------------------------------------------------------------------------------------------

SCHEMA = json.loads(COALITIONS_SCHEMA_PATH.read_text(encoding="utf-8"))


def validate(value: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """A small JSON Schema subset check (type, enum, const, required, properties, items, bounds, pattern, oneOf, $ref)."""
    errs: list[str] = []
    if "$ref" in schema:
        node: Any = SCHEMA
        for part in schema["$ref"].removeprefix("#/").split("/"):
            node = node[part]
        return validate(value, node, path)
    if "oneOf" in schema:
        if sum(1 for s in schema["oneOf"] if not validate(value, s, path)) != 1:
            errs.append(f"{path}: matches none or several of oneOf")
        return errs
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: not the constant")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} not in enum")
    types = schema.get("type")
    if types is not None:
        names = types if isinstance(types, list) else [types]
        py = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool, "null": type(None)}
        if not any(isinstance(value, py[n]) and not (n == "integer" and isinstance(value, bool)) for n in names):
            return errs + [f"{path}: wrong type {type(value).__name__}"]
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            errs.append(f"{path}: too short")
    if isinstance(value, int) and not isinstance(value, bool) and value < schema.get("minimum", value):
        errs.append(f"{path}: below minimum")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", len(value)):
            errs.append(f"{path}: wrong number of items")
        if schema.get("uniqueItems") and len(set(map(str, value))) != len(value):
            errs.append(f"{path}: items not unique")
        for i, v in enumerate(value):
            if "items" in schema:
                errs += validate(v, schema["items"], f"{path}[{i}]")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}: missing {k}")
        props = schema.get("properties", {})
        for k, v in value.items():
            if k in props:
                errs += validate(v, props[k], f"{path}.{k}")
            elif schema.get("additionalProperties") is False:
                errs.append(f"{path}: unexpected key {k}")
    return errs


def test_schema_enums_match_the_code() -> None:
    d = SCHEMA["$defs"]
    assert d["label"]["enum"] == list(LABELS)
    assert SCHEMA["properties"]["labels"]["const"] == list(LABELS)
    assert d["metro"]["properties"]["id"]["enum"] == list(METRO_IDS)
    assert d["office_bearer"]["properties"]["office"]["enum"] == list(OFFICES)
    assert d["event"]["properties"]["type"]["enum"] == list(EVENT_TYPES)
    assert d["mayoral_team"]["properties"]["status"]["enum"] == list(TEAM_STATUSES)
    assert d["member"]["properties"]["role"]["enum"] == list(MEMBER_ROLES)
    assert not set(PROFILE_LABELS) & set(d["label"]["enum"])


def test_shipped_data_matches_the_schema(doc) -> None:
    assert validate(doc, SCHEMA) == []


def test_schema_rejects_bad_label_missing_source_date_and_extra_keys(doc) -> None:
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["label"] = "Confirmed"
    assert validate(d, SCHEMA)
    d = deepcopy(doc)
    del office(d, "CPT", "speaker")["sources"][0]["source_date"]
    assert validate(d, SCHEMA)
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["home_address"] = "x"
    assert validate(d, SCHEMA)
    d = deepcopy(doc)
    d["metros"].pop()
    assert validate(d, SCHEMA)


# --- CLI ------------------------------------------------------------------------------------------------------


def test_dq_fails_on_bad_coalition_file(tmp_path: Path, doc, capsys) -> None:
    d = deepcopy(doc)
    office(d, "CPT", "speaker")["label"] = "Confirmed"
    bad = tmp_path / "coalitions.json"
    bad.write_text(json.dumps(d), encoding="utf-8")
    assert main(["dq", "--coalitions", str(bad)]) == 2
    out = capsys.readouterr().out
    assert "CPT" in out and "invalid CoalitionWatch label" in out


def test_dq_passes_on_the_shipped_file(capsys) -> None:
    assert main(["dq"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["coalition_metros"] == 8 and out["coalition_claims"] == summary(load_coalitions())["claims"]


# --- CHG-PW-033: catch-up to 6 December 2026, last_changed and national events ---------------------------------


def test_data_is_dated_15_december_and_every_metro_has_last_changed(doc) -> None:
    assert doc["as_of"] == "2026-12-15"
    for m in doc["metros"]:
        lc = m["last_changed"]
        ev = next(e for e in m["events"] if e["id"] == lc["event_id"])
        assert ev["date"] == lc["date"] <= doc["as_of"]
        assert lc["summary"].strip()
    assert metro(doc, "TSH")["last_changed"]["date"] == "2026-12-04"


def test_last_changed_is_required_and_must_match_its_event(doc) -> None:
    d = deepcopy(doc)
    del metro(d, "CPT")["last_changed"]
    assert failures_with(gate(d), "last_changed: is required")
    d = deepcopy(doc)
    metro(d, "CPT")["last_changed"]["event_id"] = "nope"
    assert failures_with(gate(d), "is not one of this metro's events")
    d = deepcopy(doc)
    metro(d, "CPT")["last_changed"]["date"] = "2026-11-28"
    assert failures_with(gate(d), "does not match the date of event")


def test_last_changed_cannot_be_older_than_a_recorded_office_or_team_date(doc) -> None:
    d = deepcopy(doc)
    m = metro(d, "TSH")
    m["events"].append({**deepcopy(m["events"][0]), "id": "tsh-2026-11-30-old", "date": "2026-11-30"})
    m["last_changed"] = {"date": "2026-11-30", "event_id": "tsh-2026-11-30-old", "summary": "x"}
    assert failures_with(gate(d), "is earlier than a recorded office or team date")


def test_anc_national_decision_row_is_disputed_dated_and_sourced(doc) -> None:
    (ev,) = doc["national_events"]
    assert ev["date"] == "2026-11-23" and ev["label"] == "Disputed" and ev["dispute_note"]
    assert ev["adverse"] is False and ev["sources"]
    assert "national:event:" + ev["id"] in {fid for fid, _ in iter_claims(doc)}


def test_national_events_follow_the_event_rules(doc) -> None:
    d = deepcopy(doc)
    d["national_events"][0]["label"] = "Proven"
    assert gate(d)
    d = deepcopy(doc)
    d["national_events"][0]["date"] = "2026-12-16"
    assert failures_with(gate(d), "is after the document date")
    d = deepcopy(doc)
    d["national_events"].append(deepcopy(d["national_events"][0]))
    assert failures_with(gate(d), "id is required and must be unique")


def test_new_team_members_are_the_tshwane_announcement_with_the_name_variance_recorded(doc) -> None:
    team = metro(doc, "TSH")["mayoral_team"]
    assert team["announced_on"] == "2026-12-04" and len(team["members"]) == 9
    fin = next(x for x in team["members"] if x["portfolio"] == "Finance")
    assert fin["label"] == "Established" and not fin.get("dispute_note")
    assert "Masilela-ka-Mahlangu" in fin["note"] and "Joel Mahlangu" in fin["note"]
    assert metro(doc, "TSH")["coalition"]["label"] == "Disputed"


# --- CHG-PW-034: daily sweep to 7 December 2026 ----------------------------------------------------------------


def test_ekurhuleni_committee_is_disputed_on_count_with_eight_established_members(doc) -> None:
    team = metro(doc, "EKU")["mayoral_team"]
    assert team["status"] == "partly_announced" and team["label"] == "Disputed" and team["dispute_note"].strip()
    members = team["members"]
    assert len(members) == 8
    assert sorted(m["party"] for m in members) == ["ANC"] * 4 + ["ActionSA"] * 3 + ["EFF"]
    assert all(m["label"] == "Established" and len(m["sources"]) >= 2 for m in members)
    # The EFF nominee, withdrawn on 6 December, is entered after the party reversed that withdrawal (CHG-PW-036).
    matsi = next(m for m in members if m["name"] == "Dineo Matsi")
    assert matsi["party"] == "EFF" and matsi["portfolio"] == "Roads and Transport" and matsi["label"] == "Established"
    assert "parties and posts agree" in team["dispute_note"] and "name forms differ" in team["dispute_note"]
    forms = {m["name"]: m["note"] for m in members if m.get("note")}
    assert "Nokuthula Xaba" in forms["Khula Xaba"] and "Sowetan" in forms["Khula Xaba"] and "eNCA" in forms["Khula Xaba"]
    assert "Clarice De Lange" in forms["Clarise de Lange"]
    assert "Mjalefa Boya" in forms["Mojalefa Boya"]


def test_ekurhuleni_and_ethekwini_drama_items_are_alleged_with_pending_reply(doc) -> None:
    for mid, eid in (("EKU", "eku-2026-12-06-partners-dispute"), ("ETH", "eth-2026-12-01-actionsa-opposition")):
        ev = next(e for e in metro(doc, mid)["events"] if e["id"] == eid)
        assert ev["label"] == "Alleged" and ev["adverse"] is True
        assert ev["right_of_reply"]["status"] == "pending"
        assert ev["right_of_reply"]["draft_path"].startswith("drafts/right-of-reply/CHG-PW-034/")
    assert metro(doc, "ETH")["last_changed"]["event_id"] == "eth-2026-12-01-actionsa-opposition"
    assert metro(doc, "EKU")["last_changed"]["date"] == "2026-12-07"


# --- CHG-PW-036: daily sweep to 8 December 2026 ----------------------------------------------------------------


def test_ekurhuleni_eff_reversal_is_established_and_is_the_latest_change(doc) -> None:
    e = metro(doc, "EKU")
    ev = next(x for x in e["events"] if x["id"] == "eku-2026-12-07-eff-reversal")
    assert ev["label"] == "Established" and ev["adverse"] is False and ev["right_of_reply"] is None
    assert len({s["publisher"].split(" (")[-1] for s in ev["sources"]}) >= 2
    assert e["last_changed"]["event_id"] == "eku-2026-12-07-eff-reversal"
    assert doc["as_of"] == "2026-12-15"


# --- CHG-PW-040: daily sweep to 11 December 2026 ----------------------------------------------------------------

MAN_MAYCO_10_DEC = [
    ("Finance", "Nthako Matiase", "EFF"),
    ("Community Services", "Alfred Qai", "AIC"),
    ("Corporate Services", "Ntebaleng Pholoholo", "ANC"),
    ("Economic Development", "Eugene Mmule", "ActionSA"),
    ("Agriculture and Rural Development", "Deliwe Mosebo", "EFF"),
    ("Integrated Development Planning and Performance", "Nombulelo Sitoe", "ANC"),
    ("Planning and Human Settlements", "Pule Sefaki", "ANC"),
    ("Technical Services", "Shine Banyane", "ANC"),
    ("Waste and Fleet Management", "Pani Twala", "ATM"),
]


def test_mangaung_committee_names_nine_members_and_keeps_its_earlier_source(doc) -> None:
    m = metro(doc, "MAN")
    team = m["mayoral_team"]
    assert team["status"] == "partly_announced" and team["label"] == "Alleged"
    assert team["announced_on"] == "2026-12-10"
    assert len(MAN_MAYCO_10_DEC) == 9
    for portfolio, name, party in MAN_MAYCO_10_DEC:
        assert f"{portfolio}: {name} ({party}" in team["summary"], (portfolio, name, party)
    assert "Public Safety and Transport stays vacant" in team["summary"]
    urls = [s["source_url"] for s in team["sources"]]
    assert "https://www.polity.org.za/article/da-demands-answers-on-mangaungs-mayoral-committee-2026-12-04" in urls
    assert "https://www.ofm.co.za/article/centralsa/344315/mangaung-mayor-names-members-of-mayoral-committee" in urls
    assert m["last_changed"]["event_id"] == "man-2026-12-10-mayco-announced"
    assert m["last_changed"]["summary"].startswith("Mayoral committee partly announced")


# --- CHG-PW-042: daily sweep to 12 December 2026 ----------------------------------------------------------------

CPT_CHIEF_WHIP_REPORT = "https://iol.co.za/capeargus/news/2026-12-11-eddie-andrews-elected-cape-town-council-chief-whip/"


def test_cape_town_chief_whip_election_is_recorded(doc) -> None:
    m = metro(doc, "CPT")
    o = office(doc, "CPT", "chief_whip")
    assert o["name"] == "Eddie Andrews" and o["party"] == "DA"
    assert o["elected_on"] == "2026-12-10"
    # CHG-PW-043: the City list dated 11 December 2026 names him, so the office is Proven.
    assert o["label"] == "Proven" and "dispute_note" not in o
    assert CPT_CHIEF_WHIP_REPORT in [s["source_url"] for s in o["sources"]]
    ev = next(e for e in m["events"] if e["id"] == "cpt-2026-12-10-chief-whip-elected")
    assert ev["date"] == "2026-12-10" and ev["type"] == "office_election"
    assert ev["label"] == "Alleged" and ev["adverse"] is False and ev["right_of_reply"] is None
    assert [s["source_url"] for s in ev["sources"]] == [CPT_CHIEF_WHIP_REPORT]
    assert "remains Disputed" in ev["summary"]
    assert doc["as_of"] == "2026-12-15"


# --- CHG-PW-043: daily sweep to 15 December 2026 ----------------------------------------------------------------

CPT_CITY_LIST = "https://www.capetown.gov.za/media/3vgd1lbt/membership-list-mayoral-committee.pdf"


def test_cape_town_chief_whip_is_proven_by_the_city_list_of_11_december(doc) -> None:
    m = metro(doc, "CPT")
    o = office(doc, "CPT", "chief_whip")
    assert o["name"] == "Eddie Andrews" and o["label"] == "Proven"
    assert "dispute_note" not in o
    city = [s for s in o["sources"] if s["source_url"] == CPT_CITY_LIST]
    assert sorted(s["source_date"] for s in city) == ["2026-12-01", "2026-12-11"]
    ev = next(e for e in m["events"] if e["id"] == "cpt-2026-12-11-chief-whip-city-list")
    assert ev["date"] == "2026-12-11" and ev["label"] == "Proven"
    assert ev["adverse"] is False and ev["right_of_reply"] is None
    assert CPT_CITY_LIST in [s["source_url"] for s in ev["sources"]]
    assert m["last_changed"] == {
        "date": "2026-12-11",
        "event_id": "cpt-2026-12-11-chief-whip-city-list",
        "summary": (
            "The City of Cape Town's membership list dated 11 December 2026 lists Eddie Andrews "
            "as chief whip; the chief whip is now Proven."
        ),
    }
    assert doc["as_of"] == "2026-12-15"
