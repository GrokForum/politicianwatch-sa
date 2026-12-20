"""Shared South African geography key helpers and fail-closed checks (CHG-PW-048).

Pinned to watch-directory's canonical municipal table via geo-ref.lock.json (tag geo-v1.0.0,
mdb_vintage "2021"). Primary municipal key is (mdb_code, mdb_vintage); province codes use the
closed 9-value enum {EC, FS, GP, KZN, LP, MP, NC, NW, WC}. Non-municipal records use JSON null.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pwatch.settings import REPO_ROOT

GEO_REF_LOCK_PATH = REPO_ROOT / "geo-ref.lock.json"

PROVINCE_CODES: frozenset[str] = frozenset({"EC", "FS", "GP", "KZN", "LP", "MP", "NC", "NW", "WC"})
VALID_MDB_VINTAGES: frozenset[str] = frozenset({"2021", "2026"})
ACTIVE_MDB_VINTAGE = "2021"

TAG_RE = re.compile(r"^geo-v\d+\.\d+\.\d+$")
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
MDB_CODE_RE = re.compile(r"^[A-Z]{2,3}[0-9]*$")

# Verified against https://watch.grokforum.site/data/v1/geo/sa_geo_municipalities.json (geo-v1.0.0).
METRO_GEO: dict[str, dict[str, str]] = {
    "JHB": {"mdb_code": "JHB", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "GP"},
    "TSH": {"mdb_code": "TSH", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "GP"},
    "EKU": {"mdb_code": "EKU", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "GP"},
    "CPT": {"mdb_code": "CPT", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "WC"},
    "ETH": {"mdb_code": "ETH", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "KZN"},
    "NMA": {"mdb_code": "NMA", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "EC"},
    "BUF": {"mdb_code": "BUF", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "EC"},
    "MAN": {"mdb_code": "MAN", "mdb_vintage": ACTIVE_MDB_VINTAGE, "province_code": "FS"},
}

COALITION_ID_TO_MDB: dict[str, str] = {
    "JHB": "JHB",
    "TSH": "TSH",
    "EKU": "EKU",
    "CPT": "CPT",
    "ETH": "ETH",
    "NMB": "NMA",
    "BUF": "BUF",
    "MAN": "MAN",
}

COUNCIL_TO_METRO_GEO: dict[str, dict[str, str]] = {
    "City of Johannesburg": METRO_GEO["JHB"],
    "City of Tshwane": METRO_GEO["TSH"],
    "City of Ekurhuleni": METRO_GEO["EKU"],
    "Ekurhuleni": METRO_GEO["EKU"],
    "City of Cape Town": METRO_GEO["CPT"],
    "Cape Town": METRO_GEO["CPT"],
    "eThekwini Municipality": METRO_GEO["ETH"],
    "eThekwini": METRO_GEO["ETH"],
    "Nelson Mandela Bay": METRO_GEO["NMA"],
    "Buffalo City": METRO_GEO["BUF"],
    "Mangaung": METRO_GEO["MAN"],
}


def geo_for_metro_code(code: str | None) -> dict[str, str | None]:
    if code and code in METRO_GEO:
        return dict(METRO_GEO[code])
    return {"mdb_code": None, "mdb_vintage": None, "province_code": None}


def geo_for_council(council: str | None) -> dict[str, str | None]:
    if council and council in COUNCIL_TO_METRO_GEO:
        return dict(COUNCIL_TO_METRO_GEO[council])
    return {"mdb_code": None, "mdb_vintage": None, "province_code": None}


def load_geo_ref_lock(path: Path | None = None) -> dict[str, Any]:
    lock_path = path or GEO_REF_LOCK_PATH
    return json.loads(lock_path.read_text(encoding="utf-8"))


def check_geo_ref_lock(path: Path | None = None) -> list[str]:
    lock_path = path or GEO_REF_LOCK_PATH
    if not lock_path.is_file():
        return [f"geo-ref.lock.json: missing lock file at {lock_path.name}"]
    try:
        data = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"geo-ref.lock.json: invalid JSON ({exc})"]
    if not isinstance(data, dict):
        return ["geo-ref.lock.json: root must be a JSON object"]
    fails: list[str] = []
    tag = data.get("tag")
    if not isinstance(tag, str) or not TAG_RE.match(tag):
        fails.append(f"geo-ref.lock.json: tag must match geo-vX.Y.Z, got {tag!r}")
    sha = data.get("commit_sha")
    if not isinstance(sha, str) or not SHA40_RE.match(sha):
        fails.append(f"geo-ref.lock.json: commit_sha must be 40 lowercase hex chars, got {sha!r}")
    vintage = data.get("mdb_vintage")
    if not isinstance(vintage, str) or vintage not in VALID_MDB_VINTAGES:
        fails.append(f"geo-ref.lock.json: mdb_vintage must be one of {sorted(VALID_MDB_VINTAGES)}, got {vintage!r}")
    return fails


def check_geo_fields(
    record: dict[str, Any],
    *,
    locator: str,
    require_municipal: bool = False,
    expected_mdb_code: str | None = None,
    expected_province_code: str | None = None,
    locked_vintage: str | None = None,
) -> list[str]:
    """Fail-closed validation of (mdb_code, mdb_vintage, province_code) on a profile or metro."""
    fails: list[str] = []
    has_any = any(k in record for k in ("mdb_code", "mdb_vintage", "province_code"))
    if not has_any and not require_municipal:
        return fails

    mdb_code = record.get("mdb_code")
    mdb_vintage = record.get("mdb_vintage")
    province_code = record.get("province_code")

    if mdb_code is None:
        if require_municipal:
            fails.append(f"{locator}.mdb_code: missing or null mdb_code on municipal record")
        if mdb_vintage is not None and (not isinstance(mdb_vintage, str) or mdb_vintage not in VALID_MDB_VINTAGES):
            fails.append(f"{locator}.mdb_vintage: invalid mdb_vintage {mdb_vintage!r}")
    else:
        if not isinstance(mdb_code, str) or not MDB_CODE_RE.match(mdb_code):
            fails.append(f"{locator}.mdb_code: must be an uppercase MDB code string, got {mdb_code!r}")
        if not isinstance(mdb_vintage, str) or mdb_vintage not in VALID_MDB_VINTAGES:
            fails.append(f"{locator}.mdb_vintage: must be one of {sorted(VALID_MDB_VINTAGES)}, got {mdb_vintage!r}")
        elif locked_vintage and mdb_vintage != locked_vintage:
            fails.append(f"{locator}.mdb_vintage: {mdb_vintage!r} does not match geo-ref.lock.json ({locked_vintage!r})")
        if expected_mdb_code and mdb_code != expected_mdb_code:
            fails.append(f"{locator}.mdb_code: {mdb_code!r} does not match expected {expected_mdb_code!r}")

    if province_code is None:
        if require_municipal:
            fails.append(f"{locator}.province_code: missing or null province_code on municipal record")
    else:
        if not isinstance(province_code, str) or province_code not in PROVINCE_CODES:
            fails.append(
                f"{locator}.province_code: unknown province_code {province_code!r} "
                f"(allowed: {sorted(PROVINCE_CODES)})"
            )
        elif expected_province_code and province_code != expected_province_code:
            fails.append(
                f"{locator}.province_code: {province_code!r} does not match expected {expected_province_code!r}"
            )

    return fails
