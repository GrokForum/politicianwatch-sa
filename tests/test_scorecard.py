"""CHG-PW-039: the CoalitionWatch council scorecard (DA claim check, pay upper limits, delivery, interests rule)."""

from __future__ import annotations

import json
from pathlib import Path
import re
from copy import deepcopy
from datetime import date
from typing import Any

import pytest

from pwatch.cli import main
from pwatch.coalitions import BOX_PATH_RE, COALITIONS_PATH, LABELS, METRO_IDS, load_coalitions
from pwatch.scorecard import (
    AUDIT_OUTCOMES,
    CLAIM_PARTS,
    PAY_CAVEAT,
    PAY_ROLES,
    PLAN_STATUSES,
    REGISTER_STATUSES,
    check_scorecard,
    load_scorecard,
)
from pwatch.settings import REPO_ROOT, SCORECARD_PATH, SCORECARD_SCHEMA_PATH

AS_OF = date(2026, 12, 9)
SCHEMA = json.loads(SCORECARD_SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def doc() -> dict[str, Any]:
    return load_scorecard()


@pytest.fixture(scope="module")
def coal() -> dict[str, Any]:
    return load_coalitions()


def metro(d: dict[str, Any], mid: str) -> dict[str, Any]:
    return next(m for m in d["metros"] if m["id"] == mid)


def gate(d: dict[str, Any], coal: dict[str, Any]) -> list[str]:
    return check_scorecard(d, coalitions=coal, as_of=AS_OF)


# --- shipped data ---------------------------------------------------------------------------------------------


def test_shipped_scorecard_passes_the_gate(doc, coal) -> None:
    assert gate(doc, coal) == []


def test_eight_metros_in_order_with_the_coalitionwatch_labels(doc) -> None:
    assert [m["id"] for m in doc["metros"]] == list(METRO_IDS)
    assert doc["labels"] == list(LABELS)
    assert doc["as_of"] == AS_OF.isoformat()


def test_da_claim_verdicts(doc) -> None:
    s = doc["claim_check"]["summary"]
    assert s["top_three"] == list(METRO_IDS)
    assert s["over_30_percent"] == ["JHB", "TSH", "EKU", "CPT", "NMB", "MAN"]
    assert s["no_da_mayor"] == ["JHB", "TSH", "EKU", "ETH", "BUF", "MAN"]
    assert s["claim_holds"] == ["JHB", "TSH", "EKU", "MAN"]
    assert [(f["metro"], f["part"]) for f in s["claim_fails"]] == [
        ("CPT", "no_da_mayor"),
        ("ETH", "over_30_percent"),
        ("NMB", "no_da_mayor"),
        ("BUF", "over_30_percent"),
    ]
    assert "wrong" in metro(doc, "CPT")["verdict"]["text"]
    assert doc["claim_check"]["label"] == "Established"


def test_da_figures_match_the_iec_seat_calculations(doc) -> None:
    want = {  # DA votes, share %, seats, total seats, rank by seats
        "JHB": (868028, 35.02, 91, 270, 1),
        "TSH": (615694, 34.51, 74, 214, 1),
        "EKU": (544829, 30.82, 66, 224, 1),
        "CPT": (1304818, 56.57, 133, 235, 1),
        "ETH": (514159, 25.51, 57, 223, 2),
        "NMB": (289529, 44.44, 53, 120, 1),
        "BUF": (83824, 16.87, 17, 100, 3),
        "MAN": (150324, 33.63, 34, 101, 2),
    }
    for mid, (votes, share, seats, total, rank) in want.items():
        r = metro(doc, mid)["results"]
        assert (r["da_votes"], r["da_share_pct"], r["da_seats"], r["total_seats"], r["da_rank_seats"]) == (
            votes, share, seats, total, rank,
        ), mid
        assert r["label"] == "Proven"
        assert r["sources"][0]["source_url"].startswith("https://results.elections.org.za/")


def test_pay_is_proven_from_the_gazette_and_says_upper_limit(doc) -> None:
    pay = doc["pay"]
    assert pay["label"] == "Proven"
    assert PAY_CAVEAT in pay["caveat"]
    assert (pay["gazette_number"], pay["notice_number"], pay["gazette_date"]) == ("55749", "8194", "2026-11-17")
    assert pay["effective_from"] == "2026-07-01"
    roles = {r["role"]: (r["full_time_rand"], r["part_time_rand"]) for r in pay["roles"]}
    assert roles == {
        "executive_mayor": (1716041, 961905),
        "speaker_or_deputy_executive_mayor": (1385901, 813731),
        "chief_whip_or_mmc": (1305503, 728301),
        "oversight_committee_chairperson": (1267207, 706936),
        "ordinary_councillor": (None, 642666),
    }
    assert "does not distinguish ward" in pay["ward_and_pr"]


def test_auditor_general_data_is_pinned(doc) -> None:
    want = {  # outcome, movement, (unauthorised, irregular, fruitless and wasteful) closing balance in rand
        "JHB": ("Qualified", "Regressed", (350153000, 7395389000, 112627000)),
        "TSH": ("Qualified", "Unchanged", (3444077511, 18006603277, 1392125917)),
        "EKU": ("Qualified", "Regressed", (397107942, 1083092466, 68766931)),
        "CPT": ("Unqualified with findings", "Regressed", (0, 40086000, 0)),
        "ETH": ("Unqualified with findings", "Unchanged", (0, 3246276000, 81464000)),
        "NMB": ("Qualified", "Unchanged", (3099824090, 24277162763, 710028272)),
        "BUF": ("Qualified", "Unchanged", (646822778, 11628544224, 6604490)),
        "MAN": ("Qualified", "Unchanged", (8925500124, 3659186577, 283840361)),
    }
    assert sorted(want) == sorted(METRO_IDS)
    for mid, (outcome, movement, uifw) in want.items():
        d = metro(doc, mid)["delivery"]
        a, u = d["audit_outcome"], d["uifw_closing_balance"]
        assert a["year"] == "2024-25" and u["year"] == "2024-25", mid
        assert (a["outcome"], a["movement"]) == (outcome, movement), mid
        assert (u["unauthorised_rand"], u["irregular_rand"], u["fruitless_and_wasteful_rand"]) == uifw, mid
        assert a["label"] == "Proven" and u["label"] == "Proven", mid


def test_iec_total_valid_votes_a_is_pinned(doc) -> None:
    want = {  # value A: total valid votes cast for all parties in the IEC seat calculation
        "JHB": 2478419,
        "TSH": 1784003,
        "EKU": 1767499,
        "CPT": 2306731,
        "ETH": 2015125,
        "NMB": 651572,
        "BUF": 496965,
        "MAN": 447055,
    }
    assert {m["id"]: m["results"]["total_valid_votes"] for m in doc["metros"]} == want


def test_claim_exceptions_are_spelled_out(doc, coal) -> None:
    assert doc["claim_check"]["claim"] == (
        "In the metros, the DA finished in the top three with more than 30% of the votes, yet holds no executive mayor post."
    )
    assert doc["claim_check"]["exceptions"] == [
        "The DA is under 30% in eThekwini (25.51%) and Buffalo City (16.87%).",
        "The DA holds the mayoralty in Cape Town and Nelson Mandela Bay.",
    ]
    d = deepcopy(doc)
    d["claim_check"]["exceptions"] = ["The DA holds the mayoralty in Cape Town."]
    assert any("exceptions: must name" in f for f in gate(d, coal))


def test_gate_pins_grade_ag_values_rank_and_verdict(doc, coal) -> None:
    d = deepcopy(doc)
    d["pay"]["grade"] = 5
    assert any("pinned table grade" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "CPT")["delivery"]["audit_outcome"]["outcome"] = "Qualified"
    assert any("pinned Auditor-General values" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "ETH")["delivery"]["uifw_closing_balance"]["irregular_rand"] = 1
    assert any("pinned Auditor-General values" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "BUF")["results"]["da_rank_seats"] = 2
    assert any("da_rank_seats" in f for f in gate(d, coal))
    c = deepcopy(coal)
    buf = next(m for m in c["metros"] if m["id"] == "BUF")
    for row in buf["council"]["seats"]:
        if row["party"] == "UDM":
            row["seats"] = 10  # below the DA's 17, so the DA would be second
    assert any("coalitions.json seat rows put the DA at rank" in f for f in check_scorecard(doc, coalitions=c, as_of=AS_OF))
    d = deepcopy(doc)
    d["claim_check"]["verdict"] = "True."
    assert any("pinned verdict text" in f for f in gate(d, coal))


def test_declared_interests_are_mechanism_only(doc) -> None:
    di = doc["declared_interests"]
    assert di["label"] == "Proven" and "Schedule 7" in di["rule"]
    for m in doc["metros"]:
        reg = m["interests_register"]
        assert set(reg) <= {"status", "url", "label", "sources", "note"}
        assert reg["status"] in REGISTER_STATUSES


def test_gaps_are_placeholders_not_guesses(doc) -> None:
    for m in doc["metros"]:
        d = m["delivery"]
        assert d["capital_spend"]["label"] == "Not established" and d["capital_spend"]["value_pct"] is None
        assert d["audit_outcome"]["outcome"] in AUDIT_OUTCOMES
        assert d["hundred_day_plan"]["status"] in PLAN_STATUSES
    assert metro(doc, "JHB")["delivery"]["hundred_day_plan"]["status"] == "announced"


# --- gate failures --------------------------------------------------------------------------------------------


def test_gate_fails_a_wrong_verdict_or_share(doc, coal) -> None:
    d = deepcopy(doc)
    metro(d, "CPT")["verdict"]["no_da_mayor"] = True
    assert any("verdict.no_da_mayor" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "ETH")["results"]["da_share_pct"] = 30.5
    assert any("da_share_pct" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "BUF")["verdict"]["text"] = "The DA came third."
    assert any("say plainly" in f for f in gate(d, coal))
    d = deepcopy(doc)
    d["claim_check"]["summary"]["claim_holds"].append("CPT")
    assert any("summary.claim_holds" in f for f in gate(d, coal))


def test_gate_cross_checks_coalitions(doc, coal) -> None:
    d = deepcopy(doc)
    metro(d, "NMB")["executive_mayor"]["party"] = "ANC"
    assert any("executive_mayor.party" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "JHB")["results"]["da_seats"] = 90
    assert any("da_seats" in f for f in gate(d, coal))


def _tmp_copy_with_extra_event(tmp_path: Path, mid: str = "TSH") -> tuple[Path, Path]:
    """Copy the committed scorecard and coalitions files to tmp_path and add one event to one metro there.

    The copies start from whatever is committed, so the test is about the extra event only and says nothing
    about whether the committed pair already differs.
    """
    score = tmp_path / "scorecard.json"
    coal_path = tmp_path / "coalitions.json"
    score.write_text(SCORECARD_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    c = json.loads(COALITIONS_PATH.read_text(encoding="utf-8"))
    m = next(x for x in c["metros"] if x["id"] == mid)
    events = m.setdefault("events", [])
    new = deepcopy(events[0]) if events else {"date": "2026-12-09", "type": "statement", "summary": "Test event.", "label": "Not established", "sources": []}
    new["id"] = f"{mid.lower()}-test-extra-event"
    events.append(new)
    coal_path.write_text(json.dumps(c), encoding="utf-8")
    return score, coal_path


def test_new_coalitions_event_is_a_warning_not_a_failure(tmp_path, capsys) -> None:
    score, coal_path = _tmp_copy_with_extra_event(tmp_path)
    # The run date is the coalitions document date, which moves with each daily sweep.
    run_date = json.loads(coal_path.read_text(encoding="utf-8"))["as_of"]
    rc = main(["dq", "--as-of", run_date, "--coalitions", str(coal_path), "--scorecard", str(score)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["status"] == "pass" and out["failures"] == []
    assert any(w.startswith("scorecard.TSH.delivery.council_activity.events_logged:") for w in out["warnings"])


def test_council_activity_fields_are_still_checked(doc, coal) -> None:
    d = deepcopy(doc)
    metro(d, "TSH")["delivery"]["council_activity"]["events_logged"] = -1
    assert any("events_logged" in f for f in gate(d, coal))


def test_gate_label_and_source_rules(doc, coal) -> None:
    d = deepcopy(doc)
    d["pay"]["caveat"] = "These are salaries."
    assert any("caveat" in f for f in gate(d, coal))
    d = deepcopy(doc)
    d["pay"]["label"] = "Established"
    assert any("must be Proven" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "CPT")["verdict"]["labels"]["no_da_mayor"] = "Proven"
    assert any("stronger than the executive mayor label" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "MAN")["delivery"]["hundred_day_plan"] = {"status": "announced", "label": "Not established", "sources": []}
    assert any("needs a sourced label" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "EKU")["delivery"]["audit_outcome"]["sources"][0]["source_url"] = "https://esp.info/x"
    assert any("link_only" in f for f in gate(d, coal))


def test_gate_keeps_interests_and_private_details_out(doc, coal) -> None:
    d = deepcopy(doc)
    metro(d, "JHB")["interests_register"]["entries"] = [{"councillor": "x", "shares": "y"}]
    assert any("mechanism only" in f for f in gate(d, coal))
    d = deepcopy(doc)
    metro(d, "JHB")["interests_register"]["note"] = "Call 082 555 1234"
    assert any("phone" in f for f in gate(d, coal))
    d = deepcopy(doc)
    d["pay"]["home_address"] = "x"
    assert any("not allowed" in f for f in gate(d, coal))
    d = deepcopy(doc)
    d["declared_interests"]["policy"] = "We list interests."
    assert any("policy" in f for f in gate(d, coal))


def test_dq_runs_the_scorecard_gate(tmp_path, capsys, doc) -> None:
    bad = deepcopy(doc)
    metro(bad, "CPT")["verdict"]["claim_holds"] = True
    p = tmp_path / "scorecard.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    assert main(["dq", "--as-of", AS_OF.isoformat(), "--scorecard", str(p)]) == 2
    out = json.loads(capsys.readouterr().out)
    assert any("scorecard.CPT.verdict.claim_holds" in f for f in out["failures"])


# --- schema ---------------------------------------------------------------------------------------------------


def validate(value: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    """A small JSON Schema subset check (type, enum, const, required, properties, items, bounds, pattern, $ref)."""
    errs: list[str] = []
    if "$ref" in schema:
        node: Any = SCHEMA
        for part in schema["$ref"].removeprefix("#/").split("/"):
            node = node[part]
        return validate(value, node, path)
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: not the constant")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} not in enum")
    types = schema.get("type")
    if types is not None:
        names = types if isinstance(types, list) else [types]
        py = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool, "null": type(None)}
        if not any(isinstance(value, py[n]) and not (n in ("integer", "number") and isinstance(value, bool)) for n in names):
            return errs + [f"{path}: wrong type {type(value).__name__}"]
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            errs.append(f"{path}: too short")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value < schema.get("minimum", value):
        errs.append(f"{path}: below minimum")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", len(value)):
            errs.append(f"{path}: wrong number of items")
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


def test_shipped_scorecard_matches_the_schema(doc) -> None:
    assert validate(doc, SCHEMA) == []


def test_schema_enums_match_the_code() -> None:
    d = SCHEMA["$defs"]
    assert d["label"]["enum"] == list(LABELS)
    assert d["metro_id"]["enum"] == list(METRO_IDS)
    assert d["pay_role"]["properties"]["role"]["enum"] == list(PAY_ROLES)
    assert set(SCHEMA["properties"]["claim_check"]["properties"]["parts"]["required"]) == set(CLAIM_PARTS)


def test_schema_rejects_extra_keys_and_bad_labels(doc) -> None:
    d = deepcopy(doc)
    metro(d, "JHB")["results"]["label"] = "Confirmed"
    assert validate(d, SCHEMA)
    d = deepcopy(doc)
    metro(d, "JHB")["interests_register"]["entries"] = []
    assert validate(d, SCHEMA)
    d = deepcopy(doc)
    d["pay"]["caveat"] = "Salaries."
    assert validate(d, SCHEMA)


def test_no_machine_paths_or_contact_details_in_scorecard_files() -> None:
    files = [SCORECARD_PATH, SCORECARD_SCHEMA_PATH, REPO_ROOT / "docs" / "council-scorecard.md"]
    email = re.compile(r"@(?!grokforum\.site)[a-z0-9-]+\.[a-z]{2,}", re.I)
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert not BOX_PATH_RE.search(text) and not email.search(text), f
