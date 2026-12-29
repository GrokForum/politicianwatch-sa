"""The /updates/ weekly updates window for the draft site (CHG-PW-052).

`/updates/` lists every weekly update, newest first. Each week has its own page at
`/updates/<YYYY-MM-DD>-<id>/`. Every item is an `<li class="wu-claim" data-wu-item=... data-wu-label=...>`
that shows its label badge, date, area, headline, neutral body and dated source links. Source link text is
always "<outlet>, <date>", so a URL or headline that names someone is never repeated in our link text
(watch-site privacy rule 8). The `wu-` prefix keeps these items apart from profile claims (`claim`) and
CoalitionWatch claims (`cw-claim`), which use other label sets.

`check_update_claims` re-parses every built updates page and fails an item without a valid label, a
dated source link, or masked outlet-and-date link text. `check_updates_coverage` fails if a week or an
item in the data is missing from the build, or a rendered item has no data behind it.
"""

from __future__ import annotations

import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from pwatch.updates import UPDATE_LABELS

UPDATES_PATH = "/updates/"
UPDATES_REL = "updates/index.html"
UPDATES_HEADING = "Weekly updates"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

LABEL_MEANINGS = (
    ("Confirmed", "an official statement or record (for example a council, party, court or government statement) supports it."),
    ("Reported", "reported by the media; not confirmed from an official record here."),
    ("Alleged", "a claim by a party, a complainant or unnamed sources, not independently confirmed."),
    ("Disputed", "sources or parties disagree. The disagreement is written next to the item."),
    ("Unknown", "not yet established or not yet found. Nothing is guessed."),
)


def week_key(week: dict[str, Any]) -> str:
    """Page slug: <week_end>-<id>. The id names the series (for example "coalitions"), so it repeats across weeks."""
    return f"{week['week_end']}-{week['id']}"


def week_path(week: dict[str, Any]) -> str:
    return f"{UPDATES_PATH}{week_key(week)}/"


def week_rel(week: dict[str, Any]) -> str:
    return week_path(week).strip("/") + "/index.html"


