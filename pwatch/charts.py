"""CoalitionWatch charts (CHG-PW-041): static SVGs drawn from the committed CoalitionWatch data.

Five charts, each making one point with a plain-language headline, a one-line source note with dated
links, and alt text (`<title>` and `<desc>`). The module reads only `data/coalitions/coalitions.json`
and `data/coalitions/scorecard.json` through the existing loaders and adds no new facts: every number
on a chart is read from, or counted from, those two files. The headlines are built from the same data,
so they change when the data changes.

Each drawn mark carries `data-*` attributes with the value it shows, so a test can read the numbers back
out of the SVG and compare them with the source JSON. The charts are not part of the public site build;
nothing in the site code imports this module. Standard library only.

    python -m pwatch.charts OUTPUT_DIR
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape, quoteattr

from pwatch.coalitions import METRO_IDS, load_coalitions
from pwatch.scorecard import PAY_CAVEAT, load_scorecard

WIDTH = 960
MARGIN = 40
OVER_SHARE_PCT = 30.0

INK = "#22303c"
INK_SOFT = "#5b6874"
PAPER = "#f7f3ea"
RULE = "#c9c0ad"
TEAL = "#0f6b6b"
BRICK = "#a8453a"
GREY = "#aab2b9"
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "'Segoe UI', Helvetica, Arial, sans-serif"

# A fixed, colour-blind-friendly set. Every coloured mark also carries its party name or a word.
PARTY_COLOURS = {
    "DA": "#0f6b6b",
    "ANC": "#a8453a",
    "ActionSA": "#3d5a98",
    "MK": "#6b4c9a",
    "EFF": "#c28a14",
    "IFP": "#5a8f3d",
    "UDM": "#8c5a2b",
    "ACDP": "#2f8fb5",
    "FF Plus": "#6f7a85",
}
OTHER_COLOUR = GREY

OFFICE_ORDER = ("executive_mayor", "deputy_mayor", "speaker", "chief_whip")
OFFICE_TITLES = {
    "executive_mayor": "Executive mayor",
    "deputy_mayor": "Deputy mayor",
    "speaker": "Speaker",
    "chief_whip": "Chief whip",
}
PAY_ROLE_TITLES = {
    "executive_mayor": "Executive mayor",
    "speaker_or_deputy_executive_mayor": "Speaker or deputy mayor",
    "chief_whip_or_mmc": "Chief whip, mayoral committee member or subcouncil chair",
    "oversight_committee_chairperson": "Oversight committee chair",
    "ordinary_councillor": "Ordinary councillor",
}
NUMBER_WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def words(n: int) -> str:
    return NUMBER_WORDS[n] if 0 <= n < len(NUMBER_WORDS) else str(n)


def count_of(n: int, total: int) -> str:
    """'all eight', 'six of the eight', 'none of the eight'."""
    if n == total:
        return f"all {words(total)}"
    if n == 0:
        return f"none of the {words(total)}"
    return f"{words(n)} of the {words(total)}"


def rand(n: int) -> str:
    return f"R{n:,}"


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def _wrap(text: str, width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


def _text_colour(fill: str) -> str:
    r, g, b = (int(fill[i : i + 2], 16) for i in (1, 3, 5))
    return INK if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


@dataclass
class Chart:
    id: str
    headline: str
    alt: str
    svg: str


def name_of(metro: dict[str, Any]) -> str:
    """Short metro name for labels: 'City of Cape Town' becomes 'Cape Town'."""
    return metro["name"].replace("City of ", "").replace("Metropolitan Municipality", "").replace(" Municipality", "").strip()


class _Ctx:
    """The two source documents plus the lookups the charts share."""

    def __init__(self, coal: dict[str, Any], score: dict[str, Any]) -> None:
        self.coal = coal
        self.score = score
        self.metros = {m["id"]: m for m in coal["metros"]}
        self.score_metros = {m["id"]: m for m in score["metros"]}
        self.ids = [i for i in METRO_IDS if i in self.metros]
        self.n = len(self.ids)

    def name(self, mid: str) -> str:
        return name_of(self.metros[mid])

    def as_of_line(self) -> str:
        return (
            f"Data as of {long_date(self.coal['as_of'])} (coalitions) and {long_date(self.score['as_of'])} (scorecard). "
            "Public offices only. E&OE. Corrections: privacy@grokforum.site"
        )


# ---------------------------------------------------------------- frame

def _link(text: str, url: str) -> str:
    return f"<a href={quoteattr(url)} target=\"_blank\" rel=\"noopener\"><tspan fill=\"{TEAL}\" text-decoration=\"underline\">{escape(text)}</tspan></a>"


def _frame(ctx: _Ctx, cid: str, number: int, total: int, headline: str, sub: str, alt: str,
           body: list[str], body_h: int, body_top_fn: int, source_parts: list[str]) -> str:
    """Wrap a chart body in the shared page: rules, kicker, headline, subhead, source line, footer."""
    height = body_top_fn + body_h + 96
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" '
        f'role="img" aria-labelledby="{cid}-title {cid}-desc" data-chart={quoteattr(cid)}>',
        f'<title id="{cid}-title">{escape(headline)}</title>',
        f'<desc id="{cid}-desc">{escape(alt)}</desc>',
        f'<rect width="{WIDTH}" height="{height}" fill="{PAPER}"/>',
        f'<line x1="{MARGIN}" y1="26" x2="{WIDTH - MARGIN}" y2="26" stroke="{INK}" stroke-width="4"/>',
        f'<line x1="{MARGIN}" y1="32" x2="{WIDTH - MARGIN}" y2="32" stroke="{INK}" stroke-width="1"/>',
        f'<text x="{MARGIN}" y="54" font-family="{SANS}" font-size="11" letter-spacing="2" fill="{INK_SOFT}">'
        f"POLITICIANWATCH SA · COALITIONWATCH · CHART {number} OF {total}</text>",
    ]
    y = 92
    for line in _wrap(headline, 58):
        out.append(f'<text x="{MARGIN}" y="{y}" font-family="{SERIF}" font-size="28" font-weight="bold" fill="{INK}" data-role="headline">{escape(line)}</text>')
        y += 34
    for n, line in enumerate(_wrap(sub, 125)):
        out.append(f'<text x="{MARGIN}" y="{y - 6 + n * 19}" font-family="{SANS}" font-size="14" fill="{INK_SOFT}" data-role="subhead">{escape(line)}</text>')
    out.extend(body)
    foot = body_top_fn + body_h + 24
    out.append(f'<line x1="{MARGIN}" y1="{foot - 14}" x2="{WIDTH - MARGIN}" y2="{foot - 14}" stroke="{RULE}" stroke-width="1"/>')
    out.append(f'<text x="{MARGIN}" y="{foot + 6}" font-family="{SANS}" font-size="11" fill="{INK}" data-role="source">{"".join(source_parts)}</text>')
    out.append(f'<text x="{MARGIN}" y="{foot + 30}" font-family="{SANS}" font-size="10.5" fill="{INK_SOFT}" data-role="footer">{escape(ctx.as_of_line())}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _head_height(headline: str, sub: str = "") -> int:
    """y where the body may start, given the number of headline and subtitle lines."""
    return 92 + 34 * (len(_wrap(headline, 58)) - 1) + 52 + 19 * (len(_wrap(sub, 125)) - 1)


def _iec_source(ctx: _Ctx) -> list[str]:
    """Source note for charts built from the IEC seat calculations: one dated link per metro."""
    printed = sorted({ctx.metros[i]["council"]["printed_on"] for i in ctx.ids})
    when = long_date(printed[0]) if len(printed) == 1 else f"{long_date(printed[0])} to {long_date(printed[-1])}"
    parts = [f"Source: IEC seat calculation detail, printed {escape(when)}: "]
    links = []
    for i in ctx.ids:
        url = ctx.metros[i]["council"]["sources"][0]["source_url"]
        links.append(_link(i, url))
    parts.append(" · ".join(links))
    return parts


# ---------------------------------------------------------------- chart 1: DA vote share

def chart_da_vote_share(ctx: _Ctx) -> Chart:
    rows = sorted(
        ((i, ctx.score_metros[i]["results"]["da_share_pct"]) for i in ctx.ids), key=lambda r: (-r[1], r[0])
    )
    over = [i for i, v in rows if v > OVER_SHARE_PCT]
    headline = f"The DA won more than 30% of the votes in {count_of(len(over), ctx.n)} metros"
    sub = (
        "DA share of valid votes in the 4 November 2026 council elections, by metro. "
        "Ward and PR ballots combined, votes for parties only. Teal: above 30%. Grey: not above 30%."
    )
    alt = (
        f"Horizontal bar chart of the DA's share of valid votes in each of {words(ctx.n)} metros, with a dashed line at 30%. "
        + "; ".join(f"{ctx.name(i)} {v:.2f}%" for i, v in rows)
        + f". {len(over)} of {ctx.n} are above 30%: " + ", ".join(ctx.name(i) for i, _ in rows if i in over) + "."
    )
    top = _head_height(headline, sub) + 18
    x0, x1, vmax = 190, 740, 60.0
    scale = (x1 - x0) / vmax
    row_h = 38
    body: list[str] = []
    for tick in range(0, 61, 10):
        x = x0 + tick * scale
        body.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + row_h * len(rows) + 4}" stroke="{RULE}" stroke-width="0.8"/>')
        body.append(f'<text x="{x:.1f}" y="{top + row_h * len(rows) + 22}" text-anchor="middle" font-family="{SANS}" font-size="11" fill="{INK_SOFT}">{tick}%</text>')
    xl = x0 + OVER_SHARE_PCT * scale
    body.append(
        f'<line class="threshold" data-value="{OVER_SHARE_PCT:g}" x1="{xl:.1f}" y1="{top - 8}" x2="{xl:.1f}" y2="{top + row_h * len(rows)}" stroke="{INK}" stroke-width="1.6" stroke-dasharray="6 4"/>'
    )
    body.append(f'<text x="{xl:.1f}" y="{top - 14}" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="bold" fill="{INK}">30%</text>')
    for k, (i, v) in enumerate(rows):
        y = top + k * row_h + 6
        fill = TEAL if v > OVER_SHARE_PCT else GREY
        body.append(f'<text x="{x0 - 12}" y="{y + 18}" text-anchor="end" font-family="{SANS}" font-size="14" fill="{INK}">{escape(ctx.name(i))}</text>')
        body.append(
            f'<rect class="bar" data-metro="{i}" data-value="{v}" x="{x0}" y="{y}" width="{v * scale:.2f}" height="24" fill="{fill}"/>'
        )
        lab = f"{x0 + v * scale + 8:.1f}"
        body.append(
            f'<text x="{lab}" y="{y + 17}" font-family="{SANS}" font-size="14" font-weight="bold" fill="{PAPER}" '
            f'stroke="{PAPER}" stroke-width="5" aria-hidden="true">{v:.2f}%</text>'
        )
        body.append(
            f'<text x="{lab}" y="{y + 17}" font-family="{SANS}" font-size="14" font-weight="bold" fill="{INK}">{v:.2f}%</text>'
        )
    body_h = row_h * len(rows) + 36
    return Chart("da-vote-share", headline, alt, _frame(
        ctx, "da-vote-share", 1, 5, headline, sub, alt, body, body_h, top, _iec_source(ctx)))


# ---------------------------------------------------------------- chart 2: the claim check

def chart_da_claim(ctx: _Ctx) -> Chart:
    parts = (("top_three", "Top three\nby seats"), ("over_30_percent", "Over 30%\nof votes"), ("no_da_mayor", "No DA\nmayor"))
    verdicts = {i: ctx.score_metros[i]["verdict"] for i in ctx.ids}
    top3 = [i for i in ctx.ids if verdicts[i]["top_three"]]
    mayors = [i for i in ctx.ids if not verdicts[i]["no_da_mayor"]]
    holds = [i for i in ctx.ids if verdicts[i]["claim_holds"]]
    headline = (
        f"The DA finished in the top three in {count_of(len(top3), ctx.n)} metros and holds the mayoralty in "
        f"{words(len(mayors))}"
    )
    sub = (
        f"Claim checked: top three, over 30% of votes, no executive mayor. It holds in {words(len(holds))} metros "
        f"and fails in {words(ctx.n - len(holds))}."
    )
    alt = (
        f"Grid of {words(ctx.n)} metros against three parts of a claim about the DA, with a Yes or No in each cell. "
        + " ".join(
            f"{ctx.name(i)}: top three {'yes' if verdicts[i]['top_three'] else 'no'}, "
            f"over 30% {'yes' if verdicts[i]['over_30_percent'] else 'no'}, "
            f"no DA mayor {'yes' if verdicts[i]['no_da_mayor'] else 'no'}, claim {'holds' if verdicts[i]['claim_holds'] else 'fails'}."
            for i in ctx.ids
        )
    )
    top = _head_height(headline, sub) + 36
    x0, cw, gap, row_h = 190, 104, 6, 40
    cols = [*parts, ("claim_holds", "Whole claim")]
    body: list[str] = []
    for c, (key, label) in enumerate(cols):
        cx = x0 + c * (cw + gap) + cw / 2
        for ln, line in enumerate(label.split("\n")):
            body.append(f'<text x="{cx:.1f}" y="{top - 30 + ln * 15}" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="bold" fill="{INK}">{escape(line)}</text>')
    mx = x0 + len(cols) * (cw + gap) + 14
    body.append(f'<text x="{mx}" y="{top - 15}" font-family="{SANS}" font-size="12" font-weight="bold" fill="{INK}">DA share · executive mayor</text>')
    for r, i in enumerate(ctx.ids):
        y = top + r * row_h
        res = ctx.score_metros[i]["results"]
        mayor = ctx.score_metros[i]["executive_mayor"]
        body.append(f'<text x="{x0 - 12}" y="{y + 24}" text-anchor="end" font-family="{SANS}" font-size="14" fill="{INK}">{escape(ctx.name(i))}</text>')
        for c, (key, _label) in enumerate(cols):
            ok = bool(verdicts[i][key])
            word = ("Holds" if ok else "Fails") if key == "claim_holds" else ("Yes" if ok else "No")
            fill = "#d7e8e6" if ok else "#f1d9d4"
            stroke = TEAL if ok else BRICK
            x = x0 + c * (cw + gap)
            body.append(
                f'<rect class="cell" data-metro="{i}" data-part="{key}" data-value="{"true" if ok else "false"}" x="{x}" y="{y + 3}" width="{cw}" height="{row_h - 8}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{2.2 if key == "claim_holds" else 1}"/>'
            )
            body.append(
                f'<text x="{x + cw / 2}" y="{y + 25}" text-anchor="middle" font-family="{SANS}" font-size="14" '
                f'font-weight="{"bold" if key == "claim_holds" else "normal"}" fill="{INK}">{word}</text>'
            )
        body.append(
            f'<text x="{mx}" y="{y + 24}" font-family="{SANS}" font-size="13" fill="{INK}">{res["da_share_pct"]:.2f}% · '
            f'{escape(mayor["party"])}</text>'
        )
    body_h = row_h * len(ctx.ids) + 12 + (top - _head_height(headline, sub)) - 36
    source = _iec_source(ctx)
    source[-1] += f" · Executive mayors: CoalitionWatch register, as of {escape(long_date(ctx.coal['as_of']))}"
    return Chart("da-claim-check", headline, alt, _frame(
        ctx, "da-claim-check", 2, 5, headline, sub, alt, body, body_h, top, source))


# ---------------------------------------------------------------- chart 3: seats and majorities

def _seat_segments(council: dict[str, Any]) -> list[tuple[str, int]]:
    segs = sorted(((s["party"], s["seats"]) for s in council["seats"]), key=lambda p: (-p[1], p[0]))
    if council["other_seats"]:
        segs.append(("Other parties", council["other_seats"]))
    return segs


def chart_majority(ctx: _Ctx) -> Chart:
    info = {}
    for i in ctx.ids:
        c = ctx.metros[i]["council"]
        lead, lead_seats = max(((s["party"], s["seats"]) for s in c["seats"]), key=lambda p: p[1])
        info[i] = {"size": c["size"], "majority": c["majority"], "lead": lead, "lead_seats": lead_seats}
    winners = [i for i in ctx.ids if info[i]["lead_seats"] >= info[i]["majority"]]
    if len(winners) == 1:
        w = winners[0]
        headline = f"Only one metro council has a party with a majority of the seats: {ctx.name(w)}"
    elif not winners:
        headline = f"No metro council has a party with a majority of the seats"
    else:
        headline = f"A party holds a majority of the seats in {words(len(winners))} of the {words(ctx.n)} metro councils"
    sub = "Council seats by party. The tick on each bar marks the seats needed for a majority. Unlabelled segments are smaller parties."
    alt = (
        f"Stacked bars of council seats by party in {words(ctx.n)} metros, each with a tick at the majority line. "
        + " ".join(
            f"{ctx.name(i)}: largest party {info[i]['lead']} with {info[i]['lead_seats']} of {info[i]['size']} seats, majority is {info[i]['majority']}."
            for i in ctx.ids
        )
        + (f" Only {ctx.name(winners[0])} has a party at or above the majority line." if len(winners) == 1 else "")
    )
    top = _head_height(headline, sub) + 6
    x0, bw, row_h = 150, 520, 44
    body: list[str] = []
    for r, i in enumerate(ctx.ids):
        y = top + r * row_h
        c = ctx.metros[i]["council"]
        body.append(f'<text x="{x0 - 12}" y="{y + 20}" text-anchor="end" font-family="{SANS}" font-size="14" fill="{INK}">{escape(ctx.name(i))}</text>')
        x = float(x0)
        labels: list[str] = []
        for party, seats in _seat_segments(c):
            w = seats / c["size"] * bw
            fill = PARTY_COLOURS.get(party, OTHER_COLOUR)
            body.append(
                f'<rect class="seg" data-metro="{i}" data-party={quoteattr(party)} data-value="{seats}" x="{x:.2f}" y="{y}" width="{w:.2f}" height="28" '
                f'fill="{fill}" stroke="{PAPER}" stroke-width="1"/>'
            )
            if w >= 44:
                labels.append(
                    f'<text x="{x + w / 2:.1f}" y="{y + 19}" text-anchor="middle" font-family="{SANS}" font-size="11.5" fill="{_text_colour(fill)}">'
                    f'{escape(party if party != "Other parties" else "Other")} {seats}</text>'
                )
            x += w
        mx = x0 + c["majority"] / c["size"] * bw
        body.append(
            f'<line class="majority" data-metro="{i}" data-value="{c["majority"]}" x1="{mx:.2f}" y1="{y - 5}" x2="{mx:.2f}" y2="{y + 33}" stroke="{INK}" stroke-width="2.4"/>'
        )
        body.extend(labels)
        lead = info[i]
        body.append(
            f'<text x="{x0 + bw + 14}" y="{y + 19}" font-family="{SANS}" font-size="12.5" fill="{INK}">'
            f'<tspan font-weight="bold">{escape(lead["lead"])} {lead["lead_seats"]}</tspan> of {lead["size"]} · majority {lead["majority"]}</text>'
        )
    body_h = row_h * len(ctx.ids) + 10 + (top - _head_height(headline, sub))
    return Chart("seats-and-majority", headline, alt, _frame(
        ctx, "seats-and-majority", 3, 5, headline, sub, alt, body, body_h, top, _iec_source(ctx)))


# ---------------------------------------------------------------- chart 4: top offices by party

def office_table(ctx: _Ctx) -> dict[str, dict[str, dict[str, Any]]]:
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for i in ctx.ids:
        out[i] = {o["office"]: o for o in ctx.metros[i]["office_bearers"]}
    return out


UNSETTLED_LABELS = ("Alleged", "Disputed")


def party_counts(ctx: _Ctx) -> tuple[list[tuple[str, int]], list[tuple[str, int]], int]:
    """Returns (established counts by party, alleged or disputed counts by party, not established count)."""
    table = office_table(ctx)
    est: dict[str, int] = {}
    unsettled: dict[str, int] = {}
    blank = 0
    for i in ctx.ids:
        for off in OFFICE_ORDER:
            o = table[i].get(off, {})
            p, label = o.get("party"), o.get("label")
            if not p or label == "Not established":
                blank += 1
            elif label in UNSETTLED_LABELS:
                unsettled[p] = unsettled.get(p, 0) + 1
            else:
                est[p] = est.get(p, 0) + 1
    key = lambda kv: (-kv[1], kv[0])
    return sorted(est.items(), key=key), sorted(unsettled.items(), key=key), blank


def chart_offices(ctx: _Ctx) -> Chart:
    table = office_table(ctx)
    counts, unsettled, blank = party_counts(ctx)
    est_total = sum(n for _p, n in counts)
    more = sum(n for _p, n in unsettled)
    lead, second = counts[0], counts[1]
    headline = (
        f"Of the {est_total} established top council offices, the {lead[0]} holds {lead[1]} and the {second[0]} holds {second[1]}"
    )
    more_text = (
        f"{words(more).capitalize()} more {'is' if more == 1 else 'are'} alleged or disputed"
        + (": " + ", ".join(f"{p} {n}" for p, n in unsettled) if unsettled else "")
        + "."
    )
    sub = (
        f"Executive mayor, deputy mayor, speaker and chief whip in each metro, as held by party. {more_text} "
        f"{blank} not established."
    )
    alt = (
        f"Grid of {words(ctx.n)} metros by four offices, each cell naming the party of the office-holder. "
        + " ".join(
            f"{ctx.name(i)}: "
            + ", ".join(f"{OFFICE_TITLES[o].lower()} {table[i][o]['party'] or 'not established'}" for o in OFFICE_ORDER)
            + "."
            for i in ctx.ids
        )
        + " Established offices by party: " + ", ".join(f"{p} {n}" for p, n in counts) + "."
        + " Alleged or disputed: " + (", ".join(f"{p} {n}" for p, n in unsettled) or "none") + "."
        + f" Not established: {blank}."
    )
    top = _head_height(headline, sub) + 36
    x0, cw, gap, row_h = 150, 185, 6, 36
    body: list[str] = []
    for c, off in enumerate(OFFICE_ORDER):
        body.append(f'<text x="{x0 + c * (cw + gap) + cw / 2}" y="{top - 14}" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="bold" fill="{INK}">{OFFICE_TITLES[off]}</text>')
    for r, i in enumerate(ctx.ids):
        y = top + r * row_h
        body.append(f'<text x="{x0 - 12}" y="{y + 23}" text-anchor="end" font-family="{SANS}" font-size="14" fill="{INK}">{escape(ctx.name(i))}</text>')
        for c, off in enumerate(OFFICE_ORDER):
            o = table[i][off]
            party, label = o["party"], o["label"]
            x = x0 + c * (cw + gap)
            if party:
                fill = PARTY_COLOURS.get(party, OTHER_COLOUR)
                dash = ' stroke-dasharray="5 3" stroke="%s" stroke-width="2.2"' % INK if label in ("Alleged", "Disputed") else f' stroke="{PAPER}" stroke-width="1"'
                body.append(
                    f'<rect class="office" data-metro="{i}" data-office="{off}" data-party={quoteattr(party)} data-label={quoteattr(label)} x="{x}" y="{y + 2}" width="{cw}" height="{row_h - 6}" fill="{fill}"{dash}/>'
                )
                tag = f"{party}" + (f" ({label})" if label in ("Alleged", "Disputed") else "")
                body.append(f'<text x="{x + cw / 2}" y="{y + 24}" text-anchor="middle" font-family="{SANS}" font-size="13" fill="{_text_colour(fill)}">{escape(tag)}</text>')
            else:
                body.append(
                    f'<rect class="office" data-metro="{i}" data-office="{off}" data-party="" data-label={quoteattr(label)} x="{x}" y="{y + 2}" width="{cw}" height="{row_h - 6}" fill="none" stroke="{INK_SOFT}" stroke-width="1" stroke-dasharray="2 3"/>'
                )
                body.append(f'<text x="{x + cw / 2}" y="{y + 24}" text-anchor="middle" font-family="{SANS}" font-size="12" font-style="italic" fill="{INK_SOFT}">not established</text>')
    y_sum = top + row_h * len(ctx.ids) + 24
    body.append(
        f'<text x="{MARGIN}" y="{y_sum}" font-family="{SANS}" font-size="13" fill="{INK}" data-role="counts"><tspan font-weight="bold">Established, by party: </tspan>'
        + escape(
            " · ".join(f"{p} {n}" for p, n in counts)
            + "  |  Alleged or disputed: "
            + (" · ".join(f"{p} {n}" for p, n in unsettled) or "none")
            + f"  |  Not established: {blank}"
        )
        + "</text>"
    )
    body_h = row_h * len(ctx.ids) + 40 + (top - _head_height(headline, sub))
    src: list[str] = [f"Source: register as of {escape(long_date(ctx.coal['as_of']))}; one 2026 report per metro: "]
    links = []
    for i in ctx.ids:
        s = ctx.metros[i]["coalition"]["sources"][0]
        links.append(_link(f"{i} {long_date(s['source_date'])[:-5]}", s["source_url"]))
    src.append(" · ".join(links))
    return Chart("top-offices-by-party", headline, alt, _frame(
        ctx, "top-offices-by-party", 4, 5, headline, sub, alt, body, body_h, top, src))


# ---------------------------------------------------------------- chart 5: pay upper limits

def chart_pay(ctx: _Ctx) -> Chart:
    pay = ctx.score["pay"]
    roles = {r["role"]: r for r in pay["roles"]}
    mayor, ordinary = roles["executive_mayor"], roles["ordinary_councillor"]
    headline = (
        f"The upper limit for the top council grade (Grade {pay['grade']}) is {rand(mayor['full_time_rand'])} a year for an executive mayor "
        f"and {rand(ordinary['part_time_rand'])} for an ordinary councillor"
    )
    sub = (
        f"{PAY_CAVEAT} Applies only to a council graded {pay['grade']}; no metro's grade is recorded here. "
        "Annual package, 2026/27."
    )
    alt = (
        f"Paired bars of the legal upper limits on annual pay for five council offices at Grade {pay['grade']}. "
        + " ".join(
            f"{PAY_ROLE_TITLES[r['role']]}: full-time "
            + (rand(r["full_time_rand"]) if r["full_time_rand"] else "no limit set")
            + f", part-time {rand(r['part_time_rand'])}."
            for r in pay["roles"]
        )
        + f" {PAY_CAVEAT} These limits apply only to a council graded {pay['grade']}; no metro's grade is recorded here."
    )
    top = _head_height(headline, sub) + 30
    x0, x1, vmax, row_h = 270, 700, 1_800_000, 66
    scale = (x1 - x0) / vmax
    body: list[str] = []
    body.append(f'<rect x="{x0}" y="{top - 26}" width="14" height="10" fill="{INK}"/><text x="{x0 + 20}" y="{top - 17}" font-family="{SANS}" font-size="12" fill="{INK}">Full-time limit</text>')
    body.append(f'<rect x="{x0 + 130}" y="{top - 26}" width="14" height="10" fill="{TEAL}"/><text x="{x0 + 150}" y="{top - 17}" font-family="{SANS}" font-size="12" fill="{INK}">Part-time limit</text>')
    for k, r in enumerate(pay["roles"]):
        y = top + k * row_h
        for ln, line in enumerate(_wrap(PAY_ROLE_TITLES[r["role"]], 30)):
            body.append(f'<text x="{x0 - 12}" y="{y + 20 + ln * 15}" text-anchor="end" font-family="{SANS}" font-size="13" fill="{INK}">{escape(line)}</text>')
        for j, (key, fill, label) in enumerate((("full_time_rand", INK, "full_time"), ("part_time_rand", TEAL, "part_time"))):
            v = r[key]
            by = y + j * 27
            if v:
                body.append(f'<rect class="bar" data-role={quoteattr(r["role"])} data-kind="{label}" data-value="{v}" x="{x0}" y="{by + 4}" width="{v * scale:.2f}" height="21" fill="{fill}"/>')
                body.append(f'<text x="{x0 + v * scale + 8:.1f}" y="{by + 20}" font-family="{SANS}" font-size="13" font-weight="bold" fill="{INK}">up to {rand(v)}</text>')
            else:
                body.append(f'<text x="{x0 + 6}" y="{by + 20}" font-family="{SANS}" font-size="12.5" font-style="italic" fill="{INK_SOFT}" data-role-none="{r["role"]}">no full-time limit set</text>')
    body.append(f'<line x1="{x0}" y1="{top - 4}" x2="{x0}" y2="{top + row_h * len(pay["roles"]) - 8}" stroke="{INK}" stroke-width="1.2"/>')
    body_h = row_h * len(pay["roles"]) + (top - _head_height(headline, sub))
    src_url = pay["sources"][0]["source_url"]
    src = [
        f"Source: Government Gazette No. {escape(pay['gazette_number'])}, Notice {escape(pay['notice_number'])}, "
        f"{escape(long_date(pay['gazette_date']))}, effective {escape(long_date(pay['effective_from']))}: ",
        _link("notice (Gazette copy)", src_url),
    ]
    return Chart("pay-upper-limits", headline, alt, _frame(
        ctx, "pay-upper-limits", 5, 5, headline, sub, alt, body, body_h, top, src))


# ---------------------------------------------------------------- entry points

CHART_BUILDERS = (chart_da_vote_share, chart_da_claim, chart_majority, chart_offices, chart_pay)


def build_charts(coal: dict[str, Any] | None = None, score: dict[str, Any] | None = None) -> list[Chart]:
    ctx = _Ctx(coal if coal is not None else load_coalitions(), score if score is not None else load_scorecard())
    return [b(ctx) for b in CHART_BUILDERS]


def write_charts(out_dir: Path, charts: list[Chart] | None = None) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for ch in charts or build_charts():
        p = out_dir / f"{ch.id}.svg"
        p.write_text(ch.svg, encoding="utf-8")
        paths.append(p)
    return paths


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m pwatch.charts OUTPUT_DIR", file=sys.stderr)
        return 2
    for p in write_charts(Path(args[0])):
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
