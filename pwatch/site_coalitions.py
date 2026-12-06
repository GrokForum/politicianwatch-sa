"""The /coalitions/ page for the draft site (CHG-PW-025).

One static page. Every claim is an `<li class="cw-claim" data-cw-fact=... data-cw-label=...>` that shows its
CoalitionWatch label (Proven, Established, Alleged, Disputed or Not established) and, unless it is Not
established, links its dated sources. Adverse events also show "Right of reply: pending" (until the owner
records otherwise) and a blank reply field. The `cw-` prefix keeps these claims apart from the profile claims
(`class="claim"`, six profile labels), so the two label sets never mix in one element.

`check_coalition_claims` re-parses a built page and fails any claim without a valid label, source link or date.
`check_coalition_coverage` fails if a metro or any claim in the data is missing from the build.
"""

from __future__ import annotations

import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pwatch.coalitions import LABELS, NOT_ESTABLISHED, OFFICES, iter_claims
from pwatch.ror import display

COALITIONS_PATH_URL = "/coalitions/"
COALITIONS_REL = "coalitions/index.html"
COALITIONS_HEADING = "Coalitions and mayoral teams"
BLANK_REPLY = "(blank — no reply recorded)"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

LABEL_MEANINGS = (
    ("Proven", "direct primary evidence was checked, such as an official record (an IEC seat calculation or a City statement)."),
    ("Established", "at least two independent mainstream outlets agree and no primary record was seen."),
    ("Alleged", "asserted by one source, by unnamed sources or by a party, and not independently confirmed."),
    ("Disputed", "credible sources conflict. The conflict is written next to the item."),
    ("Not established", "not enough evidence, not yet announced or not yet found. Nothing is guessed."),
)
OFFICE_TITLES = {
    "executive_mayor": "Executive mayor",
    "deputy_mayor": "Deputy mayor",
    "speaker": "Speaker",
    "chief_whip": "Chief whip",
}
TEAM_STATUS_TEXT = {
    "announced": "announced",
    "partly_announced": "partly announced",
    "not_announced": "not yet announced",
    "not_recorded": "not yet recorded here",
}
COALITION_TYPE_TEXT = {"single_party_majority": "Single-party majority", "multi_party": "Multi-party coalition"}


def _safe_url(url: Any) -> str | None:
    if not isinstance(url, str):
        return None
    u = urlparse(url)
    return url if u.scheme in ("http", "https") and u.netloc else None


