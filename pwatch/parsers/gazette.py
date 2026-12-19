"""Parse the IEC elected-councillor list from Government Gazette 55741 text.

The official PDF is a scanned, OCR-processed A4 gazette. This parser operates on
extracted text (pdftotext or pdfplumber), not on live HTTP. Tests use synthetic
fixtures only.

Each returned row includes the gazette page number so a fact can be cited precisely.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from pwatch.settings import METRO_SPECS


class ParseError(ValueError):
    """A gazette line could not be parsed."""


def _metro_line_pattern(metro_code: str) -> tuple[re.Pattern[str], dict[str, object]]:
    code = metro_code.upper()
    if code not in METRO_SPECS:
        raise ValueError(f"unknown metro code: {metro_code!r}")
    spec = METRO_SPECS[code]
    province = str(spec["province"])
    municipality = str(spec["gazette_municipality"])
    ward_prefix = str(spec["ward_prefix"])
    pat = re.compile(
        re.escape(province)
        + r"\s+"
        + re.escape(municipality)
        + r"\s+(.+?)\s+"
        + r"(PR\((\d+)\)|"
        + re.escape(ward_prefix)
        + r"(\d{3}))\s+(.+?)\s+"
        + r"(MC\s+Ward|MC\s+PR)\s*$"
    )
    return pat, spec


def parse_metro_pages(pages: Iterable[tuple[int, str]], metro_code: str) -> list[dict]:
    """Parse (page_number, page_text) pairs and return councillor rows for one metro.

    page_number is the PDF page number (1-based), stored as source_page.
    """
    pat, spec = _metro_line_pattern(metro_code)
    code = str(spec["code"])
    council = str(spec["council"])
    ward_prefix = str(spec["ward_prefix"])
    marker = f"{code} -"
    rows: list[dict] = []
    errors: list[str] = []
    for page_number, page_text in pages:
        for ln in page_text.splitlines():
            if marker not in ln:
                continue
            m = pat.search(ln)
            if not m:
                errors.append(f"page {page_number}: unparsed: {ln.strip()[:200]}")
                continue
            party, _seat_tok, pr_rank, ward_digits, names_block, seat_type_raw = m.groups()
            parts = re.split(r"\s{2,}", names_block.strip())
            if len(parts) != 2:
                errors.append(f"page {page_number}: name split failed: {names_block!r}")
                continue
            surname, given = parts
            seat_type = "ward" if "Ward" in seat_type_raw else "PR"
            rows.append(
                {
                    "name": f"{given} {surname}".strip(),
                    "surname": surname.strip(),
                    "given_names": given.strip(),
                    "party": re.sub(r"\s+", " ", party).strip(),
                    "seat_type": seat_type,
                    "ward_number": int(ward_digits) if ward_digits else None,
                    "ward_id": f"{ward_prefix}{ward_digits}" if ward_digits else None,
                    "pr_list_rank": int(pr_rank) if pr_rank else None,
                    "council": council,
                    "source_page": int(page_number),
                }
            )
    if errors:
        raise ParseError(f"{len(errors)} unparsed {code} line(s): " + "; ".join(errors[:5]))
    return rows


def parse_metro_text(text: str, metro_code: str, *, form_feed: bool = True) -> list[dict]:
    """Parse a full pdftotext dump for one metro. Pages are split on form feed when present."""
    if form_feed and "\f" in text:
        pages = [(i, p) for i, p in enumerate(text.split("\f"), 1) if p.strip()]
    else:
        pages = [(1, text)]
    return parse_metro_pages(pages, metro_code)


def parse_joburg_pages(pages: Iterable[tuple[int, str]]) -> list[dict]:
    """Parse (page_number, page_text) pairs and return Joburg councillor rows."""
    return parse_metro_pages(pages, "JHB")


def parse_joburg_text(text: str, *, form_feed: bool = True) -> list[dict]:
    """Parse a full pdftotext dump for Johannesburg."""
    return parse_metro_text(text, "JHB", form_feed=form_feed)
