"""CHG-PW-052 review fixes: source-registry validation and wiring of the weekly-update gates."""

from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest

import pwatch.updates as U
from pwatch.cli import main
from pwatch.site import build_site, check_site
from pwatch.site_updates import index_body, item_html, week_body


def _week() -> dict:
    return json.loads((U.UPDATES_DIR / "2026-12-28-coalitions.json").read_text(encoding="utf-8"))


def _copy(tmp_path: Path) -> Path:
    d = tmp_path / "updates"
    shutil.copytree(U.UPDATES_DIR, d)
    return d


@pytest.fixture(scope="module")
def small_site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("updates-gates") / "_site"
    build_site(out, profiles=[], commit="0" * 40)
    return out


@pytest.mark.parametrize(
    "url, needle",
    [
        ("https://novanews.co.za/bloemnewsexpress/mangaung-mayoral-committee-announces-bar-one-portfolio/", "outside the allowed path"),
        ("https://novanews.co.za/peexpress/%2e%2e/bloemnewsexpress/x/", "outside the allowed path"),
        ("https://en.wikipedia.org/wiki/South_Africa", "not_allowed"),
        ("https://esp.info/elections", "link_only"),
        ("https://unregistered-news.example/article", "not on an allowed domain"),
        ("https://news24.com.example.org/article", "not on an allowed domain"),
        ("https://www.beloud.com/news/153028217", "not on an allowed domain"),
        ("https://www.youtube.com/watch?v=AAAAAAAAAAA", "not from an allowed channel"),
    ],
)
def test_disallowed_and_unregistered_sources_fail(url: str, needle: str) -> None:
    doc = _week()
    doc["items"][0]["sources"] = [{"outlet": "Test outlet", "date": "2026-12-27", "url": url}]
    fails = U.check_week(doc, "w")
    assert any(needle in f for f in fails), fails


@pytest.mark.parametrize("section", ["open_questions", "checked_nothing_new"])
def test_note_sources_are_checked_against_registry(section: str) -> None:
    doc = _week()
    doc[section] = [{
        "area": "Test",
        "text": "Test note.",
        "sources": [{"outlet": "Wikipedia", "date": "2026-12-27", "url": "https://en.wikipedia.org/wiki/South_Africa"}],
    }]
    assert any("not_allowed" in f for f in U.check_week(doc, "w"))


@pytest.mark.parametrize(
    "url",
    [
        "https://www.news24.com/politics/example/",
        "https://novanews.co.za/peexpress/example/",
        "https://nw.da.org.za/2026/12/example/",
        "https://www.joburg.org.za/example/",
    ],
)
def test_registered_sources_pass(url: str) -> None:
    doc = _week()
    doc["items"][0]["sources"] = [{"outlet": "Test outlet", "date": "2026-12-27", "url": url}]
    assert U.check_week(doc, "w") == []


@pytest.mark.parametrize("mode", ["missing", "empty"])
def test_missing_or_empty_registry_fails_closed(monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    from pwatch import sources

    def load():
        if mode == "missing":
            raise FileNotFoundError("registry missing")
        return ()

    monkeypatch.setattr(sources, "load_entries", load)
    fails = U.check_updates()
    assert fails and any("source registry" in f for f in fails)


@pytest.mark.parametrize("url", ["http://[invalid", "https://news24.com:bad/x", "https://fake-user:fake-pass@example.test/x"])
def test_malformed_urls_fail_without_raising(url: str) -> None:
    doc = _week()
    doc["items"][0]["sources"][0]["url"] = url
    assert any("source URL must be http(s)" in f for f in U.check_week(doc, "w"))


def test_secondary_label_note_must_be_text() -> None:
    doc = _week()
    doc["items"][0]["also_labelled"][0]["note"] = {"bad": "value"}
    assert any("note must be non-empty text" in f for f in U.check_week(doc, "w"))


@pytest.mark.parametrize("kind", ["directory", "broken-symlink", "duplicate-key"])
def test_unexpected_directory_entries_and_duplicate_keys_fail(tmp_path: Path, kind: str) -> None:
    d = _copy(tmp_path)
    if kind == "directory":
        (d / "nested").mkdir()
        needle = "unexpected entry"
    elif kind == "broken-symlink":
        (d / "2026-12-29-coalitions.json").symlink_to(tmp_path / "missing.json")
        needle = "unexpected entry"
    else:
        (d / "2026-12-28-coalitions.json").write_text('{"id": "coalitions", "id": "other"}', encoding="utf-8")
        needle = "cannot read JSON"
    fails = U.check_updates(d)
    assert any(needle in f for f in fails), fails


def test_dq_command_fails_on_invalid_weekly_updates(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    d = _copy(tmp_path)
    p = d / "2026-12-28-coalitions.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["items"][0]["sources"] = []
    p.write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(U, "UPDATES_DIR", d)
    rc = main(["dq", "--as-of", "2026-12-29"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 2
    assert out["status"] == "fail"
    assert any("data/updates/2026-12-28-coalitions.json" in f and "no source" in f for f in out["failures"])


def test_item_body_and_other_text_are_html_escaped() -> None:
    doc = _week()
    payload = '<script>alert("x")</script><img src=x onerror=alert(1)> & text'
    escaped = "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;&lt;img src=x onerror=alert(1)&gt; &amp; text"
    item = copy.deepcopy(doc["items"][0])
    item["body"] = payload
    rendered = item_html("2026-12-28-coalitions", item)
    assert escaped in rendered
    assert "<script>" not in rendered and "<img" not in rendered

    for key in ("headline", "area", "date_note", "label_note"):
        doc["items"][0][key] = payload
    doc["items"][0]["body"] = payload
    doc["items"][0]["also_labelled"][0]["aspect"] = payload
    doc["items"][0]["sources"][0]["note"] = payload
    doc["title"] = payload
    doc["summary"] = payload
    doc["open_questions"] = [{"area": payload, "text": payload}]
    doc["checked_nothing_new"] = [{"area": payload, "text": payload}]
    for html in (week_body(doc, newer=None, older=None), index_body([doc])):
        assert escaped in html
        assert "<script>" not in html and "<img" not in html


def test_site_check_reports_invalid_updates_data(monkeypatch: pytest.MonkeyPatch, small_site: Path, tmp_path: Path) -> None:
    d = _copy(tmp_path)
    p = d / "2026-12-28-coalitions.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["items"][0]["label"] = "Not a label"
    p.write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(U, "UPDATES_DIR", d)
    fails = check_site(small_site)
    assert any(f.startswith("updates data: ") and "'Not a label'" in f for f in fails), fails

    del doc["week_end"]
    doc["items"] = 5
    p.write_text(json.dumps(doc), encoding="utf-8")
    fails = check_site(small_site)
    assert any(f.startswith("updates data: ") and "items must be a list" in f for f in fails), fails


def test_site_check_reports_missing_weekly_page(small_site: Path, tmp_path: Path) -> None:
    assert check_site(small_site) == []
    out = tmp_path / "_site"
    shutil.copytree(small_site, out)
    (out / "updates" / "2026-12-21-coalitions" / "index.html").unlink()
    fails = check_site(out)
    assert "updates/2026-12-21-coalitions/index.html is missing" in fails
