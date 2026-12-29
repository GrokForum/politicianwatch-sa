"""Self-listed social and personal-website accounts (CHG-PW-053).

A profile may record accounts that the person lists themselves (LinkedIn, X, Facebook,
personal websites) and public-role facts taken from those accounts. An account is accepted
only when one of three verification tests holds:

- "a": an official source names the person and points to the account. The official source is
  a web page of a municipality, council, party, Parliament, legislature or the IEC
  (evidence_kind "official_page", including a party's per-person profile or "our councillors"
  page), or a post by the official, long-standing social account of the municipality, a party,
  or Parliament or a legislature that names the person and tags, mentions or links the
  person's own handle or page (evidence_kind "official_social_post"). A repost does not count;
- "b": the platform shows an identity- or affiliation-verified mark (X grey government or
  gold organisation-affiliated badge, or a publicly visible LinkedIn verified identity badge),
  and the account's name, role and municipality, ward or party match the profile;
- "c": the account links to an official party, council or legislature profile or people page
  that names the person in their role.

Facts from an accepted account are labelled Reported and marked self_reported. The gate
fails closed: a social claim without an accepted account, a verification test, a retrieved
date and the Reported label fails `pwatch dq` and the site check.

Skip reasons for accounts that were not accepted are kept outside the repository
and are never rendered.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from pwatch.schema import iter_facts
from pwatch.settings import REPO_ROOT as ROOT
from pwatch.sources import host_of, tier_of

SELF_REPORTED_TIER = "self_reported"
VERIFICATION_TESTS = ("a", "b", "c")
PLATFORMS = ("linkedin", "x", "facebook", "instagram", "threads", "tiktok", "youtube", "personal_website")
MATCH_KINDS = ("name", "role", "municipality", "ward", "party")
SOCIAL_FACT_KEYS = ("positions", "career", "education")
SOCIAL_CV_FIELDS = ("position", "career", "education")
PRIVATE_DIR = ROOT / "private"

# Official sources for tests (a) and (c): municipality/council, party, Parliament and
# provincial legislatures, IEC. Matched on the host or a subdomain of it.
OFFICIAL_HOSTS = (
    "gov.za",
    "elections.org.za",
    "parliament.gov.za",
    "da.org.za",
    "dagauteng.org.za",
    "actionsa.org.za",
    "anc1912.org.za",
    "effonline.org",
    "forgood.org.za",
    "vfplus.org.za",
    "aljama.co.za",
    "ifp.org.za",
    "acdp.org.za",
    "pa.org.za",
)

TEST_TEXT = {
    "a": "an official source names the person and points to the account",
    "b": "identity- or affiliation-verified badge, and name, role and municipality, ward or party match",
    "c": "the account links to an official profile or people page that names the person in their role",
}

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+27|\b0)[\s-]?\d{2}[\s-]?\d{3}[\s-]?\d{4}\b")
_ID_RE = re.compile(r"\b\d{13}\b")
_PRIVATE_WORDS_RE = re.compile(
    r"\b(husband|wife|spouse|married|father of|mother of|son of|daughter of|children|home address|cellphone|mobile number)\b",
    re.I,
)


def _https(url: Any) -> bool:
    if not isinstance(url, str) or " " in url:
        return False
    u = urlparse(url)
    return u.scheme == "https" and bool(u.netloc)


def is_official_url(url: Any) -> bool:
    if not _https(url):
        return False
    host = host_of(url)
    return any(host == h or host.endswith("." + h) for h in OFFICIAL_HOSTS)


def is_self_reported_source(url: Any) -> bool:
    return isinstance(url, str) and tier_of(url) == SELF_REPORTED_TIER


# Test (b): only identity- or affiliation-verified marks count. A paid X blue badge does not.
VERIFICATION_BADGES = {
    "x": ("x_grey_government", "x_gold_organisation"),
    "linkedin": ("linkedin_identity_verified",),
}
BADGE_HOSTS = {"x": ("x.com", "twitter.com"), "linkedin": ("linkedin.com",)}
OFFICIAL_PAGE_TYPES = ("profile", "people_page")
HOMEPAGE_SEGMENTS = {"index.html", "index.htm", "index.php", "home", "default.aspx", "default.asp"}


def is_specific_official_page(url: Any) -> bool:
    """Test (c): an official page other than a homepage."""
    if not is_official_url(url):
        return False
    path = unquote(urlparse(url.replace("\\", "/")).path)
    parts = [p.lower() for p in re.split(r"[/\\]+", path) if p and p not in (".", "..")]
    # Language-only homepages such as /en/ or /en-za/index.html are still homepages.
    meaningful = [
        p for p in parts
        if p not in HOMEPAGE_SEGMENTS and not re.fullmatch(r"[a-z]{2}(?:[-_][a-z]{2})?", p)
    ]
    return bool(meaningful)


# Test (a), extended 29 December 2026: official social accounts whose posts can be evidence.
# Only posts published by these accounts count; the account handle is read from the post URL.
EVIDENCE_KINDS = ("official_page", "official_social_post")
OFFICIAL_SOCIAL_ACCOUNTS = {
    "x": (
        "cityofct", "our_da", "westerncapeda", "dagauteng",
        "myanc", "ancwc", "effsouthafrica", "forgoodza", "action4sa", "vfplus",
        "aljama_ah", "ifpsouthafrica", "acdp_sa", "patrioticalliancesa",
        "parliamentofrsa", "wcprovparl", "gpllegislature", "kznlegislature",
    ),
    "facebook": (
        "cityofct", "democraticalliance", "westerncapeda", "myanc", "effsouthafrica",
        "forgoodza", "parliamentofrsa", "westerncapeprovincialparliament",
    ),
    "instagram": (
        "cityofct", "our_da", "forgoodza", "wcprovparl",
    ),
    "linkedin": (
        "cityofct", "democratic-alliance", "city-of-cape-town",
    ),
}
_SOCIAL_HOSTS = {
    "x": ("x.com", "twitter.com"),
    "facebook": ("facebook.com",),
    "instagram": ("instagram.com",),
    "linkedin": ("linkedin.com",),
}


def official_social_post_account(url: Any) -> str | None:
    """Return '<platform>:<account>' if url is a post by a listed official social account, else None.

    Profile pages, home pages and share links are not posts. Reposts cannot be told apart
    from the URL, so the record must also state evidence_is_repost: false.
    """
    if not _https(url):
        return None
    host = host_of(url)
    parts = [unquote(p) for p in urlparse(url).path.split("/") if p]
    low = [p.lower() for p in parts]
    platform = next((k for k, hs in _SOCIAL_HOSTS.items() if any(host == h or host.endswith("." + h) for h in hs)), None)
    if platform is None or not low:
        return None
    account = None
    if platform == "x":
        if len(low) >= 3 and low[1] == "status" and low[2].isdigit() and low[0] not in ("i", "intent", "share"):
            account = low[0]
    elif platform == "facebook":
        if low[0] == "permalink.php" or (len(low) >= 3 and low[1] in ("posts", "videos", "photos") and low[0] not in ("story.php",)):
            account = low[0] if low[0] != "permalink.php" else None
        elif len(low) >= 2 and low[0] == "reel":
            account = None
    elif platform == "instagram":
        if len(low) >= 3 and low[1] in ("p", "reel", "tv"):
            account = low[0]
    elif platform == "linkedin":
        if len(low) >= 2 and low[0] == "posts":
            account = low[1].split("_", 1)[0]
        elif len(low) >= 3 and low[0] == "feed" and low[1] == "update":
            account = None
    if account and account in OFFICIAL_SOCIAL_ACCOUNTS[platform]:
        return f"{platform}:{account}"
    return None


def _social_host(url: Any) -> bool:
    if not _https(url):
        return False
    host = host_of(url)
    return any(host == h or host.endswith("." + h) for hs in _SOCIAL_HOSTS.values() for h in hs)


def _norm_url(url: Any) -> str:
    return str(url or "").strip().rstrip("/")



def _check_test_a(acc: dict[str, Any], loc: str) -> list[str]:
    """Test (a): an official source names the person and points to the account."""
    failures: list[str] = []
    ev = acc.get("evidence_url")
    kind = acc.get("evidence_kind")
    if kind not in EVIDENCE_KINDS:
        failures.append(f"{loc}: test a needs evidence_kind in {EVIDENCE_KINDS}")
        return failures
    if acc.get("evidence_names_person") is not True:
        failures.append(f"{loc}: test a needs evidence_names_person: true (the official source must name the person)")
    if acc.get("evidence_points_to_account") is not True:
        failures.append(f"{loc}: test a needs evidence_points_to_account: true (the official source must link, tag or mention the account)")
    if kind == "official_page":
        if not is_official_url(ev) or _social_host(ev):
            failures.append(f"{loc}: evidence_kind official_page needs evidence_url on an official web page (municipality, council, party, Parliament, legislature or IEC)")
    else:
        if official_social_post_account(ev) is None:
            failures.append(
                f"{loc}: evidence_kind official_social_post needs evidence_url of a post by a listed official social account "
                "of a municipality, party, Parliament or legislature"
            )
        if acc.get("evidence_is_repost") is not False:
            failures.append(f"{loc}: test a official_social_post needs evidence_is_repost: false; a repost does not count")
        if _norm_url(ev).lower() == _norm_url(acc.get("account_url")).lower():
            failures.append(f"{loc}: the evidence post cannot be the person's own account")
    return failures

def check_social_accounts(profile: dict[str, Any], locator: str) -> tuple[list[str], dict[str, dict[str, Any]]]:
    """Validate profile['social_accounts']; return failures and accepted accounts by URL."""
    failures: list[str] = []
    accepted: dict[str, dict[str, Any]] = {}
    accounts = profile.get("social_accounts")
    if accounts is None:
        return failures, accepted
    if not isinstance(accounts, list):
        return [f"{locator}.social_accounts: must be a list"], accepted
    for i, acc in enumerate(accounts):
        loc = f"{locator}.social_accounts[{i}]"
        if not isinstance(acc, dict):
            failures.append(f"{loc}: must be an object")
            continue
        url = acc.get("account_url")
        if not _https(url):
            failures.append(f"{loc}: account_url must be an https URL")
        elif not is_self_reported_source(url):
            failures.append(f"{loc}: account_url {url} is not a registered self_reported source in data/sources.json")
        if acc.get("platform") not in PLATFORMS:
            failures.append(f"{loc}: platform must be one of {PLATFORMS}")
        if not str(acc.get("display_name") or "").strip():
            failures.append(f"{loc}: display_name is required")
        test = acc.get("verification_test")
        if test not in VERIFICATION_TESTS:
            failures.append(f"{loc}: verification_test must be one of {VERIFICATION_TESTS}")
        if not acc.get("retrieved_at"):
            failures.append(f"{loc}: retrieved_at is required")
        matches = acc.get("matched_details")
        kinds = set()
        if not isinstance(matches, list) or not matches:
            failures.append(f"{loc}: matched_details must be a non-empty list")
        else:
            for m in matches:
                if not isinstance(m, dict) or m.get("kind") not in MATCH_KINDS or not str(m.get("detail") or "").strip():
                    failures.append(f"{loc}: each matched detail needs kind in {MATCH_KINDS} and a detail")
                else:
                    kinds.add(m["kind"])
        if "name" not in kinds:
            failures.append(f"{loc}: matched_details must include a name match")
        if test == "b":
            if acc.get("platform_verified") is not True:
                failures.append(f"{loc}: test b needs platform_verified: true")
            platform = acc.get("platform")
            badge = acc.get("verification_badge")
            allowed_badges = VERIFICATION_BADGES.get(platform, ()) if isinstance(platform, str) else ()
            host = host_of(url) if _https(url) else ""
            hosts = BADGE_HOSTS.get(platform, ()) if isinstance(platform, str) else ()
            if badge not in allowed_badges or not any(host == h or host.endswith("." + h) for h in hosts):
                failures.append(
                    f"{loc}: test b needs an X grey government or gold organisation-affiliated badge, "
                    "or a LinkedIn verified identity badge; a paid X blue badge does not count"
                )
            if badge == "linkedin_identity_verified" and acc.get("badge_publicly_visible") is not True:
                failures.append(f"{loc}: test b needs the LinkedIn verified identity badge to be publicly visible")
            if "role" not in kinds or not kinds & {"municipality", "ward", "party"}:
                failures.append(f"{loc}: test b needs name, role and municipality, ward or party matches")
        if test in ("a", "c"):
            ev = acc.get("evidence_url")
            if not str(acc.get("evidence_note") or "").strip():
                failures.append(f"{loc}: test {test} needs evidence_note")
        if test == "c" and not is_official_url(acc.get("evidence_url")):
            failures.append(f"{loc}: test c needs evidence_url on an official source")
        if test == "a":
            failures.extend(_check_test_a(acc, loc))
        if test == "c":
            if not is_specific_official_page(acc.get("evidence_url")):
                failures.append(f"{loc}: test c needs a specific official profile or people page, not a homepage")
            if acc.get("evidence_page_type") not in OFFICIAL_PAGE_TYPES:
                failures.append(f"{loc}: test c needs evidence_page_type profile or people_page")
            if "role" not in kinds:
                failures.append(f"{loc}: test c needs a role match because the official page must name the person in their role")
        key = _norm_url(url)
        if key in accepted:
            failures.append(f"{loc}: duplicate account_url {url}")
        accepted[key] = acc
    return failures, accepted


def _social_facts(profile: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    out = []
    for loc, f in iter_facts(profile):
        if not isinstance(f, dict):
            continue
        if f.get("self_reported") is True or is_self_reported_source(f.get("source_url")):
            out.append((loc, f))
        for j, a in enumerate(f.get("also_sourced") or []):
            if isinstance(a, dict) and is_self_reported_source(a.get("source_url")):
                out.append((f"{loc}.also_sourced[{j}]", a))
    return out


def check_social_profile(profile: dict[str, Any], locator: str = "profile") -> list[str]:
    """Gate for self-listed accounts and the claims taken from them."""
    if not isinstance(profile, dict):
        return []
    failures, accepted = check_social_accounts(profile, locator)
    name = (profile.get("name") or {}).get("value") if isinstance(profile.get("name"), dict) else None
    loc0 = f"{locator}({name})" if name else locator
    failures = [f.replace(locator, loc0, 1) for f in failures]
    social = _social_facts(profile)
    used: set[str] = set()
    for loc, f in social:
        where = f"{loc0}.{loc}"
        if loc.startswith(("court_matters", "scandals")):
            failures.append(f"{where}: a self-reported social source cannot support an adverse item")
            continue
        if ".also_sourced[" in loc:
            failures.append(f"{where}: a self-reported social source cannot be an extra source")
            continue
        base = loc.split("[")[0]
        if base in SOCIAL_FACT_KEYS:
            pass
        elif base == "cv":
            if f.get("field") not in SOCIAL_CV_FIELDS:
                failures.append(f"{where}: self-reported CV items must be position, career or education")
        else:
            failures.append(f"{where}: self-reported social sources are allowed only on positions, career, education and CV items")
            continue
        if f.get("self_reported") is not True:
            failures.append(f"{where}: a claim citing a self_reported source must set self_reported: true")
        if f.get("label") != "Reported":
            failures.append(f"{where}: self-reported claim must be labelled Reported, got {f.get('label')!r}")
        url = f.get("source_url")
        if not _https(url):
            failures.append(f"{where}: self-reported claim needs an https account URL")
        elif not is_self_reported_source(url):
            failures.append(f"{where}: source_url {url} is not a registered self_reported source")
        if not f.get("retrieved_at"):
            failures.append(f"{where}: self-reported claim is missing retrieved_at")
        test = f.get("verification_test")
        if test not in VERIFICATION_TESTS:
            failures.append(f"{where}: self-reported claim needs verification_test in {VERIFICATION_TESTS}")
        acc = accepted.get(_norm_url(url))
        if acc is None:
            failures.append(f"{where}: account {url} is not an accepted account in social_accounts")
        else:
            used.add(_norm_url(url))
            if test in VERIFICATION_TESTS and acc.get("verification_test") != test:
                failures.append(
                    f"{where}: verification_test {test!r} differs from the account record {acc.get('verification_test')!r}"
                )
        value = f.get("value")
        if isinstance(value, str):
            for rx, what in ((_EMAIL_RE, "an email address"), (_PHONE_RE, "a phone number"), (_ID_RE, "an ID-number-like value"), (_PRIVATE_WORDS_RE, "private or family wording")):
                if rx.search(value):
                    failures.append(f"{where}: self-reported value contains {what}; only public-role facts are stored")
    if social:
        im = profile.get("identity_match")
        details = im.get("matched_details") if isinstance(im, dict) else None
        if not isinstance(details, list) or len([d for d in details if str(d).strip()]) < 2:
            failures.append(f"{loc0}: self-reported social claims need identity_match with at least two details")
    for key, acc in accepted.items():
        if key not in used:
            failures.append(f"{loc0}: accepted account {acc.get('account_url')} has no self-reported claim")
    return failures


def load_skip_logs(private_dir: Path = PRIVATE_DIR) -> list[tuple[Path, Any]]:
    out = []
    for p in sorted(Path(private_dir).glob("social-profile-skips-*.json")):
        try:
            out.append((p, json.loads(p.read_text(encoding="utf-8"))))
        except (OSError, ValueError) as exc:
            out.append((p, exc))
    return out


def check_skip_logs(profiles: list[dict[str, Any]], private_dir: Path = PRIVATE_DIR) -> list[str]:
    """Internal skip logs: well formed, every attempted person has an outcome, none accepted-and-skipped."""
    failures: list[str] = []
    by_slug = {p.get("slug"): p for p in profiles if isinstance(p, dict)}
    for path, doc in load_skip_logs(private_dir):
        loc = f"private/{path.name}"
        if isinstance(doc, Exception):
            failures.append(f"{loc}: unreadable ({doc.__class__.__name__})")
            continue
        rows = doc.get("attempts") if isinstance(doc, dict) else None
        if not isinstance(rows, list):
            failures.append(f"{loc}: attempts must be a list")
            continue
        for i, row in enumerate(rows):
            rloc = f"{loc}.attempts[{i}]"
            if not isinstance(row, dict):
                failures.append(f"{rloc}: must be an object")
                continue
            slug = row.get("slug")
            if slug not in by_slug:
                failures.append(f"{rloc}: unknown profile slug {slug!r}")
                continue
            outcome = row.get("outcome")
            if outcome not in ("accepted", "skipped"):
                failures.append(f"{rloc}: outcome must be accepted or skipped")
            if outcome == "skipped" and not str(row.get("skip_reason") or "").strip():
                failures.append(f"{rloc}: skipped attempt needs a skip_reason")
            if outcome == "skipped" and row.get("skip_code") not in SKIP_CODES:
                failures.append(f"{rloc}: skip_code must be one of {tuple(SKIP_CODES)}")
            has_accounts = bool(by_slug[slug].get("social_accounts"))
            if outcome == "accepted" and not has_accounts:
                failures.append(f"{rloc}: accepted but profile {slug} has no social_accounts")
            if outcome == "skipped" and has_accounts:
                failures.append(f"{rloc}: skipped but profile {slug} has social_accounts")
    return failures


SKIP_CODES = (
    "no_account_found",
    "not_verified_no_official_link",
    "different_person",
    "role_mismatch",
    "duplicate_or_ambiguous",
    "not_publicly_readable",
)


SKIP_LOG_NAME = re.compile(
    r"social[-_ ]?profile[-_ ]?skips?|skip(?:ped|s)?[-_ ]?(?:log|logs|record|records|report)|"
    r"(?:^|[/_. -])(?:social|profile|account)[-_ ]?skips?(?:$|[/_. -])",
    re.I,
)
SKIP_LOG_CONTENT = re.compile(
    rb"skip[_-]?reason|skip[_-]?code|not_verified_no_official_link",
    re.I,
)
EXPORT_EXCLUDES = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache", "_site", "dist", "node_modules"}


def _is_skip_log(name: str, data: bytes) -> bool:
    if SKIP_LOG_NAME.search(name):
        return True
    # Source code and tests define these field names; data and documents must not hold them.
    if Path(name).suffix.lower() == ".py":
        return False
    if SKIP_LOG_CONTENT.search(data):
        return True
    if Path(name).suffix.lower() in (".json", ".jsonl") and b"\\u" in data:
        decoded = re.sub(
            rb"\\u([0-9a-fA-F]{4})",
            lambda m: chr(int(m.group(1), 16)).encode("utf-8", "surrogatepass"),
            data,
        )
        return bool(SKIP_LOG_CONTENT.search(decoded))
    return False


def _git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    r = subprocess.run(
        ["git", "-C", str(root), *args],
        input=data,
        capture_output=True,
        check=True,
        timeout=60,
    )
    return r.stdout


def check_tracked_skip_logs(root: Path = ROOT) -> list[str]:
    """Fail if the Git index tracks a skip log, whatever its name or location.

    A source export without Git metadata is scanned as files. Git errors fail closed.
    """
    root = Path(root)
    fails: list[str] = []
    try:
        if (root / ".git").exists():
            entries = []
            for entry in _git(root, "ls-files", "--stage", "-z").split(b"\0"):
                if not entry:
                    continue
                meta, raw_name = entry.split(b"\t", 1)
                mode, oid, _stage = meta.split()
                name = raw_name.decode("utf-8", "surrogateescape")
                entries.append((name, mode, oid))
            blobs = [oid for _, mode, oid in entries if mode != b"160000"]
            batch = _git(root, "cat-file", "--batch", data=b"".join(o + b"\n" for o in blobs)) if blobs else b""
            contents: dict[bytes, bytes] = {}
            pos = 0
            for oid in blobs:
                end = batch.index(b"\n", pos)
                header = batch[pos:end].split()
                size = int(header[2])
                pos = end + 1
                contents[oid] = batch[pos:pos + size]
                pos += size + 1
            for name, mode, oid in entries:
                data = contents.get(oid, b"")
                found = _is_skip_log(name, data)
                # Also catch a tracked file whose working copy was changed into a skip log.
                f = root / name
                if not found and f.is_file() and not f.is_symlink():
                    found = _is_skip_log(name, f.read_bytes())
                if found:
                    fails.append(f"{name}: skip log is tracked in the repository; keep skip logs outside it")
        else:
            for base, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if d not in EXPORT_EXCLUDES]
                for filename in files:
                    f = Path(base) / filename
                    name = f.relative_to(root).as_posix()
                    data = f.read_bytes() if not f.is_symlink() else os.readlink(f).encode()
                    if _is_skip_log(name, data):
                        fails.append(f"{name}: skip log is in the repository export; keep skip logs outside it")
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as exc:
        fails.append(f"skip log repository check could not run ({exc.__class__.__name__})")
    return sorted(set(fails))


def check_site_social(out: Path, profiles: list[tuple[Path, dict[str, Any]]], private_dir: Path = PRIVATE_DIR) -> list[str]:
    """Site check: every rendered self-reported claim shows its marker and verification test,
    and no internal skip log or skip reason appears in the built site."""
    fails: list[str] = []
    for _, p in profiles:
        accounts = p.get("social_accounts") or []
        claims = [(loc, f) for loc, f in _social_facts(p) if ".also_sourced[" not in loc]
        if not accounts and not claims:
            continue
        page = Path(out) / "profiles" / str(p.get("slug")) / "index.html"
        if not page.is_file():
            page = Path(out) / "profiles" / f"{p.get('slug')}.html"
        if not page.is_file():
            fails.append(f"profiles/{p.get('slug')}: page missing for social check")
            continue
        html = page.read_text(encoding="utf-8")
        for loc, f in claims:
            marker = f'data-self-reported="{f.get("verification_test")}"'
            if marker not in html:
                fails.append(f"profiles/{p.get('slug')}: self-reported claim {loc} does not show its self-reported marker and verification test")
        if accounts and 'data-social-accounts="' not in html:
            fails.append(f"profiles/{p.get('slug')}: accepted accounts are not listed on the page")
    for path, _ in load_skip_logs(private_dir):
        if list(Path(out).rglob(path.name)):
            fails.append(f"site output contains internal skip log {path.name}")
    for p in Path(out).rglob("*"):
        if p.is_file() and SKIP_LOG_NAME.search(p.relative_to(Path(out)).as_posix()):
            fails.append(f"site output contains internal skip log {p.name}")
    return fails
