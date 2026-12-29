"""Weekly updates window: data format, loading and fail-closed validation (CHG-PW-052).

One JSON file per weekly update in `data/updates/`, named `<YYYY-MM-DD>-<slug>.json` (the date is the
week end). The shape is documented in `schemas/weekly-updates.schema.json` and
`docs/weekly-updates-pattern.md`.

Labels are the five profile labels Confirmed, Reported, Alleged, Disputed and Unknown. An item has one
main `label` and may add `also_labelled` entries for other aspects of the same item (for example an
outcome that is still Unknown), so a mixed label in the source brief is carried over, never merged.

`check_updates` fails closed: a missing or unreadable directory, invalid JSON, a missing label, a label
outside the five, a missing or malformed date, an item without a source, a source without an http(s) URL,
unknown fields, and private-detail patterns all fail.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pwatch.settings import DATA_DIR

UPDATES_DIR = DATA_DIR / "updates"
UPDATE_LABELS = ("Confirmed", "Reported", "Alleged", "Disputed", "Unknown")
SCHEMA_VERSION = 1
FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9]+(?:-[a-z0-9]+)*)\.json$")
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

WEEK_REQUIRED = ("schema_version", "id", "kind", "title", "week_start", "week_end", "checked_on", "summary", "items")
WEEK_OPTIONAL = ("open_questions", "checked_nothing_new")
ITEM_REQUIRED = ("id", "section", "date", "area", "headline", "body", "label", "sources")
ITEM_OPTIONAL = ("date_note", "label_note", "also_labelled")
SOURCE_REQUIRED = ("outlet", "date", "url")
SOURCE_OPTIONAL = ("note",)
ALSO_REQUIRED = ("aspect", "label")
ALSO_OPTIONAL = ("note",)
NOTE_REQUIRED = ("area", "text")
NOTE_OPTIONAL = ("sources",)

FORBIDDEN_KEYS = frozenset(
    {
        "id_number", "identity_number", "passport", "address", "home_address", "phone", "telephone", "cell",
        "mobile", "email", "e_mail", "spouse", "wife", "husband", "partner_name", "children", "child", "family",
        "health", "medical",
    }
)
FORBIDDEN_WORDS_RE = re.compile(
    r"\b(spouse|husband|wife|married to|children|daughter|home address|id number|identity number|medical|diagnos\w+)\b",
    re.IGNORECASE,
)
INTERNAL_RE = re.compile(
    r"(/work[s]pace|/ho[m]e/box|/cursor/stores|agent-d[a]ta|not for publication|internal research|weekly-\d{4}-\d{2}-\d{2})",
    re.IGNORECASE,
)


class UpdatesError(ValueError):
    """The weekly updates data cannot be loaded or is not valid."""


def _is_date(value: Any) -> bool:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _safe_url(url: Any) -> bool:
    if not isinstance(url, str) or any(c.isspace() for c in url):
        return False
    try:
        u = urlparse(url)
        host = u.hostname
        _ = u.port
    except ValueError:
        return False
    if any(ord(c) < 32 or ord(c) == 127 for c in url) or "\\" in url:
        return False
    if u.username is not None or u.password is not None:
        return False
    return u.scheme in ("http", "https") and bool(u.netloc) and bool(host)


def _registry_error(url: str) -> str | None:
    """Weekly updates may cite only registered tier 1, 2, 3 or party sources within their limits."""
    from pwatch import sources

    try:
        entries = sources.load_entries()
        if not entries:
            return "source registry is empty"
        scope = sources.source_scope_error(url)
        if scope:
            return scope
        tier = sources.tier_of(url)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return f"cannot check source registry ({exc.__class__.__name__})"
    if tier in sources.FAIL_TIERS:
        return f"source {url} is on a {tier} domain and cannot be cited"
    if tier not in ("1", "2", "3", "party"):
        return f"source {url} is not on an allowed domain in the source registry (data/sources.json)"
    return None


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _fields(obj: dict[str, Any], required: tuple[str, ...], optional: tuple[str, ...], loc: str, fails: list[str]) -> None:
    for key in required:
        if key not in obj:
            fails.append(f"{loc}: missing required field {key!r}")
    for key in obj:
        if key not in required and key not in optional:
            fails.append(f"{loc}: unknown field {key!r}")
        if key.lower() in FORBIDDEN_KEYS:
            fails.append(f"{loc}: field {key!r} is not allowed (public role only)")


def _walk_strings(obj: Any, loc: str):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield (f"{loc}.{k}", v if isinstance(v, str) else "")
            yield from _walk_strings(v, f"{loc}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, f"{loc}[{i}]")


def _privacy(doc: Any, loc: str, fails: list[str]) -> None:
    from pwatch.site import EMAIL_RE, SA_ID_RE, SA_PHONE_RE

    for where, text in _walk_strings(doc, loc):
        if not text:
            continue
        if EMAIL_RE.search(text):
            fails.append(f"{where}: contains an e-mail address")
        if SA_PHONE_RE.search(text):
            fails.append(f"{where}: looks like a phone number")
        if SA_ID_RE.search(text):
            fails.append(f"{where}: has a 13-digit number (possible SA ID)")
        m = FORBIDDEN_WORDS_RE.search(text)
        if m:
            fails.append(f"{where}: private or family wording {m.group(0)!r} is not allowed")
        m = INTERNAL_RE.search(text)
        if m:
            fails.append(f"{where}: internal-only wording or machine path {m.group(0)!r} is not allowed")


def _label(value: Any, loc: str, fails: list[str]) -> None:
    if value is None or (isinstance(value, str) and not value.strip()):
        fails.append(f"{loc}: missing label")
    elif not isinstance(value, str) or value not in UPDATE_LABELS:
        fails.append(f"{loc}: label {value!r} is not one of {', '.join(UPDATE_LABELS)}")


def _sources(value: Any, loc: str, fails: list[str], *, required: bool) -> None:
    if value is None or value == []:
        if required:
            fails.append(f"{loc}: no source (every item links at least one dated source)")
        return
    if not isinstance(value, list):
        fails.append(f"{loc}: sources must be a list")
        return
    for i, s in enumerate(value):
        sloc = f"{loc}.sources[{i}]"
        if not isinstance(s, dict):
            fails.append(f"{sloc}: source must be an object")
            continue
        _fields(s, SOURCE_REQUIRED, SOURCE_OPTIONAL, sloc, fails)
        if not _text(s.get("outlet")):
            fails.append(f"{sloc}: missing source outlet")
        if "date" not in s or not _is_date(s.get("date")):
            fails.append(f"{sloc}: missing or invalid source date (want YYYY-MM-DD)")
        if "url" not in s or not _text(s.get("url")):
            fails.append(f"{sloc}: missing source URL")
        elif not _safe_url(s.get("url")):
            fails.append(f"{sloc}: source URL must be http(s)")
        else:
            err = _registry_error(s["url"])
            if err:
                fails.append(f"{sloc}: {err}")
        if "note" in s and not _text(s.get("note")):
            fails.append(f"{sloc}: source note must be non-empty text")


def check_week(doc: Any, loc: str, *, filename: str | None = None) -> list[str]:
    """Validate one weekly update document. Returns failures (empty = valid)."""
    fails: list[str] = []
    if not isinstance(doc, dict):
        return [f"{loc}: weekly update must be a JSON object"]
    _fields(doc, WEEK_REQUIRED, WEEK_OPTIONAL, loc, fails)
    if doc.get("schema_version") != SCHEMA_VERSION:
        fails.append(f"{loc}: schema_version must be {SCHEMA_VERSION}")
    for key in ("id", "kind", "title", "summary"):
        if key in doc and not _text(doc.get(key)):
            fails.append(f"{loc}: {key} must be non-empty text")
    if _text(doc.get("id")) and not ID_RE.match(doc["id"]):
        fails.append(f"{loc}: id must be lowercase letters, digits and hyphens")
    for key in ("week_start", "week_end", "checked_on"):
        if key in doc and not _is_date(doc.get(key)):
            fails.append(f"{loc}: {key} is missing or not a YYYY-MM-DD date")
    if _is_date(doc.get("week_start")) and _is_date(doc.get("week_end")) and doc["week_start"] > doc["week_end"]:
        fails.append(f"{loc}: week_start is after week_end")
    if filename is not None:
        m = FILE_RE.match(filename)
        if not m:
            fails.append(f"{loc}: file name must be <YYYY-MM-DD>-<slug>.json")
        else:
            if _is_date(doc.get("week_end")) and m.group(1) != doc["week_end"]:
                fails.append(f"{loc}: file name date {m.group(1)} does not match week_end {doc['week_end']}")
            if _text(doc.get("id")) and m.group(2) != doc["id"]:
                fails.append(f"{loc}: file name slug {m.group(2)!r} does not match id {doc['id']!r}")

    items = doc.get("items")
    if "items" in doc and not isinstance(items, list):
        fails.append(f"{loc}: items must be a list")
        items = []
    seen: set[str] = set()
    for i, item in enumerate(items or []):
        iloc = f"{loc}.items[{i}]"
        if not isinstance(item, dict):
            fails.append(f"{iloc}: item must be an object")
            continue
        _fields(item, ITEM_REQUIRED, ITEM_OPTIONAL, iloc, fails)
        for key in ("id", "section", "area", "headline", "body"):
            if key in item and not _text(item.get(key)):
                fails.append(f"{iloc}: {key} must be non-empty text")
        if _text(item.get("id")):
            if not ID_RE.match(item["id"]):
                fails.append(f"{iloc}: id must be lowercase letters, digits and hyphens")
            if item["id"] in seen:
                fails.append(f"{iloc}: duplicate item id {item['id']!r}")
            seen.add(item["id"])
        if "date" not in item or not _is_date(item.get("date")):
            fails.append(f"{iloc}: missing or invalid item date (want YYYY-MM-DD)")
        if "date_note" in item and not _text(item.get("date_note")):
            fails.append(f"{iloc}: date_note must be non-empty text")
        if "label" not in item:
            fails.append(f"{iloc}: missing label")
        else:
            _label(item.get("label"), iloc, fails)
        if "label_note" in item and not _text(item.get("label_note")):
            fails.append(f"{iloc}: label_note must be non-empty text")
        also = item.get("also_labelled", [])
        if not isinstance(also, list):
            fails.append(f"{iloc}: also_labelled must be a list")
        else:
            for j, a in enumerate(also):
                aloc = f"{iloc}.also_labelled[{j}]"
                if not isinstance(a, dict):
                    fails.append(f"{aloc}: entry must be an object")
                    continue
                _fields(a, ALSO_REQUIRED, ALSO_OPTIONAL, aloc, fails)
                if not _text(a.get("aspect")):
                    fails.append(f"{aloc}: missing aspect")
                _label(a.get("label"), aloc, fails)
                if "note" in a and not _text(a.get("note")):
                    fails.append(f"{aloc}: note must be non-empty text")
        _sources(item.get("sources"), iloc, fails, required=True)

    for key in ("open_questions", "checked_nothing_new"):
        notes = doc.get(key, [])
        if not isinstance(notes, list):
            fails.append(f"{loc}: {key} must be a list")
            continue
        for i, n in enumerate(notes):
            nloc = f"{loc}.{key}[{i}]"
            if not isinstance(n, dict):
                fails.append(f"{nloc}: entry must be an object")
                continue
            _fields(n, NOTE_REQUIRED, NOTE_OPTIONAL, nloc, fails)
            for f in NOTE_REQUIRED:
                if f in n and not _text(n.get(f)):
                    fails.append(f"{nloc}: {f} must be non-empty text")
            if "sources" in n:
                _sources(n.get("sources"), nloc, fails, required=False)
    _privacy(doc, loc, fails)
    return fails


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key {k!r}")
        out[k] = v
    return out


def load_updates(directory: Path | None = None) -> tuple[list[tuple[Path, Any]], list[str]]:
    """Read every weekly update file. Returns (files sorted by name, load failures)."""
    d = directory or UPDATES_DIR
    if not d.is_dir():
        return [], [f"updates directory is missing: data/updates"]
    docs: list[tuple[Path, Any]] = []
    fails: list[str] = []
    try:
        paths = sorted(d.iterdir())
    except OSError as exc:
        return [], [f"cannot read data/updates ({exc.__class__.__name__})"]
    if not paths:
        fails.append("data/updates has no weekly update files")
    for p in paths:
        if p.is_symlink() or not p.is_file():
            fails.append(f"data/updates/{p.name}: unexpected entry (want a regular *.json file)")
            continue
        if p.suffix != ".json":
            fails.append(f"data/updates/{p.name}: unexpected file (want *.json)")
            continue
        try:
            docs.append((p, json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_keys)))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            fails.append(f"data/updates/{p.name}: cannot read JSON ({exc.__class__.__name__})")
    return docs, fails


def check_updates(directory: Path | None = None) -> list[str]:
    """Fail-closed validation of all weekly updates."""
    docs, fails = load_updates(directory)
    ids: dict[str, str] = {}
    for p, doc in docs:
        loc = f"data/updates/{p.name}"
        fails += check_week(doc, loc, filename=p.name)
        if isinstance(doc, dict) and _text(doc.get("id")) and _is_date(doc.get("week_end")):
            key = f"{doc['week_end']}-{doc['id']}"
            if key in ids:
                fails.append(f"{loc}: duplicate week page {key!r} (also in {ids[key]})")
            ids[key] = p.name
    return fails


def weeks_newest_first(docs: list[tuple[Path, Any]]) -> list[dict[str, Any]]:
    return sorted((d for _, d in docs if isinstance(d, dict)), key=lambda d: (str(d.get("week_end")), str(d.get("id"))), reverse=True)


def label_counts(weeks: list[dict[str, Any]]) -> dict[str, int]:
    """Count main item labels plus also_labelled labels."""
    counts = {label: 0 for label in UPDATE_LABELS}
    for w in weeks:
        items = w.get("items")
        for item in items if isinstance(items, list) else []:
            if isinstance(item, dict):
                label = item.get("label")
                if isinstance(label, str) and label in counts:
                    counts[label] += 1
                also = item.get("also_labelled")
                for a in also if isinstance(also, list) else []:
                    if isinstance(a, dict):
                        extra = a.get("label")
                        if isinstance(extra, str) and extra in counts:
                            counts[extra] += 1
    return counts


def summary(weeks: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "weeks": len(weeks),
        "items": sum(len(w["items"]) for w in weeks if isinstance(w.get("items"), list)),
        "latest_week_end": max((str(w.get("week_end")) for w in weeks), default=None),
        "labels": label_counts(weeks),
    }
