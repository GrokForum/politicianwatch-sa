"""CHG-PW-029: data-refresh health line."""
from __future__ import annotations

import hashlib

from datetime import datetime, timezone
from pathlib import Path

import subprocess

import pytest

from pwatch import health_line as H
from pwatch.site import build_site, check_site

NOW = datetime(2026, 11, 19, 1, 30, tzinfo=timezone.utc)


def test_default_refresh_is_the_recorded_data_time_not_the_build_clock(tmp_path: Path) -> None:
    out = tmp_path / "_site"
    build_site(out, commit="0" * 40, now=NOW)
    html = (out / "index.html").read_text(encoding="utf-8")
    stamp, _, _ = H.load_refresh()
    assert f'data-refreshed="{H.iso_sast(stamp)}"' in html
    assert H.format_sast(stamp) in html
    assert "19 November 2026, 03:30 SAST" not in html
    assert check_site(out) == []


def test_env_override_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PW_DATA_REFRESHED", "2026-12-01T03:30:00+02:00")
    out = tmp_path / "_site"
    build_site(out, commit="0" * 40, now=NOW)
    html = (out / "index.html").read_text(encoding="utf-8")
    assert 'data-refreshed="2026-12-01T03:30:00+02:00"' in html
    assert "1 December 2026, 03:30 SAST" in html
    assert check_site(out) == []


def test_load_refresh_fails_closed_on_bad_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PW_DATA_REFRESHED", "yesterday")
    with pytest.raises(H.HealthLineError):
        H.load_refresh()
    monkeypatch.delenv("PW_DATA_REFRESHED")
    bad = tmp_path / "refresh.json"
    bad.write_text('{"refreshed_sast": "2026-12-05T11:19:42"}\\n', encoding="utf-8")
    with pytest.raises(H.HealthLineError):
        H.load_refresh(bad)


HEALTH_LINE_JS_SHA256 = "b6f3f7f30ad5c41b2cbf55419af9a39d817b943b4c1fd55ea717907629a00b94"

LIMITED_JS_BAN = (
    "fetch(",
    "XMLHttpRequest",
    "WebSocket",
    "sendBeacon",
    "localStorage",
    "sessionStorage",
    "indexedDB",
    "document.cookie",
    "cookieStore",
    "import(",
)


def _visible(html: str) -> str:
    import re
    from html import unescape
    html = re.sub(r"<script\b[^>]*>.*?</script>", " ", html, flags=re.I | re.S)
    html = re.sub(r"<style\b[^>]*>.*?</style>", " ", html, flags=re.I | re.S)
    html = re.sub(r"<[^>]+>", " ", html)
    return unescape(re.sub(r"\s+", " ", html)).strip()


def test_health_line_js_is_limited(tmp_path: Path) -> None:
    """Exactly one self-hosted JS file; no network, cookies or storage; date visible with JS off."""
    out = tmp_path / "_site"
    build_site(out, commit="0" * 40, now=NOW)
    js_files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*.js") if p.is_file())
    assert js_files == ["assets/health-line.js"]
    js_bytes = (out / "assets" / "health-line.js").read_bytes()
    assert hashlib.sha256(js_bytes).hexdigest() == HEALTH_LINE_JS_SHA256
    js = js_bytes.decode("utf-8")
    for token in LIMITED_JS_BAN:
        assert token not in js, token
    assert "https://" not in js
    html_pages = sorted(p for p in out.rglob("*.html") if p.is_file())
    assert html_pages
    for path in html_pages:
        html = path.read_text(encoding="utf-8")
        assert html.lower().count("<script") == 1, path
        assert 'src="/assets/health-line.js"' in html
        vis = _visible(html)
        assert "Data last refreshed" in vis, path
        import re
        from html import unescape
        times = re.findall(r"<time\b[^>]*>(.*?)</time>", html, flags=re.I | re.S)
        assert times, path
        for stamp in times:
            stamp = unescape(re.sub(r"<[^>]+>", "", stamp)).strip()
            if "SAST" in stamp:
                assert stamp in vis, (path, stamp)
    css = (out / "assets" / "site.css").read_text(encoding="utf-8")
    import re
    assert re.search(r"\.health-line\s*\{[^}]*display\s*:\s*none", css) is None

def test_refresh_record_is_weekly_with_eight_day_grace() -> None:
    refreshed, cadence, grace = H.load_refresh()
    assert cadence == "weekly"
    assert grace == 24
    html = H.markup(refreshed, cadence=cadence, grace_hours=grace)
    assert 'data-cadence="weekly"' in html
    assert 'data-grace-hours="24"' in html
    assert "Expected every Monday." in html


def test_weekly_cadence_goes_amber_after_eight_days(tmp_path: Path) -> None:
    """A weekly stamp stays green for 8 days (7 days plus one day of grace) and is stale after that."""
    js = Path(__file__).resolve().parents[1] / "pwatch" / "site_assets" / "health-line.js"
    runner = tmp_path / "run.js"
    runner.write_text(
        """
const fs = require("fs");
const vm = require("vm");
const context = { window: {}, document: undefined, globalThis: undefined };
context.window = context;
vm.createContext(context);
vm.runInContext(fs.readFileSync(process.argv[2], "utf8"), context);
const H = context.WatchHealthLine;
const stamp = new Date("2026-12-07T11:00:00+02:00");
const cases = [
  ["same Monday 11:00", new Date("2026-12-07T11:00:00+02:00"), false],
  ["next Monday 11:00", new Date("2026-12-14T11:00:00+02:00"), false],
  ["Tuesday 10:59:59, day 8", new Date("2026-12-15T10:59:59+02:00"), false],
  ["Tuesday 11:00, after 8 days", new Date("2026-12-15T11:00:00+02:00"), true],
];
for (const [name, now, want] of cases) {
  const got = H.isStale(stamp, "weekly", 11, 24, now);
  if (got !== want) {
    console.error(name, "got", got, "want", want);
    process.exit(1);
  }
}
console.log("ok");
""",
        encoding="utf-8",
    )
    import subprocess
    result = subprocess.run(["node", str(runner), str(js)], check=False, capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr or result.stdout
    assert "ok" in result.stdout
