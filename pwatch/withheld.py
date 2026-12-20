"""Withheld (POPIA) fact validation and leak checks (CHG-PW-011, CHG-PW-046).

Under watch-site privacy rule 8 (CHG-PW-046, Option A), a fact whose only source
carries private personal details is labelled Withheld (POPIA), keeps value: null,
and stores source_url, source_date, retrieved_at and outlet on the public profile
so builds need no private sidecar. The rendered source link keeps the href and
masks visible link text to "outlet, date".

When private/withheld-sources.json is present, its entries (including private
source titles) are checked for format, consistency with Withheld facts, and
absence of title leaks. The private directory is never rendered or copied into a
site build.
"""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from pwatch.schema import iter_adverse_items, iter_facts
from pwatch.settings import WITHHELD_LABEL, WITHHELD_REGISTER_REQUIRED, WITHHELD_SOURCES_PATH

logger = logging.getLogger("pwatch.withheld")

# Non-ASCII dashes/hyphens folded to ASCII hyphen (some already collapse under NFKC).
_HYPHEN_FOLD = dict.fromkeys(
    map(ord, "‐‑‒–—―−⁃﹘﹣－"),
    "-",
)

REQUIRED_KEYS = ("slug", "fact", "source_url", "source_date", "title")
OUTLET_MAX_LEN = 60