def _label_html(label: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", label).strip("-")
    return f'<span class="label label-cw label-{escape(slug)}">{escape(label)}</span>'


def _sources_html(obj: dict[str, Any]) -> str:
    if obj.get("label") == NOT_ESTABLISHED and not obj.get("sources"):
        return ""
    parts = []
    for s in obj.get("sources") or []:
        url = _safe_url(s.get("source_url"))
        pub = escape(str(s.get("publisher") or (urlparse(url).netloc.removeprefix("www.") if url else "source missing")))
        date = s.get("source_date")
        date_html = f'<time datetime="{escape(str(date))}">{escape(str(date))}</time>' if date else "date missing"
        link = f'<a class="src-link" href="{escape(url)}" rel="noopener noreferrer">{pub}</a>' if url else pub
        ret = s.get("retrieved_at")
        ret_txt = ""
        if isinstance(ret, str) and ret:
            ret_txt = f"; retrieved {escape(ret[:10])}" + (", time not logged" if len(ret) == 10 else "")
        parts.append(f"{link}, {date_html}{ret_txt}")
    return '<span class="src">Source: ' + "; ".join(parts) + "</span>" if parts else ""


def cw_claim(fact_id: str, obj: dict[str, Any], body: str, *, adverse: bool = False, extra: str = "") -> str:
    """One claim `<li>`: label badge, body, dispute note, sources, right of reply."""
    label = str(obj.get("label"))
    cls = "cw-claim" + (" adverse" if adverse else "")
    note = obj.get("note")
    dispute = obj.get("dispute_note")
    bits = [f'<li class="{cls}" data-cw-fact="{escape(fact_id)}" data-cw-label="{escape(label)}">{_label_html(label)}{body}']
    if dispute:
        bits.append(f'<br><span class="cw-dispute">Dispute: {escape(str(dispute))}</span>')
    if note:
        bits.append(f'<br><span class="src-note">{escape(str(note))}</span>')
    src = _sources_html(obj)
    if src:
        bits.append("<br>" + src)
    bits.append(extra + "</li>")
    return "".join(bits)


def _ror_extra(ev: dict[str, Any]) -> str:
    shown = display(ev.get("right_of_reply"))
    status = str((ev.get("right_of_reply") or {}).get("status") or "pending")
    return (
        '<ul class="sub">'
        f'<li class="ror" data-ror="{escape(status)}">{escape(shown["status_line"])}</li>'
        f"<li><strong>Reply:</strong> {escape(shown['reply_field']) or BLANK_REPLY}</li>"
        "</ul>"
    )


def _seats_body(council: dict[str, Any]) -> str:
    rows = ", ".join(f"{escape(str(r['party']))} {r['seats']}" for r in council.get("seats") or [])
    return (
        f"<strong>Council seats (IEC seat calculation, printed {escape(str(council.get('printed_on')))}):</strong> "
        f"{rows}; other parties {council.get('other_seats')}. {council.get('size')} seats; a majority is {council.get('majority')}. "
        f"File SHA-256: <code>{escape(str(council.get('pdf_sha256')))}</code>."
    )


def _office_body(o: dict[str, Any]) -> str:
    title = OFFICE_TITLES.get(str(o.get("office")), str(o.get("office")))
    if o.get("name") is None:
        return f"<strong>{escape(title)}:</strong> not established"
    votes = o.get("votes")
    vote_txt = f", {votes['for']} votes to {votes['against']}" if isinstance(votes, dict) else ""
    when = f", elected {escape(str(o['elected_on']))}" if o.get("elected_on") else ""
    link = ""
    if o.get("profile_slug"):
        link = f' (<a href="/profiles/{escape(str(o["profile_slug"]))}/">profile</a>)'
    return f"<strong>{escape(title)}:</strong> {escape(str(o.get('name')))} ({escape(str(o.get('party')))}){when}{vote_txt}{link}"


def _coalition_body(c: dict[str, Any]) -> str:
    kind = COALITION_TYPE_TEXT.get(str(c.get("type")), str(c.get("type")))
    partners = ", ".join(escape(str(p)) for p in c.get("partners") or []) or "none recorded"
    return f"<strong>Governing arrangement:</strong> {escape(kind)}. Parties named: {partners}. {escape(str(c.get('summary') or ''))}"


def _member_body(m: dict[str, Any]) -> str:
    role = "Chief of staff" if m.get("role") == "chief_of_staff" else str(m.get("portfolio"))
    if m.get("name") is None:
        return f"<strong>{escape(role)}:</strong> not established"
    link = ""
    if m.get("profile_slug"):
        link = f' (<a href="/profiles/{escape(str(m["profile_slug"]))}/">profile</a>)'
    when = f", announced {escape(str(m['announced_on']))}" if m.get("announced_on") else ""
    extra = " Also executive deputy mayor." if m.get("role") == "deputy_mayor" else ""
    return f"<strong>{escape(role)}:</strong> {escape(str(m.get('name')))} ({escape(str(m.get('party')))}){when}{link}.{extra}"


def metro_section(m: dict[str, Any]) -> str:
    mid = str(m["id"])
    anchor = mid.lower()
    out = [f'<section id="{escape(anchor)}">', f"<h2>{escape(str(m['name']))} ({escape(str(m['province']))})</h2>"]
    lc = m.get("last_changed")
    if isinstance(lc, dict):
        out.append(
            f'<p class="note" data-cw-last-changed="{escape(str(lc.get("date")))}"><strong>Last changed: '
            f'<time datetime="{escape(str(lc.get("date")))}">{escape(str(lc.get("date")))}</time>.</strong> {escape(str(lc.get("summary") or ""))}</p>'
        )
    out += ["<h3>Council seats</h3>", '<ul class="claims">', cw_claim(f"{mid}:seats", m["council"], _seats_body(m["council"])), "</ul>"]
    out += ["<h3>Governing arrangement</h3>", '<ul class="claims">', cw_claim(f"{mid}:coalition", m["coalition"], _coalition_body(m["coalition"])), "</ul>"]
    out += ["<h3>Council offices</h3>", '<ul class="claims">']
    for o in m["office_bearers"]:
        out.append(cw_claim(f"{mid}:office:{o['office']}", o, _office_body(o)))
    out.append("</ul>")
    team = m["mayoral_team"]
    out += ["<h3>Mayoral team</h3>", '<ul class="claims">']
    status = TEAM_STATUS_TEXT.get(str(team.get("status")), str(team.get("status")))
    out.append(cw_claim(f"{mid}:team", team, f"<strong>Mayoral committee:</strong> {escape(status)}. {escape(str(team.get('summary') or ''))}"))
    out.append("</ul>")
    members = team.get("members") or []
    if members:
        out.append('<ul class="claims">')
        for i, mem in enumerate(members):
            ee = mem["education_experience"]
            ee_body = f"<strong>Public education or experience claim:</strong> {escape(str(ee.get('summary')))}"
            sub = f'<ul class="sub">{cw_claim(f"{mid}:team:{i}:education_experience", ee, ee_body)}</ul>'
            out.append(cw_claim(f"{mid}:team:{i}", mem, _member_body(mem), extra=sub))
        out.append("</ul>")
    events = sorted(m.get("events") or [], key=lambda e: (str(e.get("date")), str(e.get("id"))), reverse=True)
    out += ["<h3>Dated events (newest first)</h3>", '<ul class="claims">']
    if not events:
        out.append('<li class="note">None recorded. (Absence here is not a finding.)</li>')
    for ev in events:
        out.append(_event_li(f"{mid}:event:{ev['id']}", ev))
    out += ["</ul>", "</section>"]
    return "\n".join(out)


def _event_li(fid: str, ev: dict[str, Any]) -> str:
    body = f"<strong><time datetime=\"{escape(str(ev['date']))}\">{escape(str(ev['date']))}</time>:</strong> {escape(str(ev['summary']))}"
    return cw_claim(fid, ev, body, adverse=bool(ev.get("adverse")), extra=_ror_extra(ev) if ev.get("adverse") else "")


def national_section(doc: dict[str, Any]) -> str:
    events = sorted(doc.get("national_events") or [], key=lambda e: (str(e.get("date")), str(e.get("id"))), reverse=True)
    if not events:
        return ""
    out = ['<section id="national">', "<h2>National decisions that affect the metros</h2>", '<ul class="claims">']
    out += [_event_li(f"national:event:{ev['id']}", ev) for ev in events]
    out += ["</ul>", "</section>"]
    return "\n".join(out)


def _glance_row(m: dict[str, Any]) -> str:
    mayor = next((o for o in m["office_bearers"] if o["office"] == "executive_mayor"), {})
    who = "not established" if mayor.get("name") is None else f"{escape(str(mayor['name']))} ({escape(str(mayor['party']))})"
    kind = COALITION_TYPE_TEXT.get(str(m["coalition"].get("type")), "")
    team = TEAM_STATUS_TEXT.get(str(m["mayoral_team"].get("status")), "")
    return (
        f'<tr><td><a href="#{escape(str(m["id"]).lower())}">{escape(str(m["name"]))}</a></td>'
        f"<td>{who}</td><td>{escape(kind)}</td><td>{escape(team)}</td><td>{escape(str((m.get('last_changed') or {}).get('date') or ''))}</td></tr>"
    )


def coalitions_body(doc: dict[str, Any]) -> str:
    metros = doc["metros"]
    labels = "".join(f"<li><strong>{escape(n)}</strong>: {escape(t)}</li>" for n, t in LABEL_MEANINGS)
    return "\n".join(
        [
            f"<h1>{COALITIONS_HEADING}</h1>",
            '<p><a href="/">Back to PoliticianWatch SA</a></p>',
            f'<p class="note">Draft. As of {escape(str(doc["as_of"]))}. This page records who holds the four council offices in each of '
            "South Africa's eight metropolitan municipalities after the 4 November 2026 local government elections, which parties govern "
            "together, and the mayoral team where one has been announced. It covers public offices and public roles only. A label may be "
            "lower than the evidence supports; it is never higher. Every item except a Not established one links a dated source.</p>",
            '<section id="labels">',
            "<h2>The five labels</h2>",
            f"<ul>{labels}</ul>",
            '<p class="note">These five labels belong to this page. Profile pages use their own six labels (Confirmed, Reported, Alleged, '
            'Disputed, Unknown and Withheld (POPIA)). The two sets are not converted into each other. See <a href="/method/#coalitions">Method</a>.</p>',
            "</section>",
            '<section id="glance">',
            "<h2>The eight metros</h2>",
            '<table><thead><tr><th scope="col">Metro</th><th scope="col">Executive mayor</th><th scope="col">Arrangement</th>'
            '<th scope="col">Mayoral team</th><th scope="col">Last changed</th></tr></thead><tbody>',
            *[_glance_row(m) for m in metros],
            "</tbody></table>",
            "</section>",
            national_section(doc),
            *[metro_section(m) for m in metros],
        ]
    )


class _CwScan(HTMLParser):
    """Collect every element with class "cw-claim": label, source links, dates, RoR line."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.claims: list[dict[str, Any]] = []
        self._stack: list[tuple[str, dict[str, Any] | None]] = []
        self._cur: list[dict[str, Any]] = []
        self._in_label = 0
        self._ror_depth: int | None = None
        self.sections: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v or "") for k, v in attrs}
        if tag in ("br", "meta", "link", "img", "input", "hr"):
            return
        if tag == "section" and a.get("id"):
            self.sections.append(a["id"])
        classes = a.get("class", "").split()
        rec = None
        if "cw-claim" in classes:
            rec = {
                "fact": a.get("data-cw-fact", ""),
                "label": a.get("data-cw-label", ""),
                "adverse": "adverse" in classes,
                "badge": [],
                "links": [],
                "dates": [],
                "ror": [],
                "ror_text": [],
            }
            self.claims.append(rec)
            self._cur.append(rec)
        self._stack.append((tag, rec))
        if self._cur:
            c = self._cur[-1]
            if tag == "span" and "label" in classes:
                self._in_label = len(self._stack)
            if tag == "a" and "src-link" in classes:
                c["links"].append(a.get("href", ""))
            if tag == "time":
                c["dates"].append(a.get("datetime", ""))
            if "ror" in classes:
                c["ror"].append(a.get("data-ror", ""))
                self._ror_depth = len(self._stack)

    def handle_endtag(self, tag: str) -> None:
        while self._stack:
            t, rec = self._stack.pop()
            if self._in_label and len(self._stack) < self._in_label:
                self._in_label = 0
            if self._ror_depth and len(self._stack) < self._ror_depth:
                self._ror_depth = None
            if rec is not None and self._cur and self._cur[-1] is rec:
                self._cur.pop()
            if t == tag:
                break

    def handle_data(self, data: str) -> None:
        if not self._cur:
            return
        c = self._cur[-1]
        if self._in_label:
            c["badge"].append(data.strip())
        if self._ror_depth:
            c["ror_text"].append(data)


def scan_coalition_claims(html: str) -> list[dict[str, Any]]:
    s = _CwScan()
    s.feed(html)
    s.close()
    return s.claims


def check_coalition_claims(rel: str, html: str) -> list[str]:
    """Every rendered coalition claim shows one of the five labels and links its dated sources (unless Not established)."""
    fails: list[str] = []
    for c in scan_coalition_claims(html):
        where = f"{rel} [{c['fact'] or 'cw-claim'}]"
        if c["label"] not in LABELS:
            fails.append(f"{where}: label {c['label']!r} is not one of {', '.join(LABELS)}")
            continue
        if c["label"] not in c["badge"]:
            fails.append(f"{where}: the {c['label']} label is not shown on the page")
        if c["label"] != NOT_ESTABLISHED:
            if not any(_safe_url(h) for h in c["links"]):
                fails.append(f"{where}: claim has no http(s) source link")
            if not any(DATE_RE.match(d or "") for d in c["dates"]):
                fails.append(f"{where}: claim has no source date")
        if c["adverse"]:
            text = "".join(c["ror_text"]).strip()
            status = (c["ror"] or [""])[0]
            if not text.startswith("Right of reply: "):
                fails.append(f"{where}: adverse item has no 'Right of reply' line")
            elif status == "pending" and text != "Right of reply: pending":
                fails.append(f"{where}: pending adverse item does not show 'Right of reply: pending'")
    return fails


def check_coalition_coverage(out: Path, doc: dict[str, Any]) -> list[str]:
    """The page exists, every metro has a section and every claim in the data is rendered."""
    page = out / COALITIONS_REL
    if not page.is_file():
        return [f"{COALITIONS_REL} is missing"]
    html = page.read_text(encoding="utf-8")
    s = _CwScan()
    s.feed(html)
    s.close()
    fails = []
    for m in doc.get("metros") or []:
        if str(m["id"]).lower() not in s.sections:
            fails.append(f"{COALITIONS_REL}: metro {m['id']} has no section")
    rendered = {c["fact"] for c in s.claims}
    for fid, _ in iter_claims(doc):
        if fid not in rendered:
            fails.append(f"{COALITIONS_REL}: claim {fid} is not rendered")
    extra = rendered - {fid for fid, _ in iter_claims(doc)}
    for fid in sorted(extra):
        fails.append(f"{COALITIONS_REL}: rendered claim {fid} has no data behind it")
    if COALITIONS_HEADING not in html:
        fails.append(f"{COALITIONS_REL}: heading {COALITIONS_HEADING!r} is missing")
    return fails
