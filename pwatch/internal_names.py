"""CHG-PW-054: fail-closed gate for internal names in data and site output.

The committed list holds only SHA-256 hashes. Findings name the location, never the matched name.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

from pwatch.settings import REPO_ROOT

LIST_PATH = REPO_ROOT / "config" / "internal-names-hashes.json"
WORD = re.compile(r"[^\W_]+")
ROLE_CUE = re.compile(
    r"(?i)\b(reviewers?|authors?|relayed\s+by|orchestrat\w*|approved\s+by|requested\s+by|"
    r"reviewed\s+by|checked\s+by)\b|\(\s*grok\s+bot\s*\)"
)
_SEPARATOR = re.compile(r"[\s_-]+")
INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u2060\ufeff]")
INLINE_TAG = re.compile(r"</?(?:a|b|strong|i|em|span|code|small|mark|u|s|sub|sup)\b[^>]*>", re.I)
HEX = re.compile(r"[0-9a-f]{64}")
ESCAPE = re.compile(r"\\(?:u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8})|x([0-9a-fA-F]{2})|([nrtbf]))")


class InternalNamesError(ValueError):
    """The internal-name list or a checked tree is not releasable."""


def normalize(text: str) -> str:
    return INVISIBLE.sub("", unicodedata.normalize("NFKC", text)).casefold()


def _unescape_escape(m: re.Match[str]) -> str:
    code = m.group(1) or m.group(2) or m.group(3)
    if code:
        n = int(code, 16)
        return chr(n) if n <= 0x10FFFF else m.group(0)
    return " "


def decode(text: str) -> str:
    for _ in range(3):
        before = text
        if "&" in text:
            text = html.unescape(text)
        if "%" in text:
            text = unquote(text)
        if "\\" in text:
            text = ESCAPE.sub(_unescape_escape, text)
        if text == before:
            break
    return normalize(text)


@dataclass(frozen=True)
class Rules:
    agents: dict[int, frozenset[str]]
    context: dict[int, frozenset[str]]


def load_rules(path: Path | None = None) -> Rules:
    p = Path(path) if path is not None else LIST_PATH

    def fail() -> InternalNamesError:
        return InternalNamesError("internal-name gate: hashed list is missing, unreadable, empty or invalid")

    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        raise fail() from None
    if not isinstance(doc, dict) or set(doc) != {"version", "algorithm", "agents", "context"}:
        raise fail()
    if type(doc["version"]) is not int or doc["version"] != 1 or doc["algorithm"] != "sha256":
        raise fail()
    groups: list[dict[int, frozenset[str]]] = []
    for key in ("agents", "context"):
        group = doc[key]
        if not isinstance(group, dict):
            raise fail()
        parsed: dict[int, frozenset[str]] = {}
        for n, values in group.items():
            if not isinstance(n, str) or not re.fullmatch(r"[1-5]", n):
                raise fail()
            if not isinstance(values, list) or not values:
                raise fail()
            if any(not isinstance(v, str) or not HEX.fullmatch(v) for v in values):
                raise fail()
            parsed[int(n)] = frozenset(values)
        groups.append(parsed)
    if not groups[0]:
        raise fail()
    return Rules(groups[0], groups[1])


@lru_cache(maxsize=100000)
def _hash_token(c: str) -> str:
    return hashlib.sha256(c.encode("utf-8", "surrogatepass")).hexdigest()


def _matches(text: str, groups: dict[int, frozenset[str]]) -> bool:
    if not groups:
        return False
    words = WORD.findall(text)
    single = groups.get(1)
    if single:
        for c in set(words):
            if _hash_token(c) in single:
                return True
    multi = [n for n in groups if n > 1]
    if multi:
        tokens = list(WORD.finditer(text))
        for n in multi:
            hashes = groups[n]
            for i in range(len(tokens) - n + 1):
                if all(_SEPARATOR.fullmatch(text[tokens[j].end() : tokens[j + 1].start()]) for j in range(i, i + n - 1)):
                    c = " ".join(words[i : i + n])
                    if _hash_token(c) in hashes:
                        return True
    return False


def _agents_hit(text: str, rules: Rules, is_html: bool = False) -> bool:
    decoded = decode(text)
    if _matches(decoded, rules.agents):
        return True
    if is_html and "<" in decoded:
        joined = INLINE_TAG.sub("", decoded)
        if joined != decoded and _matches(joined, rules.agents):
            return True
    raw = normalize(text)
    return raw != decoded and _matches(raw, rules.agents)


_BLOCK_TAG = re.compile(r"</?(?:p|div|li|tr|td|th|h[1-6]|br|footer|header|section|title)\b[^>]*>")
_ANY_TAG = re.compile(r"<[^>]*>")


def _context_hit(text: str, rules: Rules) -> bool:
    if not rules.context:
        return False
    decoded = decode(text)
    if not ROLE_CUE.search(decoded):
        return False
    decoded = _BLOCK_TAG.sub("\n", decoded)
    for line in decoded.splitlines():
        if ROLE_CUE.search(line):
            if _matches(line, rules.context):
                return True
            if "<" in line and (
                _matches(_ANY_TAG.sub(" ", line), rules.context)
                or _matches(INLINE_TAG.sub("", line), rules.context)
            ):
                return True
    return False


def text_has_internal_name(text: str, rules: Rules, *, is_html: bool = False) -> bool:
    return _agents_hit(text, rules, is_html) or _context_hit(text, rules)


def _scan_content(text: str, suffix: str, rules: Rules) -> list[int]:
    is_html = suffix in (".html", ".htm", ".xml", ".svg")
    lines = text.splitlines() or [""]
    found: list[int] = []
    if text_has_internal_name(text, rules, is_html=is_html):
        for i, line in enumerate(lines, 1):
            if text_has_internal_name(line, rules, is_html=is_html):
                found.append(i)
        if not found:
            found.append(1)
    return found


def _rules_key(rules: Rules) -> tuple:
    return tuple(
        tuple(sorted((n, hs) for n, hs in group.items()))
        for group in (rules.agents, rules.context)
    )


_CACHE: dict[tuple, tuple[int, ...]] = {}


def _cached_scan(data: bytes, suffix: str, rules: Rules, rules_key: tuple) -> tuple[int, ...]:
    key = (hashlib.blake2b(data, digest_size=16).digest(), suffix, rules_key)
    result = _CACHE.get(key)
    if result is None:
        result = tuple(_scan_content(data.decode("utf-8"), suffix, rules))
        if len(_CACHE) > 10000:
            _CACHE.clear()
        _CACHE[key] = result
    return result


def _ignored_raw(rel: Path) -> bool:
    """Local fetched source artefacts that Git excludes; tracked provenance is still scanned."""
    parts = rel.parts
    if not parts or parts[0] != "raw":
        return False
    if len(parts) >= 2 and parts[1] == "profile-sources":
        return True
    if rel.name == "tls-errors.jsonl":
        return True
    return rel.suffix.lower() in (".pdf", ".xlsx", ".xls", ".zip", ".csv")


def scan_tree(root: Path, label: str, rules: Rules, *, skip_ignored_raw: bool = False, is_site: bool = False) -> list[str]:
    root = Path(root)
    rules_key = _rules_key(rules)
    fails: list[str] = []
    if root.is_symlink() or not root.exists():
        return [f"{label}: internal-name gate cannot read the required path"]

    def safe_label(rel: str) -> str:
        if text_has_internal_name(rel.replace("_", " "), rules):
            return f"{label}/[redacted path]"
        return f"{label}/{rel}" if rel else label

    def check_file(p: Path, rel: Path) -> None:
        where = safe_label(rel.as_posix())
        if p.is_symlink():
            fails.append(f"{where}: internal-name gate does not allow symbolic links")
            return
        if text_has_internal_name(rel.name.replace("_", " "), rules):
            fails.append(f"{where}: file name contains an internal name")
        try:
            data = p.read_bytes()
            found = _cached_scan(data, p.suffix.lower(), rules, rules_key)
        except (OSError, UnicodeError):
            fails.append(f"{where}: internal-name gate cannot read this file as UTF-8 text")
            return
        for line in found:
            fails.append(f"{where}:{line}: contains an internal name")

    if root.is_file():
        check_file(root, Path(root.name))
        return fails

    def walk_error(exc: OSError) -> None:
        fails.append(f"{label}: internal-name gate cannot read a directory")

    for current, dirs, files in os.walk(root, onerror=walk_error, followlinks=False):
        base = Path(current)
        kept = []
        for d in sorted(dirs):
            p = base / d
            rel = p.relative_to(root)
            if is_site and d == ".git":
                continue
            if skip_ignored_raw and rel.parts[:2] == ("raw", "profile-sources"):
                continue
            where = safe_label(rel.as_posix())
            if p.is_symlink():
                fails.append(f"{where}: internal-name gate does not allow symbolic links")
                continue
            if text_has_internal_name(d.replace("_", " "), rules):
                fails.append(f"{where}: directory name contains an internal name")
            kept.append(d)
        dirs[:] = kept
        for f in sorted(files):
            p = base / f
            rel = p.relative_to(root)
            if skip_ignored_raw and _ignored_raw(rel):
                continue
            check_file(p, rel)
    return fails


def check_data(extra_paths: list[Path] | None = None) -> list[str]:
    try:
        rules = load_rules()
    except InternalNamesError as exc:
        return [str(exc)]
    fails = scan_tree(REPO_ROOT / "data", "data", rules, skip_ignored_raw=True)
    for i, p in enumerate(extra_paths or [], 1):
        fails += scan_tree(Path(p), f"dq input {i}", rules)
    return fails


def check_site_output(out: Path) -> list[str]:
    try:
        rules = load_rules()
    except InternalNamesError as exc:
        return [str(exc)]
    return scan_tree(Path(out), "site", rules, is_site=True)


def require_clean_site(out: Path) -> None:
    fails = check_site_output(out)
    if fails:
        raise InternalNamesError("; ".join(fails))
