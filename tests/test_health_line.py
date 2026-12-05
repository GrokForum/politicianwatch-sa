"""CHG-PW-029: data-refresh health line."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from pwatch import health_line as H
from pwatch.site import build_site, check_site

NOW = datetime(2026, 11, 19, 1, 30, tzinfo=timezone.utc)


def test_default_refresh_is_the_recorded_data_time_not_the_build_clock(tmp_path: Path) -> None:
    out = tmp_path / "_site"
    build_site(out, commit="0" * 40, now=NOW)
    html = (out / "index.html").read_text(encoding="utf-8")
    assert 'data-refreshed="2026-12-05T11:19:42+02:00"' in html
    assert "5 December 2026, 11:19 SAST" in html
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
