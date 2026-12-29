import hashlib
from pathlib import Path

from pwatch.site import SHARED_PRIVACY_PATH, SHARED_PRIVACY_SHA256, privacy_body


def test_shared_privacy_section_sha256_and_inclusion() -> None:
    raw = SHARED_PRIVACY_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHARED_PRIVACY_SHA256
    shared_text = raw.decode("utf-8")
    body = privacy_body()
    assert body.count(shared_text) == 1
    assert '<section id="about-this-site">' in body
    assert body.index(shared_text) < body.index('<section id="about-this-site">')
    assert "[legal wording unverified]" not in body
