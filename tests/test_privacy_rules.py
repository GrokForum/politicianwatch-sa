"""CHG-PW-044: the privacy notice publishes the ten watch-site privacy rules, word for word."""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from pathlib import Path

from pwatch.site import build_site, check_site

# The ten rules as approved (owner GO t1311u, 15 December 2026), in order.
PRIVACY_RULES = (
    "Politicians, officials and very public figures are named in their public role, with sources, even when they're accused or caught up in a scandal over public funds. The same rule applies on every site.",
    "People convicted by a court may be named.",
    'Private people who are accused, arrested or out on bail get initials or a description, like "a man, 34". Junior police officers count as private people here.',
    "Children are never named and their school is never given, whether they're a victim, a witness or accused, living or dead. We only link the article.",
    "Dead adults may be named the way the source names them.",
    "Places stay at town or police-station level, with no suburb, village, street, farm name or mall.",
    "Private people are never doxxed. That means no home address, phone, email, ID number, account details or family members.",
    "Source links are always kept and never dropped. If a link's address or headline breaks these rules, only our link text changes, to the outlet and date.",
    "Claims stay marked Alleged until they're proven or a court rules, and every fact has a source.",
    "Anything naming a private person gets a privacy review before it's published. Corrections and removal requests go to privacy@grokforum.site.",
)


def test_privacy_notice_lists_the_ten_privacy_rules_verbatim(tmp_path: Path) -> None:
    out = tmp_path / "_site"
    build_site(out, commit="0" * 40, now=datetime(2026, 12, 15, 17, 0, tzinfo=timezone.utc))
    assert check_site(out) == []
    page = (out / "privacy" / "index.html").read_text(encoding="utf-8")
    section = re.search(r'<section id="shared-privacy">(.*?)</section>', page, re.S)
    assert section, "privacy page has no Privacy rules section"
    assert "<h3>Privacy rules for watch sites</h3>" in section.group(1)
    listed = re.search(r"<ol>(.*?)</ol>", section.group(1), re.S)
    assert listed, "Privacy rules are not a numbered list"
    items = [html.unescape(m) for m in re.findall(r"<li>(.*?)</li>", listed.group(1), re.S)]
    assert items == list(PRIVACY_RULES)
    for rule in PRIVACY_RULES:
        assert html.escape(rule, quote=False) in page
