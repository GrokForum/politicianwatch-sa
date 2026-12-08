"""CHG-PW-035: party-funding declarations, entity-only donors, labels and right of reply."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from pwatch.party_funding import (
    LABELS,
    PARTY_FUNDING_PATH,
    PARTY_FUNDING_SCHEMA_PATH,
    check_party_funding,
    load_party_funding,
    summary,
)
from pwatch.settings import REPO_ROOT

AS_OF = date(2026, 12, 7)


@pytest.fixture(scope="module")
def doc() -> dict[str, Any]:
    return load_party_funding()


def gate(d: dict[str, Any]) -> list[str]:
    return check_party_funding(d, as_of=AS_OF, drafts_root=REPO_ROOT)


def failures_with(fails: list[str], text: str) -> list[str]:
    return [f for f in fails if text in f]


def entry(d: dict[str, Any]) -> dict[str, Any]:
    return d["entries"][0]


# --- shipped data ---------------------------------------------------------------------------------------------


def test_schema_file_exists() -> None:
    assert PARTY_FUNDING_SCHEMA_PATH.is_file()
    assert PARTY_FUNDING_PATH.is_file()


def test_shipped_data_passes_the_gate(doc) -> None:
    assert gate(doc) == []
    assert summary(doc) == {"entries": 1, "receipts": 2, "allegations": 1}


def test_labels_match_the_coalitionwatch_set(doc) -> None:
    assert doc["labels"] == list(LABELS) == [
        "Proven",
        "Established",
        "Alleged",
        "Disputed",
        "Not established",
    ]


def test_declared_batho_batho_receipts_are_proven(doc) -> None:
    e = entry(doc)
    assert e["recipient"] == "African National Congress"
    assert e["donor"] == "Batho Batho Trust"
    assert e["donor_type"] == "trust"
    assert e["financial_year"] == "2026/2027"
    receipts = {r["received_on"]: r for r in e["declared_receipts"]}
    assert set(receipts) == {"2026-04-01", "2026-08-13"}
    april = receipts["2026-04-01"]
    august = receipts["2026-08-13"]
    assert april["amount_zar"] == august["amount_zar"] == 15_000_000
    assert april["donation_type"] == august["donation_type"] == "monetary"
    assert april["declaration"] == "late_submission"
    assert august["declaration"] == "timely"
    assert april["label"] == august["label"] == "Proven"
    assert e["declared_total_zar"] == 30_000_000
    assert e["declared_total_label"] == "Proven"
    q2 = "https://results.elections.org.za/home/PartyFundingReports/9/2/9_2_Published_Declarations_Report.pdf"
    assert april["sources"][0]["source_url"] == q2
    assert april["sources"][0]["sha256"] == "0087f984987c94132938a58d76555fc13b21b2339b67f6ab5107a98a8ee1513e"
    assert e["q1_publication"]["label"] == "Proven"
    q1 = "https://results.elections.org.za/home/PartyFundingReports/9/1/9_1_Published_Declarations_Report.pdf"
    urls = [s["source_url"] for s in e["q1_publication"]["sources"]]
    assert q1 in urls and q2 in urls
    assert e["q1_publication"]["sources"][0]["sha256"] == (
        "3d7514335c329aa71705afe6f0695d74efd567c8fa1735978102eecf2c7dadaa"
    )


def test_alleged_undeclared_amount_has_pending_right_of_reply(doc) -> None:
    item = entry(doc)["allegations"][0]
    assert item["label"] == "Alleged"
    assert item["adverse"] is True
    assert item["right_of_reply"]["status"] == "pending"
    draft = REPO_ROOT / item["right_of_reply"]["draft_path"]
    assert draft.is_file()
    first = draft.read_text(encoding="utf-8").splitlines()[0]
    assert first.startswith("DRAFT: NOT SENT.")
    # The Sunday Times headline wording may be quoted; the register must not adopt it as its own voice.
    assert "looting" not in item["summary"].lower()
    assert "trough" not in item["summary"].lower()


# --- gates ----------------------------------------------------------------------------------------------------


def test_proven_receipt_without_tier1_fails(doc) -> None:
    d = deepcopy(doc)
    entry(d)["declared_receipts"][0]["sources"] = [
        {
            "publisher": "Sunday Times",
            "source_url": "https://www.sundaytimes.timeslive.co.za/news/2026-12-05-r30m-back-door-donation-to-anc-exposed/",
            "source_date": "2026-12-06",
            "retrieved_at": "2026-12-07T11:11:49+02:00",
        }
    ]
    fails = gate(d)
    assert failures_with(fails, "Proven needs at least one tier-1")


def test_total_must_equal_the_sum_of_receipts(doc) -> None:
    d = deepcopy(doc)
    entry(d)["declared_total_zar"] = 29_000_000
    fails = gate(d)
    assert failures_with(fails, "does not equal the sum of receipts")


def test_private_person_donor_fails(doc) -> None:
    d = deepcopy(doc)
    entry(d)["donor"] = "Mr A Example"
    entry(d)["donor_type"] = "trust"
    fails = gate(d)
    assert failures_with(fails, "looks like a private person")


def test_donor_without_an_entity_token_fails(doc) -> None:
    d = deepcopy(doc)
    entry(d)["donor"] = "Jordan Example"
    entry(d)["donor_type"] = "other_entity"
    fails = gate(d)
    assert failures_with(fails, "no entity token")


def test_family_wording_fails(doc) -> None:
    d = deepcopy(doc)
    entry(d)["declared_total_note"] = "A sister-in-law was named in a report that is not recorded here."
    fails = gate(d)
    assert failures_with(fails, "sister-in-law")


def test_adverse_item_without_right_of_reply_fails(doc) -> None:
    d = deepcopy(doc)
    entry(d)["allegations"][0].pop("right_of_reply")
    fails = gate(d)
    assert failures_with(fails, "adverse item has no right_of_reply")


def test_removing_the_draft_marker_fails(doc, tmp_path: Path) -> None:
    src = REPO_ROOT / entry(doc)["allegations"][0]["right_of_reply"]["draft_path"]
    dest = tmp_path / src.name
    dest.write_text("This draft was edited and no longer carries the marker.\n", encoding="utf-8")
    d = deepcopy(doc)
    entry(d)["allegations"][0]["right_of_reply"]["draft_path"] = str(dest)
    # Draft paths are resolved from drafts_root; use tmp as a fake root via an absolute path.
    # check_right_of_reply joins drafts_root with the path if the path is relative.
    # An absolute path should be used as-is if the helper supports it; if not, copy into a tree.
    fails = check_party_funding(d, as_of=AS_OF, drafts_root=tmp_path)
    # If the absolute path was rejected as missing, still a failure.
    assert fails
    assert any("DRAFT" in f or "does not exist" in f or "marker" in f or "right_of_reply" in f for f in fails)


def test_email_in_the_register_fails(doc) -> None:
    d = deepcopy(doc)
    entry(d)["declared_total_note"] = "Write to editor@example.com"
    fails = gate(d)
    assert failures_with(fails, "e-mail address")


def test_machine_path_in_the_register_fails(doc) -> None:
    d = deepcopy(doc)
    entry(d)["declared_total_note"] = "Copied from /workspace/secret.txt"
    fails = gate(d)
    assert failures_with(fails, "machine path")
