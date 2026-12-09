"""CoalitionWatch council scorecard data and gate (CHG-PW-039).

`data/coalitions/scorecard.json` holds, for the eight metros:

- a check of one claim about the DA (top three in seats, above 30% of the votes, no executive mayor),
  built from the IEC seat calculations (Proven) and the executive mayors recorded in `coalitions.json`;
- the legal upper limits on councillor pay from the Government Gazette (upper limit, not actual pay);
- a small set of delivery measures (Auditor-General outcome, unauthorised, irregular and fruitless and
  wasteful expenditure balances, council activity logged by CoalitionWatch, 100-day plans);
- the rule on declaring councillors' financial interests and whether each metro publishes a register.

It uses the five CoalitionWatch labels and the same source rules as `coalitions.json`. It never records an
individual councillor's declared interests or any private detail. `check_scorecard` is the gate; `pwatch dq`
runs it and exits 2 on any failure.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from pwatch.coalitions import (
    LABELS,
    METRO_IDS,
    NOT_ESTABLISHED,
    SHA256_RE,
    check_claim,
    check_public_role_only,
    load_coalitions,
)
from pwatch.settings import SCORECARD_PATH
from pwatch.sources import load_registry, tier_of

ELECTION_DATE = date(2026, 11, 4)
OVER_SHARE_PCT = 30.0
PAY_CAVEAT = "Upper limit, not actual pay."
PAY_ROLES = (
    "executive_mayor",
    "speaker_or_deputy_executive_mayor",
    "chief_whip_or_mmc",
    "oversight_committee_chairperson",
    "ordinary_councillor",
)
AUDIT_OUTCOMES = (
    "Unqualified with no findings",
    "Unqualified with findings",
    "Qualified",
    "Adverse",
    "Disclaimed",
    "Outstanding",
)
AUDIT_MOVEMENTS = ("Improved", "Unchanged", "Regressed", "New")
PLAN_STATUSES = ("published", "announced", "promised", "not_found")
REGISTER_STATUSES = ("published", "not_published", "Unknown")
REGISTER_KEYS = frozenset({"status", "url", "label", "sources", "note"})
CLAIM_PARTS = ("top_three", "over_30_percent", "no_da_mayor")
# Strength order for "a label may be lower than the evidence, never higher".
_RANK = {"Proven": 4, "Established": 3, "Alleged": 2, "Disputed": 2, NOT_ESTABLISHED: 1}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def load_scorecard(path: Path | None = None) -> dict[str, Any]:
    return json.loads((path or SCORECARD_PATH).read_text(encoding="utf-8"))


def _weakest(labels: list[str]) -> str:
    return min(labels, key=lambda x: _RANK.get(x, 0))


def _is_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _claim(obj: Any, loc: str, **kw: Any) -> list[str]:
    if not isinstance(obj, dict):
        return [f"{loc}: must be an object"]
    return check_claim(obj, loc, **kw)


def _check_results(res: dict[str, Any], loc: str, council: dict[str, Any] | None) -> list[str]:
    fails: list[str] = []
    ints = ("total_seats", "total_valid_votes", "da_votes", "da_seats", "da_rank_seats", "da_rank_votes")
    for k in ints:
        if not _is_int(res.get(k)) or res.get(k) < 0:
            fails.append(f"{loc}.{k}: must be a non-negative integer")
    if fails:
        return fails
    if res["total_valid_votes"] == 0 or res["da_votes"] > res["total_valid_votes"]:
        fails.append(f"{loc}: da_votes must be within total_valid_votes")
        return fails
    want = round(100 * res["da_votes"] / res["total_valid_votes"], 2)
    if res.get("da_share_pct") != want:
        fails.append(f"{loc}.da_share_pct: {res.get('da_share_pct')!r} does not equal da_votes / total_valid_votes ({want})")
    if res["da_seats"] > res["total_seats"]:
        fails.append(f"{loc}: da_seats is more than total_seats")
    ward, pr = res.get("da_ward_seats"), res.get("da_pr_seats")
    if _is_int(ward) and _is_int(pr) and ward + pr != res["da_seats"]:
        fails.append(f"{loc}: da_ward_seats + da_pr_seats must equal da_seats")
    top = res.get("top_three")
    if not isinstance(top, list) or len(top) != 3:
        fails.append(f"{loc}.top_three: must list three parties")
    else:
        votes = [t.get("votes") for t in top if isinstance(t, dict)]
        if len(votes) != 3 or not all(_is_int(v) for v in votes) or votes != sorted(votes, reverse=True):
            fails.append(f"{loc}.top_three: must be three parties in descending order of votes")
        elif (res["da_rank_votes"] <= 3) != any(isinstance(t, dict) and t.get("party") == "DA" for t in top):
            fails.append(f"{loc}.top_three: DA presence does not match da_rank_votes")
    if not SHA256_RE.match(str(res.get("pdf_sha256") or "")):
        fails.append(f"{loc}.pdf_sha256: must be a lowercase sha256")
    if not DATE_RE.match(str(res.get("printed_on") or "")):
        fails.append(f"{loc}.printed_on: must be YYYY-MM-DD")
    if council is not None:
        if council.get("size") != res["total_seats"]:
            fails.append(f"{loc}.total_seats: {res['total_seats']} differs from coalitions.json council size {council.get('size')}")
        da = [s for s in council.get("seats") or [] if isinstance(s, dict) and s.get("party") == "DA"]
        if not da or da[0].get("seats") != res["da_seats"]:
            fails.append(f"{loc}.da_seats: differs from the DA seats in coalitions.json")
        if council.get("pdf_sha256") and council.get("pdf_sha256") != res.get("pdf_sha256"):
            fails.append(f"{loc}.pdf_sha256: differs from the IEC PDF hash in coalitions.json")
        if council.get("printed_on") and council.get("printed_on") != res.get("printed_on"):
            fails.append(f"{loc}.printed_on: differs from coalitions.json")
    return fails


def _check_metro(
    m: dict[str, Any],
    loc: str,
    cm: dict[str, Any] | None,
    kw: dict[str, Any],
) -> list[str]:
    fails: list[str] = []
    res = m.get("results")
    if not isinstance(res, dict):
        return [f"{loc}.results: must be an object"]
    fails += _claim(res, f"{loc}.results", **kw)
    fails += _check_results(res, f"{loc}.results", (cm or {}).get("council"))
    if res.get("label") != NOT_ESTABLISHED and not any(tier_of(str(s.get("source_url")), kw["registry"]) == "1" for s in res.get("sources") or [] if isinstance(s, dict)):
        fails.append(f"{loc}.results: election results need the IEC (tier 1) as a source")

    # Executive mayor: reused from coalitions.json, two details (name and party) on the same metro must match.
    em = m.get("executive_mayor") or {}
    rec = None
    if cm is not None:
        rec = next((o for o in cm.get("office_bearers") or [] if isinstance(o, dict) and o.get("office") == "executive_mayor"), None)
    if rec is None:
        fails.append(f"{loc}.executive_mayor: no executive mayor recorded in coalitions.json for this metro")
    else:
        for k in ("name", "party", "label"):
            if em.get(k) != rec.get(k):
                fails.append(f"{loc}.executive_mayor.{k}: {em.get(k)!r} does not match coalitions.json ({rec.get(k)!r})")
    if em.get("from") != "data/coalitions/coalitions.json":
        fails.append(f"{loc}.executive_mayor.from: must be data/coalitions/coalitions.json")

    # Verdict: every part must follow from the numbers and the mayor's party.
    v = m.get("verdict") or {}
    if _is_int(res.get("da_rank_seats")) and isinstance(res.get("da_share_pct"), (int, float)):
        want = {
            "top_three": res["da_rank_seats"] <= 3,
            "over_30_percent": res["da_share_pct"] > OVER_SHARE_PCT,
            "no_da_mayor": em.get("party") != "DA",
        }
        want["claim_holds"] = all(want.values())
        for k, val in want.items():
            if v.get(k) is not val:
                fails.append(f"{loc}.verdict.{k}: must be {val} from the data")
        text = str(v.get("text") or "")
        if not text.strip():
            fails.append(f"{loc}.verdict.text: required")
        elif not want["claim_holds"] and not re.search(r"\b(fails|wrong)\b", text):
            fails.append(f"{loc}.verdict.text: must say plainly that the claim fails or is wrong here")
    labels = v.get("labels") or {}
    if set(labels) != set(CLAIM_PARTS):
        fails.append(f"{loc}.verdict.labels: must label exactly {list(CLAIM_PARTS)}")
    else:
        for part in ("top_three", "over_30_percent"):
            if _RANK.get(labels[part], 0) > _RANK.get(res.get("label"), 0):
                fails.append(f"{loc}.verdict.labels.{part}: stronger than the results label")
        if _RANK.get(labels["no_da_mayor"], 0) > _RANK.get(em.get("label"), 0):
            fails.append(f"{loc}.verdict.labels.no_da_mayor: stronger than the executive mayor label")
        if v.get("label") != _weakest(list(labels.values())):
            fails.append(f"{loc}.verdict.label: must be the weakest part label ({_weakest(list(labels.values()))})")

    d = m.get("delivery") or {}
    audit = d.get("audit_outcome") or {}
    fails += _claim(audit, f"{loc}.delivery.audit_outcome", **kw)
    if audit.get("label") != NOT_ESTABLISHED:
        if audit.get("outcome") not in AUDIT_OUTCOMES:
            fails.append(f"{loc}.delivery.audit_outcome.outcome: use one of {list(AUDIT_OUTCOMES)}")
        if audit.get("movement") not in AUDIT_MOVEMENTS:
            fails.append(f"{loc}.delivery.audit_outcome.movement: use one of {list(AUDIT_MOVEMENTS)}")
    uifw = d.get("uifw_closing_balance") or {}
    fails += _claim(uifw, f"{loc}.delivery.uifw_closing_balance", **kw)
    for k in ("unauthorised_rand", "irregular_rand", "fruitless_and_wasteful_rand"):
        val = uifw.get(k)
        if uifw.get("label") == NOT_ESTABLISHED:
            if val is not None:
                fails.append(f"{loc}.delivery.uifw_closing_balance.{k}: must be null when Not established")
        elif not _is_int(val) or val < 0:
            fails.append(f"{loc}.delivery.uifw_closing_balance.{k}: must be a non-negative integer (rand)")
    cap = d.get("capital_spend") or {}
    fails += _claim(cap, f"{loc}.delivery.capital_spend", **kw)
    if cap.get("label") == NOT_ESTABLISHED and cap.get("value_pct") is not None:
        fails.append(f"{loc}.delivery.capital_spend.value_pct: must be null when Not established")
    act = d.get("council_activity") or {}
    if not isinstance(act, dict):
        fails.append(f"{loc}.delivery.council_activity: must be an object")
    elif not _is_int(act.get("events_logged")) or act.get("events_logged") < 0:
        fails.append(f"{loc}.delivery.council_activity.events_logged: must be a non-negative integer")
    elif not DATE_RE.match(str(act.get("events_as_of") or "")):
        fails.append(f"{loc}.delivery.council_activity.events_as_of: must be YYYY-MM-DD")
    if cm is not None and rec is not None and act.get("executive_mayor_elected_on") != rec.get("elected_on"):
        fails.append(f"{loc}.delivery.council_activity.executive_mayor_elected_on: differs from coalitions.json")
    plan = d.get("hundred_day_plan") or {}
    fails += _claim(plan, f"{loc}.delivery.hundred_day_plan", **kw)
    if plan.get("status") not in PLAN_STATUSES:
        fails.append(f"{loc}.delivery.hundred_day_plan.status: use one of {list(PLAN_STATUSES)}")
    elif plan.get("status") in ("published", "announced") and plan.get("label") == NOT_ESTABLISHED:
        fails.append(f"{loc}.delivery.hundred_day_plan: a {plan['status']} plan needs a sourced label")
    elif plan.get("status") == "not_found" and plan.get("label") != NOT_ESTABLISHED:
        fails.append(f"{loc}.delivery.hundred_day_plan: not_found must be Not established")

    reg = m.get("interests_register") or {}
    extra = set(reg) - REGISTER_KEYS
    if extra:
        fails.append(f"{loc}.interests_register: unexpected keys {sorted(extra)} (mechanism only; no councillor's interests)")
    fails += _claim(reg, f"{loc}.interests_register", **kw)
    if reg.get("status") not in REGISTER_STATUSES:
        fails.append(f"{loc}.interests_register.status: use one of {list(REGISTER_STATUSES)}")
    elif reg.get("status") == "published":
        if tier_of(str(reg.get("url") or ""), kw["registry"]) != "1":
            fails.append(f"{loc}.interests_register.url: a published register must link an official (tier 1) page")
    elif reg.get("url") is not None:
        fails.append(f"{loc}.interests_register.url: must be null unless the register is published")
    return fails


def _check_pay(pay: Any, kw: dict[str, Any]) -> list[str]:
    if not isinstance(pay, dict):
        return ["scorecard.pay: must be an object"]
    fails = _claim(pay, "scorecard.pay", **kw)
    if pay.get("label") != "Proven":
        fails.append("scorecard.pay: pay upper limits must be Proven from the Government Gazette")
    if PAY_CAVEAT not in str(pay.get("caveat") or ""):
        fails.append(f"scorecard.pay.caveat: must say {PAY_CAVEAT!r}")
    for k in ("gazette_number", "notice_number"):
        if not re.fullmatch(r"\d+", str(pay.get(k) or "")):
            fails.append(f"scorecard.pay.{k}: must be digits")
    for k in ("gazette_date", "signed_on", "effective_from"):
        if not DATE_RE.match(str(pay.get(k) or "")):
            fails.append(f"scorecard.pay.{k}: must be YYYY-MM-DD")
    if not SHA256_RE.match(str(pay.get("pdf_sha256") or "")):
        fails.append("scorecard.pay.pdf_sha256: must be a lowercase sha256")
    if not str(pay.get("ward_and_pr") or "").strip():
        fails.append("scorecard.pay.ward_and_pr: say what the notice shows about ward and PR councillors")
    roles = pay.get("roles")
    if not isinstance(roles, list) or [r.get("role") for r in roles if isinstance(r, dict)] != list(PAY_ROLES):
        return fails + [f"scorecard.pay.roles: must be exactly {list(PAY_ROLES)} in that order"]
    for r in roles:
        rl = f"scorecard.pay.roles[{r['role']}]"
        ft, pt = r.get("full_time_rand"), r.get("part_time_rand")
        if not _is_int(pt) or pt <= 0:
            fails.append(f"{rl}.part_time_rand: must be a positive integer")
        if ft is not None and (not _is_int(ft) or ft <= 0):
            fails.append(f"{rl}.full_time_rand: must be a positive integer or null")
        if _is_int(ft) and _is_int(pt) and ft < pt:
            fails.append(f"{rl}: full-time limit is below the part-time limit")
    return fails


def check_scorecard(
    doc: Any,
    *,
    coalitions: dict[str, Any] | None = None,
    as_of: date | None = None,
    now: datetime | None = None,
    registry: dict[str, str] | None = None,
) -> list[str]:
    """Return DQ failures for the scorecard. Empty means pass."""
    if not isinstance(doc, dict):
        return ["scorecard: document must be an object"]
    now = now or datetime.now(timezone.utc)
    registry = load_registry() if registry is None else registry
    coalitions = load_coalitions() if coalitions is None else coalitions
    try:
        doc_date = date.fromisoformat(str(doc.get("as_of")))
    except ValueError:
        return ["scorecard: as_of must be YYYY-MM-DD"]
    as_of = as_of or doc_date
    fails: list[str] = []
    if doc_date > as_of:
        fails.append(f"scorecard: as_of {doc_date} is after the run date {as_of}")
    if doc.get("labels") != list(LABELS):
        fails.append(f"scorecard: labels must be exactly {list(LABELS)}")
    fails += [f.replace("coalitions", "scorecard", 1) for f in check_public_role_only(doc)]
    kw = {"registry": registry, "now": now, "as_of": doc_date}
    for i, link in enumerate(doc.get("related_links") or []):
        if tier_of(str((link or {}).get("url")), registry) not in ("link_only", "1", "2"):
            fails.append(f"scorecard.related_links[{i}]: not a registered link")
    metros = doc.get("metros")
    if not isinstance(metros, list):
        return fails + ["scorecard: metros must be a list"]
    ids = [m.get("id") if isinstance(m, dict) else None for m in metros]
    if ids != list(METRO_IDS):
        fails.append(f"scorecard: metros must be exactly {list(METRO_IDS)} in that order, got {ids}")
    cmap = {m.get("id"): m for m in coalitions.get("metros") or [] if isinstance(m, dict)}
    for m in metros:
        if isinstance(m, dict):
            fails += _check_metro(m, f"scorecard.{m.get('id')}", cmap.get(m.get("id")), kw)

    fails += _check_pinned(doc, cmap)
    cc = doc.get("claim_check") or {}
    summ = cc.get("summary") or {}
    verdicts = {m.get("id"): m.get("verdict") or {} for m in metros if isinstance(m, dict)}
    for part in (*CLAIM_PARTS, "claim_holds"):
        want = [mid for mid in METRO_IDS if verdicts.get(mid, {}).get(part) is True]
        if summ.get(part) != want:
            fails.append(f"scorecard.claim_check.summary.{part}: must be {want}")
    fail_ids = [f.get("metro") for f in summ.get("claim_fails") or [] if isinstance(f, dict)]
    want_fail = [mid for mid in METRO_IDS if verdicts.get(mid, {}).get("claim_holds") is False]
    if fail_ids != want_fail:
        fails.append(f"scorecard.claim_check.summary.claim_fails: must list {want_fail}")
    if cc.get("label") not in LABELS:
        fails.append("scorecard.claim_check.label: missing or invalid")
    elif verdicts and _RANK[cc["label"]] > min(_RANK.get(v.get("label"), 0) for v in verdicts.values()):
        fails.append("scorecard.claim_check.label: stronger than the weakest metro verdict")
    if not str(cc.get("verdict") or "").strip():
        fails.append("scorecard.claim_check.verdict: required")
    exc = cc.get("exceptions")
    if not isinstance(exc, list) or not exc or not all(isinstance(x, str) and x.strip() for x in exc):
        fails.append("scorecard.claim_check.exceptions: list the metros where the claim fails, one plain sentence each")
    elif want_fail:
        text = " ".join(exc).upper()
        names = {m.get("id"): str(m.get("name") or "").upper() for m in metros if isinstance(m, dict)}
        for mid in want_fail:
            # Match the metro name without its "City of" prefix, e.g. "NELSON MANDELA BAY".
            short = names.get(mid, "").replace("CITY OF ", "").replace(" METROPOLITAN MUNICIPALITY", "").replace(" MUNICIPALITY", "").strip()
            if short and short not in text:
                fails.append(f"scorecard.claim_check.exceptions: must name {short.title()} ({mid}), where the claim fails")

    fails += _check_pay(doc.get("pay"), kw)
    di = doc.get("declared_interests")
    if not isinstance(di, dict):
        fails.append("scorecard.declared_interests: must be an object")
    else:
        fails += _claim(di, "scorecard.declared_interests", **kw)
        if "does not extract or record" not in str(di.get("policy") or ""):
            fails.append("scorecard.declared_interests.policy: must state that no councillor's interests are recorded")
    return fails


# Values pinned for CHG-PW-039 (review fix). A change to any of these in scorecard.json fails dq until the
# pin is changed on purpose, in a reviewed change.
PINNED_PAY_GRADE = 6
PINNED_AUDIT = {
    # metro: (audit year, outcome, movement, unauthorised, irregular, fruitless and wasteful closing balances in rand)
    "JHB": ("2024-25", "Qualified", "Regressed", 350153000, 7395389000, 112627000),
    "TSH": ("2024-25", "Qualified", "Unchanged", 3444077511, 18006603277, 1392125917),
    "EKU": ("2024-25", "Qualified", "Regressed", 397107942, 1083092466, 68766931),
    "CPT": ("2024-25", "Unqualified with findings", "Regressed", 0, 40086000, 0),
    "ETH": ("2024-25", "Unqualified with findings", "Unchanged", 0, 3246276000, 81464000),
    "NMB": ("2024-25", "Qualified", "Unchanged", 3099824090, 24277162763, 710028272),
    "BUF": ("2024-25", "Qualified", "Unchanged", 646822778, 11628544224, 6604490),
    "MAN": ("2024-25", "Qualified", "Unchanged", 8925500124, 3659186577, 283840361),
}
PINNED_DA_RANK_SEATS = {"JHB": 1, "TSH": 1, "EKU": 1, "CPT": 1, "ETH": 2, "NMB": 1, "BUF": 3, "MAN": 2}
PINNED_VERDICT = (
    "Partly true. The DA was in the top three in all eight metros and above 30% in six. It holds the "
    "executive mayor post in two metros (Cape Town and Nelson Mandela Bay), so 'no mayors' is wrong there. "
    "All three parts hold together in four metros: Johannesburg, Tshwane, Ekurhuleni and Mangaung."
)


def _seat_rank(party_seats: list[int], seats: int) -> int:
    return 1 + sum(1 for s in party_seats if s > seats)


def _check_pinned(doc: dict[str, Any], cmap: dict[str, dict[str, Any]]) -> list[str]:
    fails: list[str] = []
    pay = doc.get("pay") or {}
    if isinstance(pay, dict) and pay.get("grade") != PINNED_PAY_GRADE:
        fails.append(f"scorecard.pay.grade: {pay.get('grade')!r} is not the pinned table grade {PINNED_PAY_GRADE}")
    cc = doc.get("claim_check") or {}
    if isinstance(cc, dict) and cc.get("verdict") != PINNED_VERDICT:
        fails.append("scorecard.claim_check.verdict: differs from the pinned verdict text")
    for m in doc.get("metros") or []:
        if not isinstance(m, dict):
            continue
        mid = m.get("id")
        loc = f"scorecard.{mid}"
        d = m.get("delivery") or {}
        a = d.get("audit_outcome") or {}
        u = d.get("uifw_closing_balance") or {}
        pin = PINNED_AUDIT.get(mid)
        if pin is not None:
            got = (
                a.get("year"), a.get("outcome"), a.get("movement"),
                u.get("unauthorised_rand"), u.get("irregular_rand"), u.get("fruitless_and_wasteful_rand"),
            )
            if got != pin:
                fails.append(f"{loc}.delivery: audit outcome or expenditure balances differ from the pinned Auditor-General values")
            if u.get("year") != pin[0]:
                fails.append(f"{loc}.delivery.uifw_closing_balance.year: must be {pin[0]}")
        res = m.get("results") or {}
        rank = res.get("da_rank_seats")
        if mid in PINNED_DA_RANK_SEATS and rank != PINNED_DA_RANK_SEATS[mid]:
            fails.append(f"{loc}.results.da_rank_seats: {rank!r} is not the pinned rank {PINNED_DA_RANK_SEATS[mid]}")
        cm = cmap.get(mid)
        if cm is not None:
            listed = [s.get("seats") for s in (cm.get("council") or {}).get("seats") or [] if isinstance(s, dict)]
            da = [s.get("seats") for s in (cm.get("council") or {}).get("seats") or [] if isinstance(s, dict) and s.get("party") == "DA"]
            if not da or not all(_is_int(x) for x in listed):
                fails.append(f"{loc}.results.da_rank_seats: coalitions.json has no DA seat row to rank against")
            else:
                want = _seat_rank(listed, da[0])
                if rank != want:
                    fails.append(f"{loc}.results.da_rank_seats: {rank!r} but the coalitions.json seat rows put the DA at rank {want}")
    return fails


def scorecard_warnings(doc: Any, coalitions: dict[str, Any] | None = None) -> list[str]:
    """Warnings (not failures): the scorecard's count of CoalitionWatch events logged since the election has
    drifted from `coalitions.json`. A daily sweep that adds an event to `coalitions.json` should not have to
    touch `scorecard.json`, and must not block the nightly or daily edition, so this is a warning only."""
    if not isinstance(doc, dict):
        return []
    coalitions = load_coalitions() if coalitions is None else coalitions
    cmap = {m.get("id"): m for m in coalitions.get("metros") or [] if isinstance(m, dict)}
    out: list[str] = []
    for m in doc.get("metros") or []:
        if not isinstance(m, dict) or m.get("id") not in cmap:
            continue
        act = (m.get("delivery") or {}).get("council_activity") or {}
        logged = act.get("events_logged") if isinstance(act, dict) else None
        if not _is_int(logged):
            continue
        ev = [
            e for e in cmap[m["id"]].get("events") or []
            if isinstance(e, dict) and str(e.get("date", "")) >= ELECTION_DATE.isoformat()
        ]
        if logged != len(ev):
            out.append(
                f"scorecard.{m.get('id')}.delivery.council_activity.events_logged: {logged} "
                f"(scorecard, as of {act.get('events_as_of')}) but coalitions.json has {len(ev)} since the election; "
                "refresh the scorecard count when convenient"
            )
    return out


def scorecard_summary(doc: dict[str, Any]) -> dict[str, Any]:
    cc = (doc.get("claim_check") or {}).get("summary") or {}
    return {"metros": len(doc.get("metros") or []), "claim_holds": len(cc.get("claim_holds") or [])}
