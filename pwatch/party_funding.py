"""Party-funding declarations (CHG-PW-035).

A small register of officially disclosed donations, and of news reports about
those donations. Recipients are parties. Donors are entities only; private
persons are not recorded as donors or signatories. Public office-bearers may be
named in their public role. Labels are the CoalitionWatch set. Adverse items
need a right-of-reply object that stays pending until the owner records otherwise.
There is no public funding page in this change.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from pwatch.coalitions import BOX_PATH_RE, FORBIDDEN_KEYS, FORBIDDEN_WORDS_RE, check_claim
from pwatch.ror import check_right_of_reply
from pwatch.settings import PARTY_FUNDING_PATH, PARTY_FUNDING_SCHEMA_PATH, REPO_ROOT
from pwatch.sources import load_registry
from pwatch.schema import retrieved_at_is_future

LABELS = ("Proven", "Established", "Alleged", "Disputed", "Not established")
DONOR_TYPES = ("trust", "company", "party", "foundation", "organ_of_state", "other_entity")
DECLARATION_CLASSES = ("timely", "late_submission")
DONATION_TYPES = ("monetary", "in_kind")

PERSON_PREFIX_RE = re.compile(
    r"^(MR|MRS|MISS|MS|DR|PROF|REV|HON)\b\.?\s+",
    re.IGNORECASE,
)
ENTITY_TOKEN_RE = re.compile(
    r"\b(TRUST|PTY|LTD|LIMITED|FOUNDATION|NPC|PARTY|CONGRESS|COMMISSION|FUND|"
    r"HOLDINGS|CONSORTIUM|CORPORATION|INC|SOC|DEPARTMENT|MUNICIPALITY|"
    r"GOVERNMENT|BOARD|INSTITUTE|UNIVERSITY|CC)\b",
    re.IGNORECASE,
)
# Extra family wording the CoalitionWatch word list does not already catch.
EXTRA_FAMILY_RE = re.compile(
    r"\b(sister-in-law|brother-in-law|son-in-law|daughter-in-law|private family)\b",
    re.IGNORECASE,
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
YEAR_RE = re.compile(r"^\d{4}/\d{4}$")


def load_party_funding(path: Path | None = None) -> dict[str, Any]:
    p = path or PARTY_FUNDING_PATH
    return json.loads(p.read_text(encoding="utf-8"))


def _is_obj(x: Any) -> bool:
    return isinstance(x, dict)


def _walk_strings(obj: Any, loc: str) -> Iterator[tuple[str, str, str]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield (f"{loc}.{k}", str(k), "")
            yield from _walk_strings(v, f"{loc}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, f"{loc}[{i}]")
    elif isinstance(obj, str):
        yield (loc, "", obj)


def check_public_role_only(doc: dict[str, Any]) -> list[str]:
    """No private or family details, contact details, ID numbers or machine paths."""
    from pwatch.site import EMAIL_RE, SA_ID_RE, SA_PHONE_RE

    fails: list[str] = []
    for loc, key, text in _walk_strings(doc, "party_funding"):
        if key and key.lower() in FORBIDDEN_KEYS:
            fails.append(f"{loc}: field {key!r} is not allowed (public role only)")
        if not text:
            continue
        if EMAIL_RE.search(text):
            fails.append(f"{loc}: contains an e-mail address")
        if SA_PHONE_RE.search(text):
            fails.append(f"{loc}: looks like a phone number")
        if SA_ID_RE.search(text):
            fails.append(f"{loc}: has a 13-digit number (possible SA ID)")
        m = FORBIDDEN_WORDS_RE.search(text) or EXTRA_FAMILY_RE.search(text)
        if m:
            fails.append(f"{loc}: private or family wording {m.group(0)!r} is not allowed")
        if BOX_PATH_RE.search(text):
            fails.append(f"{loc}: contains a machine path")
    return fails


def check_donor_is_entity(name: str, donor_type: str, loc: str) -> list[str]:
    fails: list[str] = []
    if donor_type not in DONOR_TYPES:
        fails.append(f"{loc}: donor_type must be one of {', '.join(DONOR_TYPES)}, not {donor_type!r}")
    if PERSON_PREFIX_RE.search(name or ""):
        fails.append(f"{loc}: donor {name!r} looks like a private person and must not be recorded")
    if not ENTITY_TOKEN_RE.search(name or ""):
        fails.append(
            f"{loc}: donor {name!r} has no entity token (for example Trust, (Pty) Ltd, Party) "
            "and must not be recorded as a private person"
        )
    return fails


def _check_as_claim(obj: dict[str, Any], loc: str, *, registry: dict[str, str], now: datetime, as_of: date) -> list[str]:
    """Reuse CoalitionWatch label and source-tier rules."""
    return check_claim(obj, loc, registry=registry, now=now, as_of=as_of)


def _check_receipt(rec: dict[str, Any], loc: str, as_of: date, *, registry: dict[str, str], now: datetime) -> list[str]:
    fails: list[str] = []
    if not rec.get("id"):
        fails.append(f"{loc}: id is required")
    amount = rec.get("amount_zar")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        fails.append(f"{loc}: amount_zar must be a positive integer of rands")
    received = rec.get("received_on")
    if not isinstance(received, str) or not DATE_RE.match(received):
        fails.append(f"{loc}: received_on must be YYYY-MM-DD")
    else:
        try:
            if date.fromisoformat(received) > as_of:
                fails.append(f"{loc}: received_on {received} is after the document date {as_of}")
        except ValueError:
            fails.append(f"{loc}: received_on is not a valid date")
    if rec.get("donation_type") not in DONATION_TYPES:
        fails.append(f"{loc}: donation_type must be one of {', '.join(DONATION_TYPES)}")
    if rec.get("declaration") not in DECLARATION_CLASSES:
        fails.append(f"{loc}: declaration must be one of {', '.join(DECLARATION_CLASSES)}")
    if not str(rec.get("published_in") or "").strip():
        fails.append(f"{loc}: published_in must name the official list or section")
    fails += _check_as_claim(rec, loc, registry=registry, now=now, as_of=as_of)
    for i, src in enumerate(rec.get("sources") or []):
        if not _is_obj(src):
            continue
        digest = src.get("sha256")
        if digest is not None and not (isinstance(digest, str) and SHA256_RE.match(digest)):
            fails.append(f"{loc}.sources[{i}]: sha256 must be a 64-character lowercase hex digest")
    return fails


def _check_allegation(
    item: dict[str, Any],
    loc: str,
    *,
    drafts_root: Path,
    as_of: date,
    registry: dict[str, str],
    now: datetime,
) -> list[str]:
    fails: list[str] = []
    if not item.get("id"):
        fails.append(f"{loc}: id is required")
    if not str(item.get("summary") or "").strip():
        fails.append(f"{loc}: summary is required")
    fails += _check_as_claim(item, loc, registry=registry, now=now, as_of=as_of)
    if item.get("adverse"):
        fails += check_right_of_reply(
            item.get("right_of_reply") if _is_obj(item.get("right_of_reply")) else None,
            drafts_root=drafts_root,
            as_of=as_of,
            locator=f"{loc}.right_of_reply",
        )
    elif item.get("right_of_reply") is not None:
        fails.append(f"{loc}: right_of_reply is only for adverse items")
    return fails


def check_entry(
    entry: dict[str, Any],
    loc: str,
    *,
    drafts_root: Path,
    as_of: date,
    registry: dict[str, str],
    now: datetime,
) -> list[str]:
    fails: list[str] = []
    if not entry.get("id"):
        fails.append(f"{loc}: id is required")
    if not str(entry.get("recipient") or "").strip():
        fails.append(f"{loc}: recipient is required")
    fails += check_donor_is_entity(str(entry.get("donor") or ""), str(entry.get("donor_type") or ""), loc)
    if not (isinstance(entry.get("financial_year"), str) and YEAR_RE.match(entry["financial_year"])):
        fails.append(f"{loc}: financial_year must be YYYY/YYYY")
    if entry.get("currency") != "ZAR":
        fails.append(f"{loc}: currency must be ZAR")
    receipts = entry.get("declared_receipts")
    if not isinstance(receipts, list) or not receipts:
        fails.append(f"{loc}: declared_receipts must be a non-empty list")
        receipts = []
    total = 0
    seen_ids: set[str] = set()
    for i, rec in enumerate(receipts):
        rl = f"{loc}.declared_receipts[{i}]"
        if not _is_obj(rec):
            fails.append(f"{rl}: must be an object")
            continue
        rid = rec.get("id")
        if isinstance(rid, str) and rid:
            if rid in seen_ids:
                fails.append(f"{rl}: duplicate id {rid!r}")
            seen_ids.add(rid)
        fails += _check_receipt(rec, rl, as_of, registry=registry, now=now)
        if isinstance(rec.get("amount_zar"), int) and not isinstance(rec.get("amount_zar"), bool):
            total += rec["amount_zar"]
    declared_total = entry.get("declared_total_zar")
    if not isinstance(declared_total, int) or isinstance(declared_total, bool):
        fails.append(f"{loc}: declared_total_zar must be an integer of rands")
    elif receipts and declared_total != total:
        fails.append(f"{loc}: declared_total_zar {declared_total} does not equal the sum of receipts {total}")
    total_claim = {
        "label": entry.get("declared_total_label"),
        "sources": entry.get("declared_total_sources"),
    }
    fails += _check_as_claim(total_claim, f"{loc}.declared_total", registry=registry, now=now, as_of=as_of)
    q1 = entry.get("q1_publication")
    if q1 is not None:
        if not _is_obj(q1):
            fails.append(f"{loc}.q1_publication: must be an object")
        else:
            fails += _check_as_claim(q1, f"{loc}.q1_publication", registry=registry, now=now, as_of=as_of)
    allegations = entry.get("allegations")
    if allegations is None:
        allegations = []
    if not isinstance(allegations, list):
        fails.append(f"{loc}.allegations: must be a list")
        allegations = []
    for i, item in enumerate(allegations):
        al = f"{loc}.allegations[{i}]"
        if not _is_obj(item):
            fails.append(f"{al}: must be an object")
            continue
        fails += _check_allegation(
            item, al, drafts_root=drafts_root, as_of=as_of, registry=registry, now=now
        )
    return fails


def check_party_funding(
    doc: dict[str, Any],
    *,
    as_of: date | None = None,
    drafts_root: Path | None = None,
    now: datetime | None = None,
    registry: dict[str, str] | None = None,
) -> list[str]:
    """Return DQ failure messages for the party-funding document. Empty means pass."""
    as_of = as_of or date.today()
    now = now or datetime.now(timezone.utc)
    drafts_root = drafts_root or REPO_ROOT
    registry = registry if registry is not None else load_registry()
    fails: list[str] = []
    if not _is_obj(doc):
        return ["party_funding: document must be an object"]
    if doc.get("schema_version") != 1:
        fails.append("party_funding: schema_version must be 1")
    as_of_raw = doc.get("as_of")
    if not isinstance(as_of_raw, str) or not DATE_RE.match(as_of_raw):
        fails.append("party_funding: as_of must be YYYY-MM-DD")
    else:
        try:
            doc_as_of = date.fromisoformat(as_of_raw)
        except ValueError:
            fails.append("party_funding: as_of is not a valid date")
            doc_as_of = as_of
        else:
            if doc_as_of > as_of:
                fails.append(f"party_funding: as_of {as_of_raw} is after the check date {as_of}")
            as_of = doc_as_of
    if doc.get("labels") != list(LABELS):
        fails.append(f"party_funding: labels must be exactly {list(LABELS)}")
    if not str(doc.get("scope") or "").strip():
        fails.append("party_funding: scope is required")
    fails += check_public_role_only(doc)
    if retrieved_at_is_future(doc.get("retrieved_at"), now) if doc.get("retrieved_at") else False:
        fails.append("party_funding: retrieved_at is later than the run time")
    entries = doc.get("entries")
    if not isinstance(entries, list) or not entries:
        fails.append("party_funding: entries must be a non-empty list")
        return fails
    seen: set[str] = set()
    for i, entry in enumerate(entries):
        loc = f"party_funding.entries[{i}]"
        if not _is_obj(entry):
            fails.append(f"{loc}: must be an object")
            continue
        eid = entry.get("id")
        if isinstance(eid, str) and eid:
            if eid in seen:
                fails.append(f"{loc}: duplicate id {eid!r}")
            seen.add(eid)
        fails += check_entry(
            entry, loc, drafts_root=drafts_root, as_of=as_of, registry=registry, now=now
        )
    return fails


def summary(doc: dict[str, Any]) -> dict[str, int]:
    entries = doc.get("entries") if _is_obj(doc) else None
    if not isinstance(entries, list):
        return {"entries": 0, "receipts": 0, "allegations": 0}
    receipts = 0
    allegations = 0
    for e in entries:
        if not _is_obj(e):
            continue
        recs = e.get("declared_receipts")
        receipts += len(recs) if isinstance(recs, list) else 0
        al = e.get("allegations")
        allegations += len(al) if isinstance(al, list) else 0
    return {"entries": len(entries), "receipts": receipts, "allegations": allegations}


def party_funding_warnings(doc: dict[str, Any], registry: dict[str, str] | None = None) -> list[str]:
    """Reserved for non-fatal notes. Currently none."""
    return []
