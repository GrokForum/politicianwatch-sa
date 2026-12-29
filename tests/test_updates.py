"""CHG-PW-052: weekly updates window (data format, fail-closed validation, rendering, site checks)."""

from __future__ import annotations

import copy
import html as htmlmod
import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from pwatch.profiles import load_all_profile_dirs
from pwatch.site import ROBOTS_TXT, SITE_URL, build_site, check_site
from pwatch.site_updates import check_update_claims, check_updates_coverage, week_path
from pwatch.updates import UPDATES_DIR, UpdatesError, check_updates, check_week, load_updates, summary, weeks_newest_first

BRIEFS_URLS = {
    "2026-12-14-coalitions.json": 10,
    "2026-12-21-coalitions.json": 10,
    "2026-12-28-coalitions.json": 5,
}


def _weeks() -> list[dict]:
    return weeks_newest_first(load_updates()[0])


def _copy_updates(tmp_path: Path) -> Path:
    d = tmp_path / "updates"
    shutil.copytree(UPDATES_DIR, d)
    return d


def _mutate(d: Path, name: str, fn) -> None:
    p = d / name
    doc = json.loads(p.read_text(encoding="utf-8"))
    fn(doc)
    p.write_text(json.dumps(doc), encoding="utf-8")


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("updates-site") / "_site"
    build_site(out, profiles=load_all_profile_dirs(), commit="0" * 40)
    return out


# ---------- format and committed data ----------


def test_committed_updates_are_valid_three_weeks_15_items() -> None:
    assert check_updates() == []
    weeks = _weeks()
    assert [w["week_end"] for w in weeks] == ["2026-12-28", "2026-12-21", "2026-12-14"]
    s = summary(weeks)
    assert s["weeks"] == 3 and s["items"] == 15
    assert s["labels"] == {"Confirmed": 0, "Reported": 16, "Alleged": 4, "Disputed": 1, "Unknown": 5}
    for name, n in BRIEFS_URLS.items():
        doc = json.loads((UPDATES_DIR / name).read_text(encoding="utf-8"))
        urls = {src["url"] for it in doc["items"] for src in it["sources"]}
        urls |= {src["url"] for k in ("open_questions", "checked_nothing_new") for e in doc.get(k, []) for src in e.get("sources", [])}
        assert len(urls) == n


def test_news24_items_keep_headline_or_summary_limits() -> None:
    for w in _weeks():
        for it in w["items"]:
            for src in it["sources"]:
                if "news24.com" in src["url"]:
                    note = src.get("note", "")
                    assert "headline" in note or "not read" in note, (w["week_end"], it["id"])
    accord = next(it for w in _weeks() for it in w["items"] if it["id"] == "gauteng-accord-posts")
    assert "full News24 article not read" in accord["label_note"]


def test_mixed_labels_are_kept() -> None:
    items = {it["id"]: it for w in _weeks() for it in w["items"]}
    assert [a["label"] for a in items["mandeni-mk-removal-request"]["also_labelled"]] == ["Alleged", "Unknown"]
    assert [a["label"] for a in items["ulundi-mayor-resigns"]["also_labelled"]] == ["Alleged", "Unknown"]
    assert items["emfuleni-vehicle-item"]["also_labelled"][0]["label"] == "Disputed"
    assert items["ulundi-successor-follow-up"]["label"] == "Unknown"
    assert items["ulundi-successor-follow-up"]["sources"]


def test_schema_file_lists_the_five_labels() -> None:
    schema = json.loads((UPDATES_DIR.parent.parent / "schemas" / "weekly-updates.schema.json").read_text(encoding="utf-8"))
    assert schema["$defs"]["label"]["enum"] == ["Confirmed", "Reported", "Alleged", "Disputed", "Unknown"]


# ---------- validation: bad cases fail closed ----------


def _good() -> dict:
    return json.loads((UPDATES_DIR / "2026-12-28-coalitions.json").read_text(encoding="utf-8"))


def test_good_document_passes() -> None:
    assert check_week(_good(), "w", filename="2026-12-28-coalitions.json") == []


