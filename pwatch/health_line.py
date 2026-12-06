"""Site-wide data-refresh health line (CHG-PW-029)."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from html import escape as e
from pathlib import Path

SAST = timezone(timedelta(hours=2))
ROOT = Path(__file__).resolve().parents[1]
REFRESH_PATH = ROOT / "data" / "refresh.json"
ENV_VAR = "PW_DATA_REFRESHED"
SCRIPT_SRC = "/assets/health-line.js"
STALE_NOTE = "This is past the expected refresh."
DEFAULT_CADENCE = "weekly"
DEFAULT_GRACE = 24
EXPECTED_TEXT = "Expected every Monday."


class HealthLineError(ValueError):
    """The recorded refresh time is missing or unusable."""


def _parse(value: str, source: str) -> datetime:
    try:
        when = datetime.fromisoformat(value)
    except ValueError as exc:
        raise HealthLineError(f"{source}: not an ISO-8601 datetime: {value!r}") from exc
    if when.tzinfo is None:
        raise HealthLineError(f"{source}: datetime must include a timezone offset")
    return when.astimezone(SAST)


def load_refresh(path: Path | None = None) -> tuple[datetime, str, int]:
    """Return (refreshed, cadence, grace_hours) from PW_DATA_REFRESHED or data/refresh.json."""
    override = os.environ.get(ENV_VAR, "").strip()
    if override:
        return _parse(override, ENV_VAR), DEFAULT_CADENCE, DEFAULT_GRACE
    path = path or REFRESH_PATH
    if not path.is_file():
        raise HealthLineError(f"missing refresh record: {path.name}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HealthLineError(f"refresh record unreadable: {exc.__class__.__name__}") from exc
    if not isinstance(doc, dict) or not doc.get("refreshed_sast"):
        raise HealthLineError("refresh record is missing refreshed_sast")
    cadence = doc.get("cadence") or DEFAULT_CADENCE
    if cadence != "weekly":
        raise HealthLineError(f"unsupported cadence: {cadence!r}")
    grace = doc.get("grace_hours", DEFAULT_GRACE)
    if not isinstance(grace, int) or grace < 0 or grace > 48:
        raise HealthLineError("grace_hours must be an integer from 0 to 48")
    return _parse(str(doc["refreshed_sast"]), "refreshed_sast"), cadence, grace


def iso_sast(when: datetime) -> str:
    return when.astimezone(SAST).isoformat(timespec="seconds")


def format_sast(when: datetime) -> str:
    local = when.astimezone(SAST)
    return f"{local.day} {local.strftime('%B %Y')}, {local.strftime('%H:%M')} SAST"


def markup(when: datetime, *, cadence: str = DEFAULT_CADENCE, grace_hours: int = DEFAULT_GRACE,
           expected: str = EXPECTED_TEXT) -> str:
    iso = iso_sast(when)
    display = format_sast(when)
    return (
        f'<p class="health-line" id="data-health" role="status" data-refreshed="{e(iso)}"'
        f' data-cadence="{e(cadence)}" data-grace-hours="{grace_hours}">'
        f'<span class="health-line-label">Data last refreshed</span> '
        f'<time datetime="{e(iso)}">{e(display)}</time>.'
        f" {e(expected)}"
        f' <span class="health-line-stale-note">{e(STALE_NOTE)}</span></p>'
    )


def script_tag() -> str:
    return f'<script src="{SCRIPT_SRC}" defer></script>'