def _label_html(label: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", str(label)).strip("-")
    return f'<span class="label label-{escape(slug)}">{escape(str(label))}</span>'


def _time(d: Any) -> str:
    return f'<time datetime="{escape(str(d))}">{escape(str(d))}</time>'


def _sources_html(sources: list[dict[str, Any]] | None) -> str:
    parts = []
    for s in sources or []:
        text = f"{escape(str(s.get('outlet')))}, {escape(str(s.get('date')))}"
        link = f'<a class="src-link" href="{escape(str(s.get("url")))}" rel="noopener noreferrer">{text}</a>'
        note = f" ({escape(str(s['note']))})" if s.get("note") else ""
        parts.append(link + note)
    return '<span class="src">Sources: ' + "; ".join(parts) + "</span>" if parts else ""


def item_html(week_id: str, item: dict[str, Any]) -> str:
    label = str(item.get("label"))
    date_note = f" ({escape(str(item['date_note']))})" if item.get("date_note") else ""
    bits = [
        f'<li class="wu-claim" data-wu-item="{escape(week_id)}:{escape(str(item.get("id")))}" data-wu-label="{escape(label)}">',
        _label_html(label),
        f'{_time(item.get("date"))}{date_note} · <span class="wu-area">{escape(str(item.get("area")))}</span>',
        f'<br><strong>{escape(str(item.get("headline")))}</strong> {escape(str(item.get("body")))}',
    ]
    if item.get("label_note"):
        bits.append(f'<br><span class="src-note">Label note: {escape(str(item["label_note"]))}</span>')
    for a in item.get("also_labelled") or []:
        note = f" ({escape(str(a['note']))})" if a.get("note") else ""
        bits.append(
            f'<br><span class="wu-also">{escape(str(a.get("aspect")))}: {_label_html(str(a.get("label")))}{note}</span>'
        )
    src = _sources_html(item.get("sources"))
    if src:
        bits.append("<br>" + src)
    bits.append("</li>")
    return "".join(bits)


def _notes_html(notes: list[dict[str, Any]] | None) -> str:
    out = []
    for n in notes or []:
        src = _sources_html(n.get("sources"))
        out.append(f"<li><strong>{escape(str(n.get('area')))}:</strong> {escape(str(n.get('text')))}" + (f"<br>{src}" if src else "") + "</li>")
    return "".join(out)


def _labels_section() -> str:
    labels = "".join(f"<li><strong>{escape(n)}</strong>: {escape(t)}</li>" for n, t in LABEL_MEANINGS)
    return (
        '<section id="labels"><h2>The five labels</h2>'
        f"<ul>{labels}</ul>"
        '<p class="note">Weekly updates use the profile labels. The Coalitions page uses its own five labels '
        '(Proven, Established, Alleged, Disputed, Not established). A label may be lower than the evidence supports; '
        'it is never higher. Source link text shows the outlet and date only. See <a href="/method/">Method</a>.</p></section>'
    )


def _week_range(week: dict[str, Any]) -> str:
    return f"{_time(week.get('week_start'))} to {_time(week.get('week_end'))}"


def week_body(week: dict[str, Any], *, newer: dict[str, Any] | None, older: dict[str, Any] | None) -> str:
    out = [
        f"<h1>{escape(str(week.get('title')))}</h1>",
        f'<p><a href="{UPDATES_PATH}">All weekly updates</a></p>',
        f'<p class="note">Draft. Covers {_week_range(week)}; checked on {_time(week.get("checked_on"))}. '
        "Public roles only.</p>",
        f"<p>{escape(str(week.get('summary')))}</p>",
        _labels_section(),
    ]
    sections: list[str] = []
    for item in week.get("items") or []:
        if item.get("section") not in sections:
            sections.append(str(item.get("section")))
    for n, section in enumerate(sections):
        out.append(f'<section id="section-{n + 1}"><h2>{escape(section)}</h2><ul class="claims">')
        out += [item_html(week_key(week), it) for it in week.get("items") or [] if str(it.get("section")) == section]
        out.append("</ul></section>")
    if not week.get("items"):
        out.append("<p>No new items were recorded this week.</p>")
    if week.get("checked_nothing_new"):
        out += ['<section id="nothing-new"><h2>Checked, nothing new found</h2><ul>', _notes_html(week["checked_nothing_new"]), "</ul></section>"]
    if week.get("open_questions"):
        out += ['<section id="open-questions"><h2>Open questions</h2><ul>', _notes_html(week["open_questions"]), "</ul></section>"]
    nav = []
    if newer:
        nav.append(f'<a href="{week_path(newer)}" rel="next">Newer week: {escape(str(newer.get("title")))}</a>')
    if older:
        nav.append(f'<a href="{week_path(older)}" rel="prev">Older week: {escape(str(older.get("title")))}</a>')
    if nav:
        out.append('<p class="wu-nav">' + " · ".join(nav) + "</p>")
    return "\n".join(out)


def index_body(weeks: list[dict[str, Any]]) -> str:
    rows = []
    for w in weeks:
        counts: dict[str, int] = {}
        for it in w.get("items") or []:
            counts[str(it.get("label"))] = counts.get(str(it.get("label")), 0) + 1
        count_txt = ", ".join(f"{escape(k)} {v}" for k, v in counts.items())
        rows.append(
            f'<li class="wu-week"><a href="{week_path(w)}">{escape(str(w.get("title")))}</a> '
            f"({_week_range(w)}) · {len(w.get('items') or [])} items"
            + (f" ({count_txt})" if count_txt else "")
            + f"<br>{escape(str(w.get('summary')))}</li>"
        )
    return "\n".join(
        [
            f"<h1>{UPDATES_HEADING}</h1>",
            '<p><a href="/">Back to PoliticianWatch SA</a></p>',
            '<p class="note">Draft. Weekly checks of council, coalition and office-bearer news, newest first. '
            "Every item shows an evidence label, its date and area, and dated source links. Public roles only.</p>",
            '<ul class="wu-weeks">',
            *rows,
            "</ul>",
            _labels_section(),
        ]
    )


def updates_pages(weeks: list[dict[str, Any]]) -> dict[str, tuple[str, str]]:
    pages = {UPDATES_REL: (UPDATES_HEADING, index_body(weeks))}
    for i, w in enumerate(weeks):
        newer = weeks[i - 1] if i > 0 else None
        older = weeks[i + 1] if i + 1 < len(weeks) else None
        pages[week_rel(w)] = (str(w.get("title")), week_body(w, newer=newer, older=older))
    return pages


class _WuScan(HTMLParser):
    """Collect every element with class "wu-claim"."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.claims: list[dict[str, Any]] = []
        self._stack: list[str] = []
        self._cur: list[dict[str, Any]] = []
        self._in_label = 0
        self._link: dict[str, Any] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v or "") for k, v in attrs}
        classes = a.get("class", "").split()
        if tag in ("br", "meta", "link", "img", "input", "hr"):
            return
        self._stack.append(tag)
        if "wu-claim" in classes:
            c = {"item": a.get("data-wu-item", ""), "label": a.get("data-wu-label", ""), "depth": len(self._stack),
                 "badges": [], "links": [], "dates": [], "text": []}
            self.claims.append(c)
            self._cur.append(c)
        if not self._cur:
            return
        if tag == "span" and "label" in classes:
            self._in_label += 1
        if tag == "a" and "src-link" in classes:
            self._link = {"href": a.get("href", ""), "text": []}
            self._cur[-1]["links"].append(self._link)
        if tag == "time":
            self._cur[-1]["dates"].append(a.get("datetime", ""))

    def handle_endtag(self, tag: str) -> None:
        if tag in ("br", "meta", "link", "img", "input", "hr"):
            return
        if self._stack:
            self._stack.pop()
        if not self._cur:
            return
        if tag == "span" and self._in_label:
            self._in_label -= 1
        if tag == "a":
            self._link = None
        if self._cur and len(self._stack) < self._cur[-1]["depth"]:
            self._cur.pop()

    def handle_data(self, data: str) -> None:
        if not self._cur:
            return
        self._cur[-1]["text"].append(data)
        if self._in_label:
            self._cur[-1]["badges"].append(data)
        if self._link is not None:
            self._link["text"].append(data)


def scan_update_claims(html: str) -> list[dict[str, Any]]:
    s = _WuScan()
    s.feed(html)
    s.close()
    return s.claims


LINK_TEXT_RE = re.compile(r"^(.+), (\d{4}-\d{2}-\d{2})$")


def check_update_claims(rel: str, html: str) -> list[str]:
    fails: list[str] = []
    for c in scan_update_claims(html):
        where = f"{rel} [{c['item'] or 'wu-claim'}]"
        if c["label"] not in UPDATE_LABELS:
            fails.append(f"{where}: label {c['label']!r} is not one of {', '.join(UPDATE_LABELS)}")
            continue
        if c["label"] not in "".join(c["badges"]):
            fails.append(f"{where}: the {c['label']} label is not shown on the page")
        links = c["links"]
        if not links:
            fails.append(f"{where}: item has no source link")
        for link in links:
            href = link["href"]
            if not re.match(r"^https?://[^/\s]+", href):
                fails.append(f"{where}: source link is not http(s)")
            text = "".join(link["text"]).strip()
            m = LINK_TEXT_RE.match(text)
            if not m:
                fails.append(f"{where}: source link text must be 'outlet, date'")
        if not any(DATE_RE.match(d or "") for d in c["dates"]):
            fails.append(f"{where}: item has no date")
    return fails


def check_updates_coverage(out: Path, weeks: list[dict[str, Any]]) -> list[str]:
    fails: list[str] = []
    index = out / UPDATES_REL
    if not index.is_file():
        return [f"{UPDATES_REL} is missing"]
    index_html = index.read_text(encoding="utf-8")
    if UPDATES_HEADING not in index_html:
        fails.append(f"{UPDATES_REL}: heading {UPDATES_HEADING!r} is missing")
    expected: dict[str, str] = {}
    for w in weeks:
        rel = week_rel(w)
        if f'href="{week_path(w)}"' not in index_html:
            fails.append(f"{UPDATES_REL}: week {w.get('id')} is not linked")
        page = out / rel
        if not page.is_file():
            fails.append(f"{rel} is missing")
            continue
        rendered = {c["item"] for c in scan_update_claims(page.read_text(encoding="utf-8"))}
        want = {f"{week_key(w)}:{it['id']}" for it in w.get("items") or []}
        for fid in sorted(want - rendered):
            fails.append(f"{rel}: item {fid} is not rendered")
        for fid in sorted(rendered - want):
            fails.append(f"{rel}: rendered item {fid} has no data behind it")
        expected[rel] = str(w.get("id"))
    updates_dir = out / "updates"
    if updates_dir.is_dir():
        for p in sorted(updates_dir.rglob("*.html")):
            rel = str(p.relative_to(out))
            if rel != UPDATES_REL and rel not in expected:
                fails.append(f"{rel}: updates page has no data behind it")
    home = out / "index.html"
    if home.is_file() and f'href="{UPDATES_PATH}"' not in home.read_text(encoding="utf-8"):
        fails.append("index.html: home page does not link to /updates/")
    return fails
