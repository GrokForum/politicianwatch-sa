"""CHG-PW-024: the source register (data/sources/source-register.json) against its schema and policy rules.

No JSON Schema library is a dependency of this project, so a small validator for the subset of
draft 2020-12 that the schema uses (type, const, enum, required, properties, additionalProperties,
items, minItems, maxItems, minLength, minimum, pattern, $ref to #/$defs) is included here.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
REGISTER = ROOT / "data" / "sources" / "source-register.json"
SCHEMA = ROOT / "schemas" / "source-register.schema.json"
DOC = ROOT / "docs" / "source-register.md"
RFC = ROOT / "itil" / "changes" / "CHG-PW-024-source-expansion-rfc.md"
NEW_FILES = [REGISTER, SCHEMA, DOC, RFC]

EXISTING = {"iec", "government_gazette", "city_of_johannesburg"}
APPROVED = {"pmg", "treasury_municipal_data", "parliament", "justice", "presidency"}
METRO_CODES = {"JHB", "TSH", "EKU", "ETH", "CPT", "NMA", "BUF", "MAN"}
DOMAIN_REGISTRY = ROOT / "data" / "sources.json"

_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "null": type(None),
}


def _is_type(value, name: str) -> bool:
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[name])


def validate(value, schema: dict, root: dict, path: str = "$") -> list[str]:
    """Return a list of violations (empty = valid)."""
    if "$ref" in schema:
        ref = schema["$ref"]
        assert ref.startswith("#/"), ref
        node = root
        for part in ref[2:].split("/"):
            node = node[part]
        return validate(value, node, root, path)
    errs: list[str] = []
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(value, t) for t in types):
            return [f"{path}: expected {types}, got {type(value).__name__}"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: must equal {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} not in enum")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errs.append(f"{path}: shorter than {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: {value!r} does not match {schema['pattern']}")
    if isinstance(value, int) and not isinstance(value, bool) and "minimum" in schema and value < schema["minimum"]:
        errs.append(f"{path}: below minimum")
    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                errs.append(f"{path}: missing required {req!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    errs.append(f"{path}: unexpected property {key!r}")
        for key, sub in props.items():
            if key in value:
                errs.extend(validate(value[key], sub, root, f"{path}.{key}"))
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(f"{path}: more than {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(value):
                errs.extend(validate(item, schema["items"], root, f"{path}[{i}]"))
    return errs


@pytest.fixture(scope="module")
def register() -> dict:
    return json.loads(REGISTER.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def schema() -> dict:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def by_id(register) -> dict:
    return {s["id"]: s for s in register["sources"]}


def test_validator_catches_a_bad_register(register, schema):
    bad = json.loads(json.dumps(register))
    del bad["sources"][0]["popia_notes"]
    bad["sources"][1]["status"] = "scrape_everything"
    bad["scope"]["ror_default"] = "sent"
    errs = validate(bad, schema, schema)
    assert any("popia_notes" in e for e in errs)
    assert any("status" in e for e in errs)
    assert any("ror_default" in e for e in errs)


def test_register_matches_schema(register, schema):
    assert validate(register, schema, schema) == []


def test_ids_unique_and_non_future_sources_have_urls(register):
    ids = [s["id"] for s in register["sources"]]
    assert len(ids) == len(set(ids))
    for s in register["sources"]:
        if s["group"] != "future_track":
            assert s["urls"], s["id"]


def test_existing_and_five_approved_sources_present(by_id):
    assert EXISTING | APPROVED <= set(by_id)
    for sid in EXISTING:
        assert by_id[sid]["group"] == "existing_primary"
        assert by_id[sid]["status"] == "active"
    for sid in APPROVED:
        s = by_id[sid]
        assert s["group"] == "approved_expansion"
        assert s["status"] == "approved_not_ingested"  # nothing is collected by this change
        assert s["verification_tier"] == "1"
        assert s["owner_go_required_before_use"] is True
        assert s["ror_applies"] is True
        assert s["popia_notes"].strip() and s["terms_and_robots"].strip() and s["update_cadence"].strip()
        assert all(u["verified"] for u in s["urls"]), sid


def test_approved_sources_cover_metros_parliament_and_executive(by_id):
    coverage = {c for sid in APPROVED for c in by_id[sid]["coverage"]}
    assert {"metro", "parliament_na", "parliament_ncop", "national_executive", "courts"} <= coverage
    assert "metro" in by_id["treasury_municipal_data"]["coverage"]
    assert {"parliament_na", "parliament_ncop"} <= set(by_id["parliament"]["coverage"])
    assert "courts" in by_id["justice"]["coverage"]


def test_eight_metros_listed_with_johannesburg_the_only_pilot(register):
    codes = {m["code"] for m in register["metros"]}
    assert codes == METRO_CODES
    assert [m["code"] for m in register["metros"] if m["phase"] == "pilot_live"] == ["JHB"]


def test_labels_and_right_of_reply_default(register):
    assert register["scope"]["ror_default"] == "pending"
    assert set(register["scope"]["fact_labels"]) == {"Confirmed", "Reported", "Alleged", "Disputed", "Unknown", "Withheld (POPIA)"}


def test_electionsepush_is_link_only_no_scrape(by_id):
    s = by_id["electionsepush"]
    assert s["status"] == "link_only_no_scrape"
    assert s["access_method"] == "link_only"
    assert s["automated_fetch"] == "forbidden"
    assert s["verification_tier"] == "link_only"
    assert s["max_fact_label"] == "none"
    registry = {e["domain"]: e["tier"] for e in json.loads(DOMAIN_REGISTRY.read_text(encoding="utf-8"))["sources"]}
    assert registry["esp.info"] == "link_only"


def test_saflii_is_manual_lookup_only(by_id):
    s = by_id["saflii"]
    assert s["status"] == "manual_lookup_only"
    assert s["access_method"] == "manual_by_hand"
    assert s["automated_fetch"] == "forbidden"
    j = by_id["justice"]
    assert j["access_method"] == "manual_by_hand" and j["automated_fetch"] == "forbidden"


def test_future_research_track_is_deferred_and_off(by_id):
    s = by_id["beewatch_beneficiaries_research"]
    assert s["group"] == "future_track"
    assert s["status"] == "deferred_private_intake"
    assert s["public_site_enabled"] is False
    assert s["private_names_included"] is False
    assert s["separate_popia_review_required"] is True
    assert s["named_owner_go_required"] is True
    assert s["owner_go_required_before_use"] is True
    assert s["automated_fetch"] == "not_applicable" and s["access_method"] == "none"
    assert s["urls"] == []
    assert s["coverage"] == ["none"]
    # Only the track's own label may name anyone; the rest of the entry carries no personal names.
    rest = json.dumps({k: v for k, v in s.items() if k != "name"})
    assert "Gumede" not in rest and "BEE elites" in rest  # the elites page is mentioned only as disabled
    assert not [m for m in re.findall(r"\b(?:Mr|Mrs|Ms|Dr|Prof|Professor)\b\.? [A-Z][a-z]+", rest)]


def test_domain_registry_flags_match_the_registry(register):
    """`in_domain_registry` must be true to data/sources.json; `proposed_registry_additions` must not be in it."""
    registry = {e["domain"]: e["tier"] for e in json.loads(DOMAIN_REGISTRY.read_text(encoding="utf-8"))["sources"]}
    for s in register["sources"]:
        for d in s["in_domain_registry"]:
            assert d in registry, f"{s['id']}: {d} not in data/sources.json"
        for d in s.get("proposed_registry_additions", []):
            assert d not in registry, f"{s['id']}: {d} is already registered"


def test_register_urls_use_registered_or_proposed_domains(register):
    registry = {e["domain"] for e in json.loads(DOMAIN_REGISTRY.read_text(encoding="utf-8"))["sources"]}
    extra = {"github.com"}  # API documentation link for PMG
    for s in register["sources"]:
        allowed = registry | set(s.get("proposed_registry_additions", [])) | extra
        for u in s["urls"]:
            host = re.sub(r"^https?://", "", u["url"]).split("/")[0].lower()
            assert any(host == d or host.endswith("." + d) for d in allowed), f"{s['id']}: {host}"


def test_every_source_is_described_in_the_human_register():
    text = DOC.read_text(encoding="utf-8")
    ids = [s["id"] for s in json.loads(REGISTER.read_text(encoding="utf-8"))["sources"]]
    for sid in ids:
        assert f"`{sid}`" in text, sid
    for code in METRO_CODES:
        assert code in text


# Built from fragments so that this file itself carries no machine path (a tree-wide grep for them stays empty).
_ROOTS = ["/" + "work" + "space", "/" + "ho" + "me/", "/" + "cur" + "sor/", "/" + "tm" + "p/", "/" + "ro" + "ot/", "/" + "mn" + "t/", "~" + "/"]
BOX_PATH = re.compile(r"(?<![\w.%-])(" + "|".join(re.escape(r) for r in _ROOTS) + r")|[A-Za-z]:\\Users")
ROLE_CUE = re.compile(r"\b(?:[Rr]eviewed|[Aa]pproved|[Rr]equested|[Rr]elayed|[Ww]ritten|[Bb]uilt|[Rr]aised)\s+by\s+[A-Z][a-z]+\b")


def _scrub_targets() -> list[Path]:
    return [p for p in NEW_FILES if p.exists()]


@pytest.mark.parametrize("path", NEW_FILES, ids=lambda p: p.name)
def test_no_box_paths_in_new_files(path):
    text = path.read_text(encoding="utf-8")
    assert not BOX_PATH.search(text), BOX_PATH.search(text)


@pytest.mark.parametrize("path", NEW_FILES, ids=lambda p: p.name)
def test_no_role_cue_personal_or_agent_attribution(path):
    """Generic guard: no 'reviewed by <Name>' style attribution in the new files."""
    text = path.read_text(encoding="utf-8")
    assert not ROLE_CUE.search(text), ROLE_CUE.search(text)


@pytest.mark.skipif(not os.environ.get("PW_AGENT_NAMES_FILE"), reason="set PW_AGENT_NAMES_FILE to a one-name-per-line file to run the name check")
@pytest.mark.parametrize("path", NEW_FILES, ids=lambda p: p.name)
def test_no_agent_names_in_new_files(path):
    names = [
        line.strip()
        for line in Path(os.environ["PW_AGENT_NAMES_FILE"]).read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith(("#", "["))
    ]
    text = path.read_text(encoding="utf-8")
    for name in names:
        if name.lower() in {"politicianwatch", "grok bot"}:
            continue
        assert not re.search(rf"(?i)\b{re.escape(name)}\b", text), name
