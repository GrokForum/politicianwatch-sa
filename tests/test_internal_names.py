"""CHG-PW-054: internal names are blocked in data and site output. Synthetic names only."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from pwatch import internal_names as N
from pwatch import site
from pwatch.cli import main

FAKE = "Zorblax"
FAKE_PHRASE = "Quimble Frond"
FAKE_CONTEXT = "Vellorin"


def _h(s: str) -> str:
    return hashlib.sha256(s.casefold().encode("utf-8")).hexdigest()


@pytest.fixture
def fake_list(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    p = tmp_path / "names.json"
    p.write_text(json.dumps({
        "version": 1,
        "algorithm": "sha256",
        "agents": {"1": [_h(FAKE)], "2": [_h(FAKE_PHRASE)]},
        "context": {"1": [_h(FAKE_CONTEXT)]},
    }), encoding="utf-8")
    monkeypatch.setattr(N, "LIST_PATH", p)
    return p


@pytest.fixture
def fake_data(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_list: Path) -> Path:
    root = tmp_path / "repo"
    (root / "data").mkdir(parents=True)
    monkeypatch.setattr(N, "REPO_ROOT", root)
    return root / "data"


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("internal-names") / "_site"
    site.build_site(out, profiles=[], commit="0" * 40)
    return out


@pytest.fixture
def copied(built: Path, tmp_path: Path) -> Path:
    out = tmp_path / "site"
    shutil.copytree(built, out)
    return out


def test_committed_list_is_valid_and_contains_only_hashes() -> None:
    rules = N.load_rules()
    assert rules.agents
    doc = json.loads(N.LIST_PATH.read_text(encoding="utf-8"))
    for group in ("agents", "context"):
        for values in doc[group].values():
            for value in values:
                assert len(value) == 64 and set(value) <= set("0123456789abcdef")


@pytest.mark.parametrize("text", [
    FAKE,
    FAKE.upper(),
    FAKE.lower() + "'s note",
    f"({FAKE})",
    f"reviewed-by-{FAKE}",
    f"note_{FAKE}_end",
    f"line\\n{FAKE}",
    "".join(f"&#{ord(c)};" for c in FAKE),
    "&#" + str(ord(FAKE[0])) + ";" + FAKE[1:],
    "\\u005a" + FAKE[1:],
    "%5A" + FAKE[1:],
    "%255A" + FAKE[1:],
    "Zor\u200bblax",
    "Ｚｏｒｂｌａｘ",
    FAKE_PHRASE,
    "quimble-\nfrond",
    f"Reviewer: {FAKE_CONTEXT}",
    f"Prepared by {FAKE_CONTEXT} (Grok Bot)",
])
def test_detects_name_variants(fake_list: Path, text: str) -> None:
    assert N.text_has_internal_name(text, N.load_rules())


@pytest.mark.parametrize("text", [
    "",
    "Clean public text.",
    "Zorblaxian",
    "preZorblax",
    "Zorblax2",
    "Quimble alone",
    "Quimble. Frond",
    f"{FAKE_CONTEXT} is the project name.",
    f"{FAKE_CONTEXT}\nReviewer pending",
])
def test_allows_other_words_and_public_product_names(fake_list: Path, text: str) -> None:
    assert not N.text_has_internal_name(text, N.load_rules())


@pytest.mark.parametrize("markup", [
    f"<p>Zor<span>{FAKE[3:]}</span></p>",
    f"<p title='{FAKE}'>Public text</p>",
    f"<!-- {FAKE} -->",
])
def test_detects_html_markup(fake_list: Path, markup: str) -> None:
    assert N.text_has_internal_name(markup, N.load_rules(), is_html=True)


@pytest.mark.parametrize("rel", [
    "profiles/example/person.json",
    "profiles/example/_hold/person.md",
    "updates/week.json",
    "roster/example.csv",
    "raw/manifest.jsonl",
])
def test_dq_blocks_internal_names_anywhere_in_data(fake_data: Path, rel: str, capsys) -> None:
    p = fake_data / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text('{"note": "checked by an internal reviewer"}\n', encoding="utf-8")
    assert main(["dq", "--as-of", "2026-12-29"]) == 0
    capsys.readouterr()
    p.write_text('{"note": "first"}\n' + json.dumps({"note": FAKE}) + "\n", encoding="utf-8")
    assert main(["dq", "--as-of", "2026-12-29"]) == 2
    output = capsys.readouterr().out
    result = json.loads(output)
    assert result["status"] == "fail"
    assert f"data/{rel}:2: contains an internal name" in result["failures"]
    assert result["failure_count"] == len(result["failures"])
    assert FAKE.casefold() not in output.casefold()


def test_dq_blocks_custom_profile_input(fake_data: Path, tmp_path: Path, capsys) -> None:
    source = Path(__file__).resolve().parents[1] / "data" / "roster" / "joburg-2026.csv"
    custom = tmp_path / "custom.csv"
    lines = source.read_text(encoding="utf-8").splitlines()
    row = lines[1].split(",", 1)
    custom.write_text(lines[0] + "\n" + " ".join([row[0], FAKE]) + "," + row[1] + "\n", encoding="utf-8")
    assert main(["dq", "--profiles", str(custom), "--as-of", "2026-12-29"]) == 2
    result = json.loads(capsys.readouterr().out)
    assert "dq input 1/custom.csv:2: contains an internal name" in result["failures"]


@pytest.mark.parametrize("rel", ["index.html", "assets/site.css", "assets/health-line.js", "llms.txt", "extra.txt"])
def test_site_check_blocks_internal_names(fake_list: Path, copied: Path, rel: str, capsys) -> None:
    assert site.check_site(copied) == []
    p = copied / rel
    original = p.read_text(encoding="utf-8") if p.exists() else ""
    p.write_text(original + f"\n<!-- {FAKE} -->\n", encoding="utf-8")

    def matches(failures: list[str]) -> bool:
        return any(f.startswith(f"site/{rel}:") and f.endswith(": contains an internal name") for f in failures)

    assert matches(site.check_site(copied))
    for args in (["site", "check", str(copied), "--no-data"], ["site", "check", str(copied)]):
        assert main(args) == 2
        result = json.loads(capsys.readouterr().out)
        assert matches(result["failures"])


def test_site_build_blocks_internal_names(fake_list: Path, tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(site, "not_found_body", lambda: f"<p>Checked by {FAKE}</p>")
    with pytest.raises(N.InternalNamesError, match="contains an internal name"):
        site.build_site(tmp_path / "direct", profiles=[], commit="0" * 40)
    monkeypatch.setattr("pwatch.cli._site_profiles", lambda args: [])
    assert main(["site", "build", "--out", str(tmp_path / "cli"), "--commit", "0" * 40]) == 2
    output = capsys.readouterr().out
    assert "contains an internal name" in output
    assert FAKE.casefold() not in output.casefold()


@pytest.mark.parametrize("content", [
    None,
    "",
    "{broken",
    "[]",
    "{}",
    json.dumps({"version": 1, "algorithm": "sha256", "agents": {}, "context": {}}),
    json.dumps({"version": 1, "algorithm": "md5", "agents": {"1": ["0" * 64]}, "context": {}}),
    json.dumps({"version": 1, "algorithm": "sha256", "agents": {"1": [FAKE]}, "context": {}}),
    json.dumps({"version": 1, "algorithm": "sha256", "agents": {"0": ["0" * 64]}, "context": {}}),
    json.dumps({"version": 1, "algorithm": "sha256", "agents": {"1": []}, "context": {}}),
])
def test_missing_or_invalid_list_fails_closed(fake_list: Path, fake_data: Path, copied: Path, tmp_path: Path, content, capsys) -> None:
    if content is None:
        fake_list.unlink()
    else:
        fake_list.write_text(content, encoding="utf-8")
    assert main(["dq", "--as-of", "2026-12-29"]) == 2
    assert "internal-name gate" in capsys.readouterr().out
    assert any("internal-name gate" in f for f in site.check_site(copied))
    with pytest.raises(N.InternalNamesError):
        site.build_site(tmp_path / "new-site", profiles=[], commit="0" * 40)
    assert not (tmp_path / "new-site").exists()


def test_paths_are_checked_and_redacted(fake_list: Path, fake_data: Path) -> None:
    (fake_data / f"{FAKE.lower()}.md").write_text(FAKE, encoding="utf-8")
    d = fake_data / f"dir-{FAKE}"
    d.mkdir()
    fails = N.check_data()
    assert len(fails) == 3
    assert all(FAKE.casefold() not in f.casefold() for f in fails)


def test_unreadable_missing_and_symlink_inputs_fail_closed(fake_list: Path, fake_data: Path, tmp_path: Path) -> None:
    (fake_data / "binary.bin").write_bytes(b"\xff\xfe")
    (fake_data / "link.md").symlink_to(tmp_path / "absent")
    (fake_data / "dirlink").symlink_to(tmp_path, target_is_directory=True)
    fails = N.check_data()
    assert any("binary.bin" in f for f in fails)
    assert any("link.md" in f for f in fails)
    assert any("dirlink" in f for f in fails)
    assert N.scan_tree(tmp_path / "missing", "site", N.load_rules())
