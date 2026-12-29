"""Source registry (CHG-PW-004): which tier a source URL belongs to.

The registry is data/sources.json (domain -> tier); the human-readable list is docs/allowed-sources.md.
A domain matches itself and its subdomains ("www." is ignored).

Some entries also restrict the URL path or, for YouTube, the channel or video. A path-limited entry also rejects a URL whose decoded path contains '.' or '..' segments (including percent-encoded forms such as %2e%2e, mixed case, and encoded slashes). A backslash, including %5C after repeated decoding, counts as a slash. A URL on a
registered domain that fails those limits is out of scope: `tier_of` returns None and the
DQ gate fails the source (it is not merely a warning). Path and channel checks use the URL
alone; they do not fetch the remote page.

DQ rules built on it (see pwatch.dq):
- an adverse item that cites a tier-3 URL and no tier-1 or tier-2 URL fails, whatever party, unregistered or
  other URLs sit alongside it (CHG-PW-005);
- the same for a profile's identity link (CHG-PW-005);
- a source on a not_allowed or link_only domain fails;
- a source on a registered domain but outside that entry's path or channel limit fails;
- a domain not in the registry is a warning, not a failure.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from pwatch.settings import DATA_DIR

REGISTRY_PATH = DATA_DIR / "sources.json"
TIERS = ("1", "2", "3", "party", "self_reported", "link_only", "not_allowed")  # self_reported: CHG-PW-053
FAIL_TIERS = ("link_only", "not_allowed")

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_YT_VIDEO_PATHS = ("/watch", "/shorts/", "/embed/", "/live/", "/v/")


@lru_cache(maxsize=4)
def load_entries(path: Path = REGISTRY_PATH) -> tuple[dict[str, Any], ...]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for entry in data["sources"]:
        tier = str(entry["tier"])
        if tier not in TIERS:
            raise ValueError(f"{path}: unknown tier {tier!r} for {entry.get('domain')}")
        item = dict(entry)
        item["domain"] = str(entry["domain"]).lower().removeprefix("www.")
        item["tier"] = tier
        out.append(item)
    return tuple(out)


@lru_cache(maxsize=4)
def load_registry(path: Path = REGISTRY_PATH) -> dict[str, str]:
    return {entry["domain"]: entry["tier"] for entry in load_entries(path)}


def _parse(url: str):
    """urlparse with a backslash read as a slash, as browsers do (so a backslash cannot hide the path)."""
    return urlparse(str(url).replace("\\", "/"))


def host_of(url: str) -> str:
    host = (_parse(url).hostname or "").lower()
    return host.removeprefix("www.")


def _matching_entry(url: str, entries: tuple[dict[str, Any], ...] | None = None) -> dict[str, Any] | None:
    items = load_entries() if entries is None else entries
    host = host_of(url)
    best: dict[str, Any] | None = None
    for entry in items:
        domain = entry["domain"]
        if host == domain or host.endswith("." + domain):
            if best is None or len(domain) > len(best["domain"]):
                best = entry
    return best


def _decode_path(path: str) -> str:
    """Percent-decode a URL path (repeatedly), treat backslash as slash, then collapse slashes."""
    current = path or "/"
    for _ in range(8):
        nxt = unquote(current)
        if nxt == current:
            break
        current = nxt
    # Browsers and many servers treat a backslash like a slash, so do the same.
    current = current.replace("\\", "/")
    if not current.startswith("/"):
        current = "/" + current
    while "//" in current:
        current = current.replace("//", "/")
    return current


def _normalised_path(url: str) -> str:
    return _decode_path(_parse(url).path or "/")


def _path_has_dot_segments(path: str) -> bool:
    """True if any path segment is '.' or '..' after decoding (including %2e%2e and mixed case)."""
    return any(seg in (".", "..") for seg in path.split("/"))


def _path_allowed(path: str, prefixes: list[str]) -> bool:
    path_l = path.lower()
    for raw in prefixes:
        prefix = raw if str(raw).startswith("/") else "/" + str(raw)
        prefix = prefix.lower()
        if prefix.endswith("/"):
            if path_l.startswith(prefix) or path_l.rstrip("/") + "/" == prefix:
                return True
        elif path_l == prefix or path_l.startswith(prefix + "/"):
            return True
    return False


def _youtube_video_id(url: str) -> str | None:
    parsed = _parse(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    path = _normalised_path(url)
    if host == "youtu.be":
        candidate = path.strip("/").split("/", 1)[0]
        return candidate if _VIDEO_ID_RE.match(candidate) else None
    if "v" in parse_qs(parsed.query):
        candidate = parse_qs(parsed.query)["v"][0]
        return candidate if _VIDEO_ID_RE.match(candidate) else None
    for prefix in ("/shorts/", "/embed/", "/live/", "/v/"):
        if path.lower().startswith(prefix):
            candidate = path[len(prefix) :].split("/", 1)[0]
            return candidate if _VIDEO_ID_RE.match(candidate) else None
    return None


def _youtube_handle(url: str) -> str | None:
    path = _normalised_path(url)
    if path.startswith("/@"):
        return path[2:].split("/", 1)[0]
    return None


def _youtube_channel_id(url: str) -> str | None:
    path = _normalised_path(url)
    low = path.lower()
    if low.startswith("/channel/"):
        return path[len("/channel/") :].split("/", 1)[0]
    return None


def _youtube_allowed(url: str, entry: dict[str, Any]) -> bool:
    handles = {str(h).removeprefix("@").lower() for h in (entry.get("allowed_handles") or [])}
    channel_ids = {str(c) for c in (entry.get("allowed_channel_ids") or [])}
    video_ids = {str(v) for v in (entry.get("allowed_video_ids") or [])}
    handle = _youtube_handle(url)
    if handle and handle.lower() in handles:
        return True
    channel_id = _youtube_channel_id(url)
    if channel_id and channel_id in channel_ids:
        return True
    video_id = _youtube_video_id(url)
    if video_id and video_id in video_ids:
        return True
    return False


def source_scope_error(url: str, entries: tuple[dict[str, Any], ...] | None = None) -> str | None:
    """Return a failure message if the URL is on a registered domain but outside that entry's limits."""
    entry = _matching_entry(url, entries)
    if entry is None:
        return None
    prefixes = entry.get("path_prefixes", entry.get("path_prefix"))
    if prefixes:
        if isinstance(prefixes, str):
            prefixes = [prefixes]
        path = _normalised_path(url)
        if _path_has_dot_segments(path) or not _path_allowed(path, list(prefixes)):
            shown = ", ".join(prefixes)
            return f"source {url} is on {entry['domain']} but outside the allowed path {shown}"
    if entry.get("allowed_handles") or entry.get("allowed_channel_ids") or entry.get("allowed_video_ids"):
        if not _youtube_allowed(url, entry):
            return (
                f"source {url} is on {entry['domain']} but is not from an allowed channel "
                "or a verified video id on that channel"
            )
    return None


def tier_of(url: str, registry: dict[str, str] | None = None) -> str | None:
    """Tier for a URL, or None if its domain is not in the registry or the URL is out of scope.

    The longest matching domain wins. A registered domain with a path or channel limit
    yields no tier when the URL falls outside that limit.
    """
    if source_scope_error(url) is not None:
        return None
    reg = load_registry() if registry is None else registry
    host = host_of(url)
    best: tuple[int, str] | None = None
    for domain, tier in reg.items():
        if host == domain or host.endswith("." + domain):
            if best is None or len(domain) > best[0]:
                best = (len(domain), tier)
    return best[1] if best else None


def source_urls(obj: Any) -> list[str]:
    """Every source_url at any depth (facts, also_sourced, adverse items)."""
    out: list[str] = []
    if isinstance(obj, dict):
        for key, val in obj.items():
            if key == "source_url" and isinstance(val, str) and val:
                out.append(val)
            else:
                out.extend(source_urls(val))
    elif isinstance(obj, list):
        for val in obj:
            out.extend(source_urls(val))
    return out