_DOMAIN_RE = re.compile(r"^[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
_SA_PHONE_RE = re.compile(r"(?<!\d)(?:\+27|0)[1-8]\d(?:[ -]?\d){7}(?!\d)")
_SA_ID_RE = re.compile(r"(?<!\d)\d{13}(?!\d)")


def validate_outlet(outlet: Any, locator: str = "outlet") -> list[str]:
    """Validate a masked-link outlet name: non-empty, short, no URL, no email, no phone/ID."""
    if not isinstance(outlet, str) or not outlet.strip():
        return [f"{locator}: missing or empty outlet"]
    failures: list[str] = []
    if outlet != outlet.strip() or any(ch in outlet for ch in ("\r", "\n", "\t")):
        failures.append(f"{locator}: outlet must not have leading/trailing whitespace or line breaks")
    text = outlet.strip()
    if len(text) > OUTLET_MAX_LEN:
        failures.append(f"{locator}: outlet must be at most {OUTLET_MAX_LEN} characters, got {len(text)}")
    lower = text.casefold()
    if "://" in lower or lower.startswith("www.") or "/" in text or _DOMAIN_RE.match(text):
        failures.append(f"{locator}: outlet must be an outlet name, not a URL or domain")
    if "@" in text:
        failures.append(f"{locator}: outlet must not contain an e-mail address")
    if _SA_PHONE_RE.search(text) or _SA_ID_RE.search(text):
        failures.append(f"{locator}: outlet must not contain personal details")
    return failures


def register_path(path: Path | None = None) -> Path:
    return path or WITHHELD_SOURCES_PATH


def load_withheld_sources(path: Path | None = None) -> list[dict[str, Any]]:
    """Load entries from the private file. Missing file or a non-list payload yields an empty list."""
    p = register_path(path)
    if not p.is_file():
        return []
    raw = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return [e for e in raw if isinstance(e, dict)]
    if isinstance(raw, dict) and isinstance(raw.get("entries"), list):
        return [e for e in raw["entries"] if isinstance(e, dict)]
    return []


def entries_for(slug: str, fact: str, entries: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    rows = entries if entries is not None else load_withheld_sources()
    return [e for e in rows if e.get("slug") == slug and e.get("fact") == fact]


def _decode_text(text: str) -> str:
    """html.unescape, then urllib.parse.unquote until the value is stable."""
    s = unescape(text or "")
    while True:
        nxt = unquote(s)
        if nxt == s:
            return nxt
        s = nxt


def normalize_url(text: str) -> str:
    """Casefold, decode, then strip scheme, a leading www. and a trailing slash."""
    s = _decode_text(text).casefold().strip()
    for prefix in ("https://", "http://"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
            break
    if s.startswith("www."):
        s = s[4:]
    return s.rstrip("/")


class _HTMLText(HTMLParser):
    """Collect visible text, so a title split across tags still matches."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in {"br", "p", "div", "li", "tr", "h1", "h2", "h3", "td", "th"}:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"p", "div", "li", "tr", "h1", "h2", "h3", "td", "th"}:
            self.parts.append(" ")


def _strip_html(text: str) -> str:
    try:
        parser = _HTMLText()
        parser.feed(text or "")
        parser.close()
        return "".join(parser.parts)
    except Exception:
        logger.debug("HTML title parse failed; falling back to a tag strip", exc_info=True)
        return re.sub(r"<[^>]+>", " ", text or "")


def normalize_title(text: str) -> str:
    """Casefold, strip tags, NFKC, fold hyphens, unescape, and collapse whitespace.

    Hyphens (including non-ASCII dashes folded to ASCII hyphen) count as spaces, so
    matching is whitespace-normalised rather than a raw substring of the original.
    """
    s = _strip_html(text or "")
    s = unicodedata.normalize("NFKC", s)
    s = s.translate(_HYPHEN_FOLD)
    s = unescape(s).casefold()
    s = s.replace("-", " ")
    return " ".join(s.split())


# Punctuation ends a phrase. A register title must match a whole phrase, not a
# run of words inside a longer clause (for example "The Citizen" must not match
# "a 2019 The Citizen interview").
_PHRASE_BREAKS = re.compile("[" + re.escape(".!?;:()[]{},") + "'\"“”‘’«»]+")


def title_phrases(text: str) -> list[str]:
    """Normalise text and split it into punctuation-bounded phrases."""
    s = _strip_html(text or "")
    s = unicodedata.normalize("NFKC", s)
    s = s.translate(_HYPHEN_FOLD)
    s = unescape(s).casefold().replace("-", " ")
    out: list[str] = []
    for part in _PHRASE_BREAKS.split(s):
        phrase = " ".join(part.split())
        if phrase:
            out.append(phrase)
    return out


def title_is_leaked(needle: str, haystack: str) -> bool:
    """True if the already-normalised register title equals a phrase in haystack."""
    if not needle:
        return False
    return needle in title_phrases(haystack)


def _profile_has_withheld(profile: dict[str, Any]) -> bool:
    return any(isinstance(f, dict) and f.get("label") == WITHHELD_LABEL for _, f in iter_facts(profile))


def _check_withheld_source_fields(src: dict[str, Any], locator: str) -> list[str]:
    """Validate source_url, source_date and outlet on a Withheld fact or also_sourced item."""
    failures: list[str] = []
    url = str(src.get("source_url") or "")
    parsed = urlparse(url)
    if not url or parsed.scheme not in ("http", "https") or not parsed.netloc or " " in url:
        failures.append(f"{locator}: {WITHHELD_LABEL} source_url must be a valid http(s) URL")
    raw_date = str(src.get("source_date") or "")
    try:
        if len(raw_date) != 10:
            raise ValueError
        date.fromisoformat(raw_date)
    except ValueError:
        failures.append(f"{locator}: {WITHHELD_LABEL} source_date must be YYYY-MM-DD, got {raw_date!r}")
    failures.extend(validate_outlet(src.get("outlet"), locator))
    return failures


def check_withheld_facts(
    profile: dict[str, Any],
    locator: str,
    entries: list[dict[str, Any]] | None = None,
    *,
    path: Path | None = None,
) -> list[str]:
    """Validate Withheld (POPIA) facts under Option A (CHG-PW-046).

    Each Withheld fact must have value: null, must not be adverse, and must carry a valid
    http(s) source_url, YYYY-MM-DD source_date and validated outlet (plus the same on any
    also_sourced items). Builds work without the private sidecar; when the private register
    is present (or entries are passed), each Withheld fact must also match a register entry
    and no outlet may repeat a private register title.
    """
    if not isinstance(profile, dict):
        return []
    reg = register_path(path)
    has_register = entries is not None or reg.is_file()
    rows = entries if entries is not None else (load_withheld_sources(reg) if reg.is_file() else [])
    slug = str(profile.get("slug") or "")
    failures: list[str] = []
    if _profile_has_withheld(profile) and entries is None and reg.is_file() and not rows:
        failures.append(
            f"{locator}: {WITHHELD_LABEL} fact(s) present but the private withheld-sources file is empty"
        )
    adverse = {k for k, _ in iter_adverse_items(profile)}
    for key, fact in iter_facts(profile):
        if not isinstance(fact, dict) or fact.get("label") != WITHHELD_LABEL:
            continue
        where = f"{locator}.{key}"
        if key in adverse:
            failures.append(f"{where}: {WITHHELD_LABEL} is not allowed on an adverse item")
        if fact.get("value") is not None:
            failures.append(f"{where}: {WITHHELD_LABEL} fact must have a null value")
        failures.extend(_check_withheld_source_fields(fact, where))
        fact_urls: list[tuple[str, str]] = []
        if fact.get("source_url"):
            fact_urls.append((where, normalize_url(str(fact.get("source_url") or ""))))
        extra = fact.get("also_sourced")
        if extra is not None:
            if not isinstance(extra, list):
                failures.append(f"{where}.also_sourced: must be a list")
            else:
                for i, src in enumerate(extra):
                    sub = f"{where}.also_sourced[{i}]"
                    if not isinstance(src, dict):
                        failures.append(f"{sub}: must be an object")
                        continue
                    failures.extend(_check_withheld_source_fields(src, sub))
                    if src.get("source_url"):
                        fact_urls.append((sub, normalize_url(str(src.get("source_url") or ""))))
        if has_register:
            matched = entries_for(slug, key, rows) if slug else []
            if not matched:
                failures.append(
                    f"{where}: {WITHHELD_LABEL} fact has no matching entry in the private withheld-sources file"
                )
            else:
                reg_urls = {normalize_url(str(e.get("source_url") or "")) for e in matched}
                reg_titles = {normalize_title(str(e.get("title") or "")) for e in matched} - {""}
                for src_loc, norm_u in fact_urls:
                    if norm_u and norm_u not in reg_urls:
                        failures.append(
                            f"{src_loc}: Withheld source URL is not in the private withheld-sources register for {slug!r}.{key}"
                        )
                outlets_to_check: list[tuple[str, Any]] = [(where, fact.get("outlet"))]
                if isinstance(extra, list):
                    for i, src in enumerate(extra):
                        if isinstance(src, dict):
                            outlets_to_check.append((f"{where}.also_sourced[{i}]", src.get("outlet")))
                for o_loc, raw_outlet in outlets_to_check:
                    if isinstance(raw_outlet, str) and normalize_title(raw_outlet) in reg_titles:
                        failures.append(f"{o_loc}: outlet must not repeat a withheld-source title")
    if has_register and slug:
        withheld_keys = {k for k, f in iter_facts(profile) if isinstance(f, dict) and f.get("label") == WITHHELD_LABEL}
        for e in rows:
            if e.get("slug") != slug:
                continue
            fact_key = e.get("fact")
            if fact_key not in withheld_keys:
                failures.append(
                    f"{locator}: private withheld-sources entry for {slug!r} fact {fact_key!r} "
                    f"does not match a {WITHHELD_LABEL} fact"
                )
    return failures


def check_withheld_entry_format(entries: list[dict[str, Any]] | None = None) -> list[str]:
    """Format checks on the private file (URL, date, required keys, optional outlet)."""
    rows = entries if entries is not None else load_withheld_sources()
    failures: list[str] = []
    for i, e in enumerate(rows):
        loc = f"withheld-sources[{i}]"
        for key in REQUIRED_KEYS:
            if not str(e.get(key) or "").strip():
                failures.append(f"{loc}: missing {key}")
        url = str(e.get("source_url") or "")
        parsed = urlparse(url)
        if url and (parsed.scheme not in ("http", "https") or not parsed.netloc or " " in url):
            failures.append(f"{loc}: source_url is not a valid http(s) URL")
        raw_date = str(e.get("source_date") or "")
        if raw_date:
            try:
                if len(raw_date) != 10:
                    raise ValueError
                date.fromisoformat(raw_date)
            except ValueError:
                failures.append(f"{loc}: source_date must be YYYY-MM-DD, got {raw_date!r}")
        if "outlet" in e and e.get("outlet") is not None:
            failures.extend(validate_outlet(e.get("outlet"), loc))
    return failures


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        try:
            return path.read_bytes().decode("utf-8", "replace")
        except OSError:
            return None


def _iter_tree_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    return [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]


def _extract_profile_docs(profiles: list[Any] | None) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    for item in profiles or []:
        if isinstance(item, tuple) and len(item) >= 2 and isinstance(item[1], dict):
            docs.append(item[1])
        elif isinstance(item, dict):
            docs.append(item)
    return docs


def check_withheld_register_for_profiles(
    profiles: list[Any] | None,
    *,
    path: Path | None = None,
    require_register: bool | None = None,
) -> list[str]:
    """Validate Withheld (POPIA) facts on profiles (and register consistency when present).

    Under Option A (CHG-PW-046), builds succeed without private/withheld-sources.json as long
    as each Withheld fact carries valid public fields (source_url, source_date, outlet, null
    value, non-adverse). When the private register is present, entries are also checked for
    consistency.
    """
    if require_register is None:
        require_register = WITHHELD_REGISTER_REQUIRED
    if not require_register or not profiles:
        return []
    docs = _extract_profile_docs(profiles)
    if not any(_profile_has_withheld(p) for p in docs):
        return []
    failures: list[str] = []
    for profile in docs:
        slug = str(profile.get("slug") or "profile")
        failures.extend(check_withheld_facts(profile, slug, path=path))
    return failures


class _WithheldAttrScan(HTMLParser):
    """Find withheld-source URLs in HTML attributes or comments outside their masked Withheld claim."""

    def __init__(
        self,
        rel: str,
        url_needles: list[str],
        allowed_hrefs: set[tuple[str, str, str]],
    ) -> None:
        super().__init__(convert_charrefs=True)
        self.rel = rel
        self.url_needles = url_needles
        self.allowed_hrefs = allowed_hrefs
        self._stack: list[tuple[str, tuple[str, str] | None]] = []
        self._claims: list[tuple[str, str]] = []
        self.failures: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        classes = attr_map.get("class", "").split()
        claim_rec: tuple[str, str] | None = None
        if "claim" in classes:
            claim_rec = (attr_map.get("data-fact", ""), attr_map.get("data-label", ""))
            self._claims.append(claim_rec)
        if tag not in ("br", "meta", "link", "img", "input", "hr"):
            self._stack.append((tag, claim_rec))

        cur_claim = self._claims[-1] if self._claims else None
        for k, raw_v in attrs:
            if not raw_v:
                continue
            v_norm = _decode_text(raw_v).casefold()
            for needle in self.url_needles:
                if needle not in v_norm:
                    continue
                is_masked_withheld_href = (
                    tag == "a"
                    and k.lower() == "href"
                    and "src-link" in classes
                    and cur_claim is not None
                    and cur_claim[1] == WITHHELD_LABEL
                    and normalize_url(raw_v) == needle
                    and (self.rel, cur_claim[0], needle) in self.allowed_hrefs
                )
                if not is_masked_withheld_href:
                    self.failures.append(
                        f"{self.rel}: built output contains a withheld-source URL outside its masked Withheld claim"
                    )
                    return

    def handle_endtag(self, tag: str) -> None:
        while self._stack:
            t, claim_rec = self._stack.pop()
            if claim_rec is not None and self._claims and self._claims[-1] == claim_rec:
                self._claims.pop()
            if t == tag:
                break

    def handle_comment(self, data: str) -> None:
        c_norm = _decode_text(data).casefold()
        for needle in self.url_needles:
            if needle in c_norm:
                self.failures.append(f"{self.rel}: built output contains a withheld-source URL in an HTML comment")
                return


def check_tree_for_withheld_urls(
    root: Path,
    entries: list[dict[str, Any]] | None = None,
    *,
    path: Path | None = None,
    profiles: list[Any] | None = None,
) -> list[str]:
    """Fail if a withheld-source URL or title leaks under root (CHG-PW-046).

    A withheld-source URL is allowed ONLY as the href of <a class="src-link"> inside its own
    Withheld (POPIA) claim on its own profile page (profiles/<slug>/index.html). It still fails
    if the URL appears in visible text anywhere, in an HTML comment, on any other page or claim,
    or if a register title appears anywhere.
    """
    if not root.exists():
        return []
    reg = register_path(path)
    rows = list(entries) if entries is not None else load_withheld_sources(reg)

    allowed_hrefs: set[tuple[str, str, str]] = set()
    url_set: set[str] = set()
    title_set: set[str] = set()

    for e in rows:
        nu = normalize_url(str(e.get("source_url") or ""))
        if nu:
            url_set.add(nu)
            slug = str(e.get("slug") or "")
            fact_key = str(e.get("fact") or "")
            if slug and fact_key:
                allowed_hrefs.add((f"profiles/{slug}/index.html", fact_key, nu))
        nt = normalize_title(str(e.get("title") or ""))
        if nt:
            title_set.add(nt)

    for doc in _extract_profile_docs(profiles):
        slug = str(doc.get("slug") or "")
        for key, f in iter_facts(doc):
            if not isinstance(f, dict) or f.get("label") != WITHHELD_LABEL:
                continue
            urls = [f.get("source_url")] + [
                a.get("source_url") for a in (f.get("also_sourced") or []) if isinstance(a, dict)
            ]
            for u in urls:
                nu = normalize_url(str(u or ""))
                if nu:
                    url_set.add(nu)
                    if slug:
                        allowed_hrefs.add((f"profiles/{slug}/index.html", key, nu))

    url_needles = sorted(url_set, key=len, reverse=True)
    title_needles = sorted(title_set, key=len, reverse=True)
    if not url_needles and not title_needles:
        return []

    files = _iter_tree_files(root)
    failures: list[str] = []

    for fp in files:
        text = _read_text(fp)
        if text is None:
            continue
        rel = fp.name if root.is_file() else str(fp.relative_to(root))
        is_html = fp.suffix.lower() in {".html", ".htm"}

        if is_html:
            # 1. Visible text must never contain a withheld-source URL.
            url_haystack = _decode_text(_strip_html(text)).casefold()
            for needle in url_needles:
                if needle in url_haystack:
                    failures.append(f"{rel}: built output contains a withheld-source URL")
                    break
            # 2. Attributes and comments: URL allowed only on href of its own masked Withheld claim.
            if url_needles:
                scanner = _WithheldAttrScan(rel, url_needles, allowed_hrefs)
                scanner.feed(text)
                scanner.close()
                failures.extend(scanner.failures)
        else:
            raw_haystack = _decode_text(text).casefold()
            for needle in url_needles:
                if needle in raw_haystack:
                    failures.append(f"{rel}: built output contains a withheld-source URL")
                    break

        for needle in title_needles:
            if title_is_leaked(needle, text):
                failures.append(f"{rel}: built output contains a withheld-source title")
                break
    return failures
