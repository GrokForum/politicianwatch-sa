"""CHG-PW-041: CoalitionWatch charts. Every number on a chart must match the source JSON."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from pwatch import charts as ch
from pwatch.coalitions import BOX_PATH_RE, METRO_IDS, load_coalitions
from pwatch.scorecard import PAY_CAVEAT, load_scorecard
from pwatch.settings import REPO_ROOT

SVG = "{http://www.w3.org/2000/svg}"
COAL_PATH = REPO_ROOT / "data" / "coalitions" / "coalitions.json"
SNAPSHOT_DIR = REPO_ROOT / "docs" / "charts" / "coalitionwatch"
EXPECTED_IDS = ["da-vote-share", "da-claim-check", "seats-and-majority", "top-offices-by-party", "pay-upper-limits"]


@pytest.fixture(scope="module")
def coal() -> dict[str, Any]:
    return load_coalitions()


@pytest.fixture(scope="module")
def score() -> dict[str, Any]:
    return load_scorecard()


@pytest.fixture(scope="module")
def built(coal, score) -> dict[str, ch.Chart]:
    return {c.id: c for c in ch.build_charts(coal, score)}


def root(chart: ch.Chart) -> ET.Element:
    return ET.fromstring(chart.svg)


def marks(chart: ch.Chart, cls: str) -> list[ET.Element]:
    r = root(chart)
    return [e for tag in ("rect", "line") for e in r.iter(f"{SVG}{tag}") if e.get("class") == cls]


def texts(chart: ch.Chart) -> list[str]:
    return ["".join(e.itertext()) for e in root(chart).iter(f"{SVG}text")]


# ---------------------------------------------------------------- shape and accessibility

def test_five_charts_in_order(built):
    assert list(built) == EXPECTED_IDS


@pytest.mark.parametrize("cid", EXPECTED_IDS)
def test_each_chart_is_well_formed_with_headline_and_alt_text(built, cid):
    chart = built[cid]
    r = root(chart)
    assert r.tag == f"{SVG}svg"
    assert r.get("role") == "img"
    title = r.find(f"{SVG}title")
    desc = r.find(f"{SVG}desc")
    assert title is not None and desc is not None
    assert r.get("aria-labelledby") == f"{title.get('id')} {desc.get('id')}"
    assert title.text == chart.headline
    assert len(desc.text) > 80
    # The visible headline is the title, wrapped over lines.
    visible = " ".join(
        "".join(e.itertext()) for e in r.iter(f"{SVG}text") if e.get("data-role") == "headline"
    )
    assert visible == chart.headline
    # A finding, not a question or a label.
    assert "?" not in chart.headline and len(chart.headline.split()) >= 8


@pytest.mark.parametrize("cid", EXPECTED_IDS)
def test_each_chart_has_one_source_line_with_dated_links_and_a_footer(built, cid):
    r = root(built[cid])
    src = [e for e in r.iter(f"{SVG}text") if e.get("data-role") == "source"]
    assert len(src) == 1
    line = "".join(src[0].itertext())
    assert line.startswith("Source:")
    assert re.search(r"20\d\d", line), "a source note carries a date"
    links = [a.get("href") for a in src[0].iter(f"{SVG}a")]
    assert links and all(u.startswith("https://") for u in links)
    foot = [e for e in r.iter(f"{SVG}text") if e.get("data-role") == "footer"]
    assert len(foot) == 1 and "E&OE" in "".join(foot[0].itertext())


def all_source_urls(coal, score) -> set[str]:
    urls: set[str] = set()

    def walk(o):
        if isinstance(o, dict):
            if "source_url" in o:
                urls.add(o["source_url"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(coal)
    walk(score)
    return urls


def test_every_link_is_a_source_url_already_in_the_data(built, coal, score):
    known = all_source_urls(coal, score)
    seen = set()
    for chart in built.values():
        for a in root(chart).iter(f"{SVG}a"):
            seen.add(a.get("href"))
    assert seen and seen <= known


def test_iec_links_cover_all_eight_metros(built, coal):
    for cid in ("da-vote-share", "da-claim-check", "seats-and-majority"):
        hrefs = [a.get("href") for a in root(built[cid]).iter(f"{SVG}a")]
        want = [m["council"]["sources"][0]["source_url"] for m in coal["metros"]]
        assert hrefs[: len(want)] == want
        assert all("results.elections.org.za" in h for h in hrefs[: len(want)])


# ---------------------------------------------------------------- chart 1: DA share

def test_da_vote_share_bars_match_the_scorecard(built, score):
    chart = built["da-vote-share"]
    bars = marks(chart, "bar")
    assert len(bars) == 8
    want = {m["id"]: m["results"]["da_share_pct"] for m in score["metros"]}
    got = {b.get("data-metro"): float(b.get("data-value")) for b in bars}
    assert got == want
    # Width is proportional to the value: same ratio for every bar.
    ratios = {round(float(b.get("width")) / float(b.get("data-value")), 3) for b in bars}
    assert len(ratios) == 1
    # The threshold line sits at 30% on the same scale.
    line = marks(chart, "threshold")[0]
    x0 = float(bars[0].get("x"))
    assert float(line.get("data-value")) == 30.0
    assert abs(float(line.get("x1")) - (x0 + 30.0 * next(iter(ratios)))) < 0.2
    # Each value is printed on the chart.
    printed = texts(chart)
    for v in want.values():
        assert f"{v:.2f}%" in printed
    # Sorted, highest first.
    vals = [float(b.get("data-value")) for b in bars]
    assert vals == sorted(vals, reverse=True)


def test_da_vote_share_headline_count_matches_data(built, score):
    n = sum(1 for m in score["metros"] if m["results"]["da_share_pct"] > 30)
    assert n == 6
    assert built["da-vote-share"].headline == "The DA won more than 30% of the votes in six of the eight metros"


# ---------------------------------------------------------------- chart 2: claim check

def test_claim_cells_match_the_scorecard_verdicts(built, score):
    chart = built["da-claim-check"]
    cells = marks(chart, "cell")
    assert len(cells) == 8 * 4
    for c in cells:
        m = next(x for x in score["metros"] if x["id"] == c.get("data-metro"))
        key = c.get("data-part")
        assert (c.get("data-value") == "true") is bool(m["verdict"][key])
    holds = [m["id"] for m in score["metros"] if m["verdict"]["claim_holds"]]
    assert sorted(holds) == sorted(score["claim_check"]["summary"]["claim_holds"])
    printed = texts(chart)
    assert printed.count("Holds") == len(holds) == 4
    assert printed.count("Fails") == 4


def test_claim_headline_and_rows_match_data(built, score, coal):
    chart = built["da-claim-check"]
    assert chart.headline == "The DA finished in the top three in all eight metros and holds the mayoralty in two"
    summ = score["claim_check"]["summary"]
    assert len(summ["top_three"]) == 8
    assert [f["metro"] for f in summ["claim_fails"] if f["part"] == "no_da_mayor"] == ["CPT", "NMB"]
    mayors = {m["id"]: m["executive_mayor"]["party"] for m in score["metros"]}
    printed = texts(chart)
    for m in score["metros"]:
        assert f"{m['results']['da_share_pct']:.2f}% · {mayors[m['id']]}" in printed


# ---------------------------------------------------------------- chart 3: seats

def test_seat_segments_match_the_coalitions_file(built, coal):
    chart = built["seats-and-majority"]
    segs = marks(chart, "seg")
    for m in coal["metros"]:
        mine = [s for s in segs if s.get("data-metro") == m["id"]]
        got = {s.get("data-party"): int(s.get("data-value")) for s in mine}
        want = {s["party"]: s["seats"] for s in m["council"]["seats"]}
        if m["council"]["other_seats"]:
            want["Other parties"] = m["council"]["other_seats"]
        assert got == want
        assert sum(got.values()) == m["council"]["size"]
        total_w = sum(float(s.get("width")) for s in mine)
        assert abs(total_w - 520) < 0.2
    ticks = {t.get("data-metro"): int(t.get("data-value")) for t in marks(chart, "majority")}
    assert ticks == {m["id"]: m["council"]["majority"] for m in coal["metros"]}


def test_majority_headline_and_side_labels_match(built, coal):
    chart = built["seats-and-majority"]
    winners = []
    for m in coal["metros"]:
        lead = max(m["council"]["seats"], key=lambda s: s["seats"])
        if lead["seats"] >= m["council"]["majority"]:
            winners.append(m["id"])
        assert f"{lead['party']} {lead['seats']} of {m['council']['size']} · majority {m['council']['majority']}" in texts(chart)
    assert winners == ["CPT"]
    assert chart.headline == "Only one metro council has a party with a majority of the seats: Cape Town"


# ---------------------------------------------------------------- chart 4: offices

def test_office_cells_match_office_bearers(built, coal):
    chart = built["top-offices-by-party"]
    cells = marks(chart, "office")
    assert len(cells) == 32
    for c in cells:
        m = next(x for x in coal["metros"] if x["id"] == c.get("data-metro"))
        o = next(x for x in m["office_bearers"] if x["office"] == c.get("data-office"))
        assert c.get("data-party") == (o["party"] or "")
        assert c.get("data-label") == o["label"]


def test_office_counts_and_headline_match_data(built, coal):
    chart = built["top-offices-by-party"]
    counts: dict[str, int] = {}
    blank = 0
    for m in coal["metros"]:
        for o in m["office_bearers"]:
            if o["party"]:
                counts[o["party"]] = counts.get(o["party"], 0) + 1
            else:
                blank += 1
    assert counts["ANC"] == 14 and counts["DA"] == 7 and sum(counts.values()) == 29 and blank == 3
    assert chart.headline == "Of the 29 top council offices on record, the ANC holds 14 and the DA holds 7"
    line = next(t for t in texts(chart) if t.startswith("Count by party:"))
    for p, n in counts.items():
        assert f"{p} {n}" in line
    assert f"not established {blank}" in line


def test_office_chart_names_only_offices_and_parties_not_people(built):
    printed = " ".join(texts(built["top-offices-by-party"]))
    for name in ("Mashaba", "Radebe", "Hill-Lewis", "Moya"):
        assert name not in printed


# ---------------------------------------------------------------- chart 5: pay

def test_pay_bars_match_the_scorecard(built, score):
    chart = built["pay-upper-limits"]
    bars = marks(chart, "bar")
    got = {(b.get("data-role"), b.get("data-kind")): int(b.get("data-value")) for b in bars}
    want = {}
    for r in score["pay"]["roles"]:
        for kind in ("full_time", "part_time"):
            if r[f"{kind}_rand"] is not None:
                want[(r["role"], kind)] = r[f"{kind}_rand"]
    assert got == want and len(bars) == 9
    ratios = {round(float(b.get("width")) / int(b.get("data-value")), 6) for b in bars}
    assert len(ratios) == 1
    printed = texts(chart)
    for v in want.values():
        assert f"R{v:,}" in printed
    assert "no full-time limit set" in printed


def test_pay_chart_carries_the_caveat_grade_and_gazette(built, score):
    chart = built["pay-upper-limits"]
    pay = score["pay"]
    assert PAY_CAVEAT in "".join(e.text or "" for e in root(chart).iter(f"{SVG}text") if e.get("data-role") == "subhead")
    assert PAY_CAVEAT in root(chart).find(f"{SVG}desc").text
    assert f"Grade {pay['grade']}" in chart.headline and "top council grade" in chart.headline
    assert f"graded {pay['grade']}" in "".join(e.text or "" for e in root(chart).iter(f"{SVG}text") if e.get("data-role") == "subhead")
    assert "R1,716,041" in chart.headline and "R642,666" in chart.headline
    src = next(t for t in texts(chart) if t.startswith("Source:"))
    assert f"No. {pay['gazette_number']}" in src and f"Notice {pay['notice_number']}" in src and "17 Nov 2026" in src
    assert pay["label"] == "Proven"


# ---------------------------------------------------------------- the charts follow the data

def test_headlines_change_when_the_data_changes(coal, score):
    c2, s2 = deepcopy(coal), deepcopy(score)
    for m in s2["metros"]:
        if m["id"] == "JHB":
            m["results"]["da_share_pct"] = 29.0
    for m in c2["metros"]:
        if m["id"] == "JHB":
            m["office_bearers"][0]["party"] = "DA"
    s2["pay"]["roles"][0]["full_time_rand"] = 2_000_000
    new = {c.id: c for c in ch.build_charts(c2, s2)}
    assert new["da-vote-share"].headline.endswith("in five of the eight metros")
    assert new["top-offices-by-party"].headline == "Of the 29 top council offices on record, the ANC holds 14 and the DA holds 8"
    assert "R2,000,000" in new["pay-upper-limits"].headline
    bars = {b.get("data-metro"): float(b.get("data-value")) for b in marks(new["da-vote-share"], "bar")}
    assert bars["JHB"] == 29.0


def test_output_is_deterministic(coal, score):
    a = [c.svg for c in ch.build_charts(coal, score)]
    b = [c.svg for c in ch.build_charts(coal, score)]
    assert a == b


# ---------------------------------------------------------------- safety and scope

def test_charts_carry_no_box_paths_or_private_details(built):
    for chart in built.values():
        assert not BOX_PATH_RE.search(chart.svg)
        emails = set(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", chart.svg))
        assert emails <= {"privacy@grokforum.site"}
        assert not re.search(r"\b\d{13}\b", chart.svg), "no ID-number-like digit runs"
        assert "<script" not in chart.svg and "javascript:" not in chart.svg.lower()


def test_metro_order_is_the_coalitionwatch_order(coal):
    assert [m["id"] for m in coal["metros"]] == list(METRO_IDS)


def test_charts_are_not_wired_into_the_site_or_the_cli():
    for rel in ("pwatch/site.py", "pwatch/site_coalitions.py", "pwatch/site_profiles.py", "pwatch/cli.py", "pwatch/dq.py"):
        assert "charts" not in (REPO_ROOT / rel).read_text(encoding="utf-8"), rel


def test_site_build_does_not_emit_the_charts(tmp_path):
    from pwatch.cli import main

    out = tmp_path / "site"
    assert main(["site", "build", "--out", str(out)]) == 0
    names = {p.name for p in out.rglob("*.svg")}
    assert names <= {"favicon.svg"}
    assert not any("chart" in p.name.lower() for p in out.rglob("*"))


def test_committed_snapshot_matches_the_data_it_was_drawn_from(coal, score):
    """The SVG files in docs/charts are a snapshot. While the data is unchanged since it was drawn, they must
    match byte for byte; once a data sweep moves the as-of dates, regenerate them with `python -m pwatch.charts`."""
    stamp = SNAPSHOT_DIR / "SNAPSHOT.json"
    meta = json.loads(stamp.read_text(encoding="utf-8"))
    for c in ch.build_charts(coal, score):
        assert (SNAPSHOT_DIR / f"{c.id}.svg").exists()
    if (meta["coalitions_as_of"], meta["scorecard_as_of"]) != (coal["as_of"], score["as_of"]):
        pytest.skip("data moved on since the snapshot was drawn; regenerate it")
    for c in ch.build_charts(coal, score):
        assert (SNAPSHOT_DIR / f"{c.id}.svg").read_text(encoding="utf-8") == c.svg, c.id


def test_cli_entry_point_writes_five_files(tmp_path):
    assert ch.main([str(tmp_path)]) == 0
    assert sorted(p.stem for p in tmp_path.glob("*.svg")) == sorted(EXPECTED_IDS)
    assert ch.main([]) == 2