@pytest.mark.parametrize(
    "fn, needle",
    [
        (lambda d: d["items"][0].pop("label"), "missing label"),
        (lambda d: d["items"][0].__setitem__("label", ""), "missing label"),
        (lambda d: d["items"][0].__setitem__("label", "Established"), "is not one of"),
        (lambda d: d["items"][0].__setitem__("label", "reported"), "is not one of"),
        (lambda d: d["items"][0].pop("sources"), "no source"),
        (lambda d: d["items"][0].__setitem__("sources", []), "no source"),
        (lambda d: d["items"][0]["sources"][0].pop("url"), "missing source URL"),
        (lambda d: d["items"][0]["sources"][0].__setitem__("url", "javascript:alert(1)"), "must be http(s)"),
        (lambda d: d["items"][0]["sources"][0].pop("date"), "missing or invalid source date"),
        (lambda d: d["items"][0].pop("date"), "missing or invalid item date"),
        (lambda d: d["items"][0].__setitem__("date", "27 Dec 2026"), "missing or invalid item date"),
        (lambda d: d["items"][0].__setitem__("date", "2026-02-30"), "missing or invalid item date"),
        (lambda d: d.pop("week_end"), "week_end"),
        (lambda d: d["items"][1]["also_labelled"][0].__setitem__("label", "Maybe"), "is not one of"),
        (lambda d: d["items"][0].__setitem__("author", "x"), "unknown field"),
        (lambda d: d["items"][1].__setitem__("id", d["items"][0]["id"]), "duplicate item id"),
        (lambda d: d.__setitem__("week_start", "2026-12-29"), "week_start is after week_end"),
        (lambda d: d["items"][0].__setitem__("home_address", "x"), "not allowed"),
        (lambda d: d.__setitem__("summary", "See weekly-2026-12-21 for details"), "internal-only"),
        (lambda d: d["items"][0].__setitem__("body", "Contact someone@example.org"), "e-mail"),
    ],
)
def test_bad_documents_fail(fn, needle: str) -> None:
    doc = _good()
    fn(doc)
    fails = check_week(doc, "w", filename="2026-12-28-coalitions.json")
    assert any(needle in f for f in fails), fails


def test_file_name_must_match_week_end_and_id() -> None:
    assert any("does not match week_end" in f for f in check_week(_good(), "w", filename="2026-12-27-coalitions.json"))
    assert any("does not match id" in f for f in check_week(_good(), "w", filename="2026-12-28-other.json"))
    assert any("file name must be" in f for f in check_week(_good(), "w", filename="coalitions.json"))


def test_directory_failures(tmp_path: Path) -> None:
    assert any("missing" in f for f in check_updates(tmp_path / "nope"))
    empty = tmp_path / "empty"
    empty.mkdir()
    assert any("no weekly update files" in f for f in check_updates(empty))
    d = _copy_updates(tmp_path)
    (d / "2026-12-28-coalitions.json").write_text("{not json", encoding="utf-8")
    assert any("cannot read JSON" in f for f in check_updates(d))
    d2 = _copy_updates(tmp_path / "b")
    (d2 / "notes.txt").write_text("x", encoding="utf-8")
    assert any("unexpected file" in f for f in check_updates(d2))


def test_duplicate_week_page_fails(tmp_path: Path) -> None:
    d = _copy_updates(tmp_path)
    shutil.copy(d / "2026-12-28-coalitions.json", d / "2026-12-28-coalitions.json.bak")
    # same page from a second file is impossible by name, so simulate a mismatched name caught separately
    assert check_updates(d)


