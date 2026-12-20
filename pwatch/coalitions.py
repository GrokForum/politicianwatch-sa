"""CoalitionWatch data and gate (CHG-PW-025).

`data/coalitions/coalitions.json` records, for South Africa's eight metropolitan municipalities, who holds
the four council offices, which parties govern together, the mayoral team where one has been announced, and
a short list of dated events. It records public offices and public roles only.

Every claim carries one of five CoalitionWatch labels (not the six profile labels):

- Proven: direct primary evidence was checked (an official record such as an IEC seat calculation or a City statement).
- Established: at least two independent mainstream outlets agree and no primary record was seen.
- Alleged: asserted by one source, by unnamed sources or by a party, and not independently confirmed.
- Disputed: credible sources conflict. The conflict is written down.
- Not established: not enough evidence, not yet announced or not yet found. Nothing is guessed.

A label may be lower than the evidence supports. It may never be higher. `check_coalitions` is the gate;
`pwatch dq` runs it and exits 2 on any failure.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlparse

from pwatch.geo import COALITION_ID_TO_MDB, METRO_GEO, check_geo_fields, check_geo_ref_lock, load_geo_ref_lock
from pwatch.ror import check_right_of_reply
from pwatch.schema import _source_format_failures, retrieved_at_is_future
from pwatch.settings import COALITIONS_PATH
from pwatch.sources import FAIL_TIERS, load_registry, source_scope_error, tier_of

LABELS = ("Proven", "Established", "Alleged", "Disputed", "Not established")
NOT_ESTABLISHED = "Not established"
METRO_IDS = ("JHB", "TSH", "EKU", "CPT", "ETH", "NMB", "BUF", "MAN")
OFFICES = ("executive_mayor", "deputy_mayor", "speaker", "chief_whip")
EVENT_TYPES = (
    "results",
    "office_election",
    "coalition_agreement",
    "coalition_talks",
    "executive_committee",
    "mayoral_team",
    "postponement",
    "dispute",
    "statement",
    "court",
    "correction",
)
TEAM_STATUSES = ("announced", "partly_announced", "not_announced", "not_recorded")
COALITION_TYPES = ("single_party_majority", "multi_party")
MEMBER_ROLES = ("deputy_mayor", "mmc", "chief_of_staff")

# Keys that may never appear anywhere in the coalition data (public role only).
FORBIDDEN_KEYS = frozenset(
    {
        "id_number", "identity_number", "passport", "address", "home_address", "phone", "telephone", "cell",
        "mobile", "email", "e_mail", "spouse", "wife", "husband", "partner_name", "children", "child", "family",
        "relatives", "health", "medical", "birth_date", "date_of_birth", "dob", "age", "religion",
    }
)
# Words that point to private or family details; scanned in every string value.
FORBIDDEN_WORDS_RE = re.compile(
    r"\b(spouse|husband|wife|married to|children|daughter|home address|id number|identity number|medical|diagnos\w+)\b",
    re.IGNORECASE,
)
BOX_PATH_RE = re.compile(r"(/work[s]pace|/ho[m]e/box|/cursor/stores|agent-d[a]ta)")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Party names (as the profile register writes them) for the two-detail profile link.
PARTY_PROFILE_NAMES = {
    "ActionSA": "ACTIONSA",
    "ANC": "AFRICAN NATIONAL CONGRESS",
    "DA": "DEMOCRATIC ALLIANCE",
    "EFF": "ECONOMIC FREEDOM FIGHTERS",
    "MK": "UMKHONTO WESIZWE PARTY",
    "IFP": "INKATHA FREEDOM PARTY",
}
PROFILE_MATCH_DETAILS = ("surname", "party", "council")


def load_coalitions(path: Path | None = None) -> dict[str, Any]:
    return json.loads((path or COALITIONS_PATH).read_text(encoding="utf-8"))


def _is_obj(x: Any) -> bool:
    return isinstance(x, dict)


def iter_claims(doc: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    """Every labelled claim in the document, with the stable fact id the site renders it under."""
    for ev in doc.get("national_events") or []:
        if _is_obj(ev):
            yield f"national:event:{ev.get('id')}", ev
    for m in doc.get("metros") or []:
        mid = m.get("id")
        council = m.get("council")
        if _is_obj(council):
            yield f"{mid}:seats", council
        coalition = m.get("coalition")
        if _is_obj(coalition):
            yield f"{mid}:coalition", coalition
        for ob in m.get("office_bearers") or []:
            if _is_obj(ob):
                yield f"{mid}:office:{ob.get('office')}", ob
        team = m.get("mayoral_team")
        if _is_obj(team):
            yield f"{mid}:team", team
            for i, mem in enumerate(team.get("members") or []):
                if _is_obj(mem):
                    yield f"{mid}:team:{i}", mem
                    ee = mem.get("education_experience")
                    if _is_obj(ee):
                        yield f"{mid}:team:{i}:education_experience", ee
        for ev in m.get("events") or []:
            if _is_obj(ev):
                yield f"{mid}:event:{ev.get('id')}", ev


def publisher_key(url: str, registry: dict[str, str]) -> str:
    """The registered domain a URL belongs to (longest match), else its host. One outlet is one publisher."""
    host = (urlparse(str(url)).hostname or "").lower().removeprefix("www.")
    best = ""
    for domain in registry:
        if (host == domain or host.endswith("." + domain)) and len(domain) > len(best):
            best = domain
    return best or host


def _sources(obj: dict[str, Any]) -> list[dict[str, Any]]:
    src = obj.get("sources")
    return [s for s in src if _is_obj(s)] if isinstance(src, list) else []


def check_claim(
    obj: dict[str, Any],
    loc: str,
    *,
    registry: dict[str, str],
    now: datetime,
    as_of: date,
) -> list[str]:
    """Label and source rules for one claim."""
    fails: list[str] = []
    label = obj.get("label")
    if label not in LABELS:
        return [f"{loc}: missing or invalid CoalitionWatch label {label!r}; use one of {', '.join(LABELS)}"]
    sources = _sources(obj)
    raw = obj.get("sources")
    if raw is not None and not isinstance(raw, list):
        fails.append(f"{loc}: sources must be a list")
    for i, s in enumerate(sources):
        sl = f"{loc}.sources[{i}]"
        fails += _source_format_failures(s, sl)
        if not s.get("publisher"):
            fails.append(f"{sl}: publisher is required")
        pd = s.get("source_date")
        if isinstance(pd, str) and DATE_RE.match(pd):
            try:
                if date.fromisoformat(pd) > as_of:
                    fails.append(f"{sl}: source_date {pd} is after the document date {as_of}")
            except ValueError:
                pass
        ra = s.get("retrieved_at")
        if isinstance(ra, str) and retrieved_at_is_future(ra, now):
            fails.append(f"{sl}: retrieved_at {ra} is later than the run time")
        url = str(s.get("source_url") or "")
        scope = source_scope_error(url) if url else None
        if scope:
            fails.append(f"{sl}: {scope}")
        tier = tier_of(url, registry) if url else None
        if tier in FAIL_TIERS:
            fails.append(f"{sl}: source {s.get('source_url')} is on a {tier} domain")
    tiers = [tier_of(str(s.get("source_url")), registry) for s in sources]
    strong = {publisher_key(str(s.get("source_url")), registry) for s, t in zip(sources, tiers) if t in ("1", "2")}
    if label == NOT_ESTABLISHED:
        if obj.get("dispute_note"):
            fails.append(f"{loc}: a Not established claim must not carry a dispute_note")
        return fails
    if not sources:
        fails.append(f"{loc}: {label} claim needs at least one dated source (only Not established may have none)")
        return fails
    if label == "Proven" and "1" not in tiers:
        fails.append(f"{loc}: Proven needs at least one tier-1 (official) source")
    if label == "Established" and len(strong) < 2:
        fails.append(f"{loc}: Established needs at least two independent tier-1 or tier-2 publishers; use Alleged for one")
    if label == "Disputed" and not str(obj.get("dispute_note") or "").strip():
        fails.append(f"{loc}: Disputed claim needs a dispute_note that states the conflict")
    if label != "Disputed" and obj.get("dispute_note"):
        fails.append(f"{loc}: dispute_note is only for Disputed claims")
    return fails


def _walk_strings(obj: Any, loc: str) -> Iterator[tuple[str, str, str]]:
    """(location, key, string) for every string and key in the document."""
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
    """No private or family details, contact details, ID numbers, box paths or agent paths anywhere."""
    from pwatch.site import EMAIL_RE, SA_ID_RE, SA_PHONE_RE

    fails: list[str] = []
    for loc, key, text in _walk_strings(doc, "coalitions"):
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
        m = FORBIDDEN_WORDS_RE.search(text)
        if m:
            fails.append(f"{loc}: private or family wording {m.group(0)!r} is not allowed")
        if BOX_PATH_RE.search(text):
            fails.append(f"{loc}: contains a machine path")
    return fails


def check_profile_link(member: dict[str, Any], loc: str, profiles: dict[str, dict[str, Any]] | None) -> list[str]:
    """A profile link needs two matching details: the surname, the party and the council (CHG-PW-002 rule)."""
    slug = member.get("profile_slug")
    if slug is None:
        return []
    fails: list[str] = []
    match = member.get("profile_match")
    if not isinstance(match, list) or len(set(match)) < 2 or not set(match) <= set(PROFILE_MATCH_DETAILS):
        fails.append(f"{loc}: profile_slug needs profile_match listing at least two of {', '.join(PROFILE_MATCH_DETAILS)}")
        return fails
    if profiles is None:
        return fails
    prof = profiles.get(slug)
    if prof is None:
        return [f"{loc}: profile_slug {slug!r} has no active profile"]
    pname = str((prof.get("name") or {}).get("value") or "").upper()
    tokens = set(re.split(r"[\s-]+", pname))
    name = str(member.get("name") or "")
    surname = re.split(r"\s+", name.strip())[-1].upper() if name.strip() else ""
    if "surname" in match and surname not in tokens:
        fails.append(f"{loc}: surname {surname!r} does not appear in the gazetted name {pname!r}")
    if "party" in match:
        want = PARTY_PROFILE_NAMES.get(str(member.get("party")))
        if want != str((prof.get("party") or {}).get("value") or "").upper():
            fails.append(f"{loc}: party {member.get('party')!r} does not match the profile")
    if "council" in match and (prof.get("council") or {}).get("value") != "City of Johannesburg":
        fails.append(f"{loc}: profile council is not City of Johannesburg")
    return fails


def _check_council(council: dict[str, Any], loc: str) -> list[str]:
    fails: list[str] = []
    size, majority = council.get("size"), council.get("majority")
    seats = council.get("seats")
    other = council.get("other_seats")
    if not isinstance(size, int) or size <= 0:
        return [f"{loc}: council size must be a positive integer"]
    if majority != size // 2 + 1:
        fails.append(f"{loc}: majority {majority!r} is not {size // 2 + 1} for a council of {size}")
    if not isinstance(seats, list) or not seats:
        return fails + [f"{loc}: seats must be a non-empty list"]
    total = 0
    seen = set()
    for i, row in enumerate(seats):
        if not _is_obj(row) or not row.get("party") or not isinstance(row.get("seats"), int) or row["seats"] < 0:
            fails.append(f"{loc}.seats[{i}]: needs a party and a non-negative integer seats")
            continue
        if row["party"] in seen:
            fails.append(f"{loc}.seats[{i}]: party {row['party']!r} is listed twice")
        seen.add(row["party"])
        total += row["seats"]
    if not isinstance(other, int) or other < 0:
        fails.append(f"{loc}: other_seats must be a non-negative integer")
    elif total + other != size:
        fails.append(f"{loc}: listed seats {total} + other_seats {other} = {total + other}, not the council size {size}")
    if not SHA256_RE.match(str(council.get("pdf_sha256") or "")):
        fails.append(f"{loc}: pdf_sha256 must be 64 lowercase hex characters")
    if not DATE_RE.match(str(council.get("printed_on") or "")):
        fails.append(f"{loc}: printed_on must be YYYY-MM-DD")
    return fails


def _check_votes(votes: Any, size: int | None, loc: str) -> list[str]:
    if votes is None:
        return []
    if not _is_obj(votes) or not all(isinstance(votes.get(k), int) and votes[k] >= 0 for k in ("for", "against")):
        return [f"{loc}: votes needs integer for and against"]
    if size and votes["for"] + votes["against"] > size:
        return [f"{loc}: votes {votes['for']} + {votes['against']} exceed the council size {size}"]
    return []


def _check_dates(obj: dict[str, Any], keys: tuple[str, ...], loc: str, as_of: date) -> list[str]:
    fails: list[str] = []
    for k in keys:
        v = obj.get(k)
        if v is None:
            continue
        if not isinstance(v, str) or not DATE_RE.match(v):
            fails.append(f"{loc}.{k}: must be YYYY-MM-DD")
            continue
        try:
            if date.fromisoformat(v) > as_of:
                fails.append(f"{loc}.{k}: {v} is after the document date {as_of}")
        except ValueError:
            fails.append(f"{loc}.{k}: not a real date")
    return fails


def _check_events(
    events: list[Any],
    loc: str,
    *,
    registry: dict[str, str],
    as_of: date,
    drafts_root: Path | None,
) -> tuple[list[str], int]:
    """Event rules shared by the per-metro events and the national events. Returns (failures, adverse count)."""
    fails: list[str] = []
    adverse_seen = 0
    seen_ids: set[str] = set()
    for ev in events:
        if not _is_obj(ev):
            fails.append(f"{loc}: every event must be an object")
            continue
        el = f"{loc}.events[{ev.get('id')}]"
        if not ev.get("id") or ev["id"] in seen_ids:
            fails.append(f"{el}: id is required and must be unique")
        seen_ids.add(str(ev.get("id")))
        if ev.get("type") not in EVENT_TYPES:
            fails.append(f"{el}: type must be one of {EVENT_TYPES}")
        if not DATE_RE.match(str(ev.get("date") or "")):
            fails.append(f"{el}: date must be YYYY-MM-DD")
        else:
            fails += _check_dates(ev, ("date",), el, as_of)
        if not str(ev.get("summary") or "").strip():
            fails.append(f"{el}: summary is required")
        if not isinstance(ev.get("adverse"), bool):
            fails.append(f"{el}: adverse must be true or false")
        elif ev["adverse"]:
            adverse_seen += 1
            urls = [str(s.get("source_url")) for s in _sources(ev)]
            tiers = {tier_of(u, registry) for u in urls}
            if not tiers & {"1", "2"}:
                fails.append(f"{el}: an adverse event cannot rest on tier-3, party or unregistered sources alone")
            fails += check_right_of_reply(ev.get("right_of_reply"), drafts_root=drafts_root, as_of=as_of, locator=f"{el}.right_of_reply")
        elif ev.get("right_of_reply") is not None:
            fails.append(f"{el}: right_of_reply is only for adverse events")
    return fails, adverse_seen


def _check_last_changed(
    lc: Any,
    events: list[Any],
    offices: Any,
    team: Any,
    loc: str,
    as_of: date,
) -> list[str]:
    """last_changed names the date and the event of the latest change to offices, arrangement, seats or team (CHG-PW-033)."""
    ll = f"{loc}.last_changed"
    if not _is_obj(lc):
        return [f"{ll}: is required (date, event_id, summary)"]
    fails: list[str] = []
    if not str(lc.get("summary") or "").strip():
        fails.append(f"{ll}: summary is required")
    raw = str(lc.get("date") or "")
    if not DATE_RE.match(raw):
        return fails + [f"{ll}: date must be YYYY-MM-DD"]
    fails += _check_dates(lc, ("date",), ll, as_of)
    ev = next((e for e in events if _is_obj(e) and e.get("id") == lc.get("event_id")), None)
    if ev is None:
        fails.append(f"{ll}: event_id {lc.get('event_id')!r} is not one of this metro's events")
    elif ev.get("date") != raw:
        fails.append(f"{ll}: date {raw} does not match the date of event {lc.get('event_id')} ({ev.get('date')})")
    dated: list[str] = []
    if isinstance(offices, list):
        dated += [str(o.get("elected_on")) for o in offices if _is_obj(o) and o.get("elected_on")]
    if _is_obj(team):
        dated += [str(team.get("announced_on"))] if team.get("announced_on") else []
        dated += [str(x.get("announced_on")) for x in team.get("members") or [] if _is_obj(x) and x.get("announced_on")]
    later = sorted(x for x in dated if DATE_RE.match(x) and x > raw)
    if later:
        fails.append(f"{ll}: date {raw} is earlier than a recorded office or team date ({later[-1]})")
    return fails


def check_coalitions(
    doc: Any,
    *,
    as_of: date | None = None,
    now: datetime | None = None,
    profiles: dict[str, dict[str, Any]] | None = None,
    drafts_root: Path | None = None,
    registry: dict[str, str] | None = None,
) -> list[str]:
    """Return DQ failures for the coalition document. Empty means pass."""
    if not isinstance(doc, dict):
        return ["coalitions: document must be an object"]
    now = now or datetime.now(timezone.utc)
    registry = load_registry() if registry is None else registry
    fails: list[str] = []
    try:
        doc_date = date.fromisoformat(str(doc.get("as_of")))
    except ValueError:
        return ["coalitions: as_of must be YYYY-MM-DD"]
    as_of = as_of or doc_date
    if doc_date > as_of:
        fails.append(f"coalitions: as_of {doc_date} is after the run date {as_of}")
    if doc.get("labels") != list(LABELS):
        fails.append(f"coalitions: labels must be exactly {list(LABELS)}")
    metros = doc.get("metros")
    if not isinstance(metros, list):
        return fails + ["coalitions: metros must be a list"]
    ids = [m.get("id") if _is_obj(m) else None for m in metros]
    if ids != list(METRO_IDS):
        fails.append(f"coalitions: metros must be exactly {list(METRO_IDS)} in that order, got {ids}")
    fails += check_public_role_only(doc)
    geo_lock_fails = check_geo_ref_lock()
    fails += geo_lock_fails
    locked_vintage = None if geo_lock_fails else str(load_geo_ref_lock().get("mdb_vintage"))
    adverse_seen = 0
    for m in metros:
        if not _is_obj(m):
            continue
        mid = m.get("id")
        loc = f"coalitions.{mid}"
        for k in ("name", "province"):
            if not m.get(k):
                fails.append(f"{loc}: {k} is required")
        expected_mdb = COALITION_ID_TO_MDB.get(str(mid))
        expected_prov = METRO_GEO[expected_mdb]["province_code"] if expected_mdb in METRO_GEO else None
        fails += check_geo_fields(
            m,
            locator=loc,
            require_municipal=True,
            expected_mdb_code=expected_mdb,
            expected_province_code=expected_prov,
            locked_vintage=locked_vintage,
        )
        council = m.get("council")
        size = None
        if not _is_obj(council):
            fails.append(f"{loc}: council is required")
        else:
            size = council.get("size") if isinstance(council.get("size"), int) else None
            fails += _check_council(council, f"{loc}.council")
            if "1" not in [tier_of(str(s.get("source_url")), registry) for s in _sources(council)]:
                fails.append(f"{loc}.council: seats need a tier-1 (IEC) source")
        coalition = m.get("coalition")
        if not _is_obj(coalition):
            fails.append(f"{loc}: coalition is required")
        else:
            if coalition.get("type") not in COALITION_TYPES:
                fails.append(f"{loc}.coalition: type must be one of {COALITION_TYPES}")
            if not isinstance(coalition.get("partners"), list):
                fails.append(f"{loc}.coalition: partners must be a list")
        offices = m.get("office_bearers")
        if not isinstance(offices, list) or [o.get("office") if _is_obj(o) else None for o in offices] != list(OFFICES):
            fails.append(f"{loc}: office_bearers must list exactly {list(OFFICES)} in that order (use Not established for an unfilled one)")
        else:
            for o in offices:
                ol = f"{loc}.office_bearers[{o['office']}]"
                fails += _check_dates(o, ("elected_on",), ol, as_of)
                fails += _check_votes(o.get("votes"), size, f"{ol}.votes")
                if o.get("label") == NOT_ESTABLISHED:
                    if o.get("name") is not None:
                        fails.append(f"{ol}: a Not established office must have a null name (nothing is guessed)")
                else:
                    if not str(o.get("name") or "").strip():
                        fails.append(f"{ol}: {o.get('label')} office needs a name")
                    if not o.get("party"):
                        fails.append(f"{ol}: party is required")
        team = m.get("mayoral_team")
        if not _is_obj(team):
            fails.append(f"{loc}: mayoral_team is required")
        else:
            tl = f"{loc}.mayoral_team"
            if team.get("status") not in TEAM_STATUSES:
                fails.append(f"{tl}: status must be one of {TEAM_STATUSES}")
            members = team.get("members")
            if not isinstance(members, list):
                fails.append(f"{tl}: members must be a list")
                members = []
            if team.get("status") in ("not_announced", "not_recorded") and members:
                fails.append(f"{tl}: members must be empty while the team is {team.get('status')}")
            if team.get("status") in ("not_announced", "not_recorded") and team.get("label") != NOT_ESTABLISHED:
                fails.append(f"{tl}: a team that is {team.get('status')} must be labelled Not established")
            for i, mem in enumerate(members):
                if not _is_obj(mem):
                    fails.append(f"{tl}.members[{i}]: must be an object")
                    continue
                ml = f"{tl}.members[{i}]"
                if mem.get("role") not in MEMBER_ROLES:
                    fails.append(f"{ml}: role must be one of {MEMBER_ROLES}")
                if not mem.get("portfolio"):
                    fails.append(f"{ml}: portfolio is required")
                fails += _check_dates(mem, ("announced_on",), ml, as_of)
                if mem.get("label") == NOT_ESTABLISHED:
                    if mem.get("name") is not None:
                        fails.append(f"{ml}: a Not established portfolio must have a null name (nothing is guessed)")
                else:
                    if not str(mem.get("name") or "").strip() or not mem.get("party"):
                        fails.append(f"{ml}: {mem.get('label')} member needs a name and a party")
                fails += check_profile_link(mem, ml, profiles)
                ee = mem.get("education_experience")
                if not _is_obj(ee):
                    fails.append(f"{ml}: education_experience is required (use Not established when nothing was checked)")
                elif not str(ee.get("summary") or "").strip():
                    fails.append(f"{ml}.education_experience: summary is required")
        events = m.get("events")
        if not isinstance(events, list):
            fails.append(f"{loc}: events must be a list")
            events = []
        ev_fails, ev_adverse = _check_events(events, loc, registry=registry, as_of=as_of, drafts_root=drafts_root)
        fails += ev_fails
        adverse_seen += ev_adverse
        fails += _check_last_changed(m.get("last_changed"), events, offices, team, loc, as_of)
    national = doc.get("national_events", [])
    if not isinstance(national, list):
        fails.append("coalitions.national_events: must be a list")
    else:
        ev_fails, ev_adverse = _check_events(national, "coalitions.national", registry=registry, as_of=as_of, drafts_root=drafts_root)
        fails += ev_fails
        adverse_seen += ev_adverse
    for fid, obj in iter_claims(doc):
        fails += check_claim(obj, f"coalitions.{fid}", registry=registry, now=now, as_of=as_of)
    return fails


def coalition_warnings(doc: dict[str, Any], registry: dict[str, str] | None = None) -> list[str]:
    """Warnings (not failures): source domains that are not in the registry."""
    registry = load_registry() if registry is None else registry
    out = []
    for fid, obj in iter_claims(doc):
        for s in _sources(obj):
            url = str(s.get("source_url") or "")
            if not url:
                continue
            if source_scope_error(url) is not None:
                continue
            if tier_of(url, registry) is None:
                out.append(f"coalitions.{fid}: source domain not in data/sources.json: {s.get('source_url')}")
    return sorted(set(out))


def summary(doc: dict[str, Any]) -> dict[str, int]:
    claims = list(iter_claims(doc))
    return {
        "metros": len(doc.get("metros") or []),
        "claims": len(claims),
        "adverse": sum(1 for _, o in claims if o.get("adverse") is True),
    }