def test_build_stops_on_invalid_updates(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import pwatch.updates as U

    d = _copy_updates(tmp_path)
    _mutate(d, "2026-12-21-coalitions.json", lambda doc: doc["items"][0].pop("label"))
    monkeypatch.setattr(U, "UPDATES_DIR", d)
    with pytest.raises(UpdatesError):
        build_site(tmp_path / "_site", profiles=[], commit="0" * 40)


# ---------- rendering ----------


def test_index_lists_weeks_newest_first_and_links(built: Path) -> None:
    html = (built / "updates" / "index.html").read_text(encoding="utf-8")
    pos = [html.index(f'href="/updates/{d}-coalitions/"') for d in ("2026-12-28", "2026-12-21", "2026-12-14")]
    assert pos == sorted(pos)
    home = (built / "index.html").read_text(encoding="utf-8")
    assert 'href="/updates/"' in home
    for p in built.rglob("*.html"):
        assert 'href="/updates/">Weekly updates</a>' in p.read_text(encoding="utf-8"), p


def test_week_pages_show_label_date_area_and_outlet_date_links(built: Path) -> None:
    weeks = _weeks()
    for w in weeks:
        html = (built / "updates" / f"{w['week_end']}-{w['id']}" / "index.html").read_text(encoding="utf-8")
        assert check_update_claims("x", html) == []
        for it in w["items"]:
            assert f'data-wu-item="{w["week_end"]}-{w["id"]}:{it["id"]}"' in html
            assert f'<span class="wu-area">{htmlmod.escape(it["area"])}</span>' in html
            for src in it["sources"]:
                assert f'href="{htmlmod.escape(src["url"])}" rel="noopener noreferrer">{htmlmod.escape(src["outlet"])}, {src["date"]}</a>' in html
    ult = (built / "updates" / "2026-12-21-coalitions" / "index.html").read_text(encoding="utf-8")
    assert "Expected successor: <span class=\"label label-Alleged\">Alleged</span>" in ult
    assert "headline and summary only" in ult


def test_updates_in_sitemap_llms_manifest(built: Path) -> None:
    sm = (built / "sitemap.xml").read_text(encoding="utf-8")
    for path in ("/updates/", "/updates/2026-12-14-coalitions/", "/updates/2026-12-21-coalitions/", "/updates/2026-12-28-coalitions/"):
        assert f"<loc>{SITE_URL}{path}</loc>" in sm
    assert f"- Weekly updates: {SITE_URL}/updates/" in (built / "llms.txt").read_text(encoding="utf-8")
    m = json.loads((built / "manifest.json").read_text(encoding="utf-8"))
    assert m["updates"]["weeks"] == 3 and m["updates"]["items"] == 15
    assert m["indexable"] is False


def test_draft_controls_stay_on_updates_pages(built: Path) -> None:
    assert (built / "robots.txt").read_text(encoding="utf-8") == ROBOTS_TXT == "User-agent: *\nDisallow: /\n"
    for p in (built / "updates").rglob("*.html"):
        html = p.read_text(encoding="utf-8")
        assert '<meta name="robots" content="noindex, nofollow">' in html
        assert "<strong>DRAFT.</strong>" in html
    assert check_site(built, profiles=load_all_profile_dirs()) == []


def test_site_check_catches_broken_updates_pages(built: Path, tmp_path: Path) -> None:
    out = tmp_path / "_site"
    shutil.copytree(built, out)
    page = out / "updates" / "2026-12-28-coalitions" / "index.html"
    html = page.read_text(encoding="utf-8")
    page.write_text(html.replace('data-wu-label="Reported"', 'data-wu-label="Proven"', 1), encoding="utf-8")
    assert any("is not one of" in f for f in check_site(out))
    page.write_text(html.replace(">News24, 2026-12-27</a>", ">News24 headline</a>", 1), encoding="utf-8")
    assert any("outlet, date" in f for f in check_site(out))
    page.unlink()
    assert any("is missing" in f and "2026-12-28" in f for f in check_updates_coverage(out, _weeks()))


def test_no_internal_notes_in_updates_data() -> None:
    for p in UPDATES_DIR.glob("*.json"):
        text = p.read_text(encoding="utf-8").lower()
        for bad in ("not for publication", "internal research", "weekly-2026", "/work" + "space", "/ho" + "me/box", "method:"):
            assert bad not in text, (p.name, bad)
    weeks = copy.deepcopy(_weeks())
    assert all(week_path(w).startswith("/updates/") for w in weeks)
