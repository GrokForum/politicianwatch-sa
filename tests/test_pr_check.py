"""Pull-request check: fresh checkout, read-only, no deployment."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PR = ROOT / ".github" / "workflows" / "pr-check.yml"
CLEAN = "Check that local-only files are absent"
CONCURRENCY = "pr-check-" + "$" + "{{ github.event.pull_request.number || github.ref }}"


def load(path=PR):
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    doc["on"] = doc.pop(True, doc.get("on"))
    return doc


def job():
    jobs = load()["jobs"]
    assert list(jobs) == ["build-and-test"]
    return jobs["build-and-test"]


def step(name):
    matches = [s for s in job()["steps"] if s.get("name") == name]
    assert len(matches) == 1, name
    return matches[0]


def run(root, name=CLEAN, **extra):
    env = dict(os.environ, GITHUB_OUTPUT=str(root / "github-output"), **extra)
    env["PATH"] = os.pathsep.join(([extra["PATH"].split(os.pathsep)[0]] if "PATH" in extra else []) + [str(Path(sys.executable).parent), env["PATH"]])
    return subprocess.run(
        ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c", step(name)["run"]],
        cwd=root, env=env, text=True, capture_output=True,
    )


def init(root):
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


def test_triggers_timeout_and_per_pull_request_concurrency():
    doc = load()
    assert doc["on"] == {"pull_request": {"branches": ["main"]}, "workflow_dispatch": None}
    assert job()["name"] == "pr-check / build-and-test"
    assert job()["runs-on"] == "ubuntu-latest"
    assert job()["timeout-minutes"] == 20
    assert doc["concurrency"] == {"group": CONCURRENCY, "cancel-in-progress": True}
    assert doc["defaults"] == {"run": {"shell": "bash"}}


def test_read_only_fresh_checkout_and_no_deployment_or_artifacts():
    doc = load()
    j = job()
    assert doc["permissions"] == {"contents": "read"}
    assert j["permissions"] == {"contents": "read"}
    for scope in (doc, j, *j["steps"]):
        for key in ("environment", "if", "continue-on-error", "uses-workflow"):
            assert key not in scope
    assert "uses" not in j
    steps = j["steps"]
    assert [s["uses"] for s in steps if "uses" in s] == [
        "actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
        "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065",
    ]
    assert steps[0]["uses"].startswith("actions/checkout@")
    assert steps[0]["with"] == {"clean": True, "fetch-depth": 0, "persist-credentials": False}
    assert steps[1]["with"] == {"python-version": "3.13"}
    assert steps[2]["name"] == CLEAN
    raw = PR.read_text(encoding="utf-8")
    for forbidden in ("secrets.", "upload-artifact", "upload-pages-artifact", "deploy-pages",
                      "git push", "id-token", "pull_request_target", "rsync"):
        assert forbidden not in raw


def test_code_owner_for_github_directory():
    assert (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8") == "/.github/ @GrokForum\n"


def test_clean_checkout_is_accepted(tmp_path):
    root = init(tmp_path / "repo")
    (root / "README.md").write_text("synthetic", encoding="utf-8")
    (root / ".git" / "ignored.local.txt").write_text("synthetic", encoding="utf-8")
    (root / "data" / "raw").mkdir(parents=True)
    (root / "data" / "raw" / "manifest.jsonl").write_text("", encoding="utf-8")
    (root / "data" / "raw" / "file.pdf.sha256").write_text("synthetic", encoding="utf-8")
    result = run(root)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "No local-only files found." in result.stdout


@pytest.mark.parametrize("name", [
    ".env",
    ".env.production",
    "production.env",
    "ENV.production",
    "nested/env.production",
    ".envrc",
    "nested/.ENVRC",
    ".envrc.local",
    "nested/.ENV",
    "drafts-local/note.md",
    "nested/drafts-local/note.md",
    "private-evidence.txt",
    "private-evidence/item.txt",
    "nested/private_evidence/item.txt",
    "tests/names.local.txt",
    ".popia-names.local",
    "nested/NAMES.LOCAL.JSON",
    "secrets/token.txt",
    "key.pem",
    "key.key",
    "data/raw/profile-sources/page.html",
    "data/raw/source/2026-01-01/file.pdf",
    "data/raw/tls-errors.jsonl",
])
def test_local_only_files_are_rejected(tmp_path, name):
    root = init(tmp_path / "repo")
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("synthetic", encoding="utf-8")
    result = run(root)
    assert result.returncode != 0
    assert "Unexpected local-only files" in result.stdout


def test_tracked_file_removed_from_working_tree_is_rejected(tmp_path):
    root = init(tmp_path / "repo")
    path = root / "tracked.env"
    path.write_text("synthetic", encoding="utf-8")
    subprocess.run(["git", "add", "-f", "tracked.env"], cwd=root, check=True)
    path.unlink()
    result = run(root)
    assert result.returncode != 0
    assert "tracked.env" in result.stdout


def test_broken_symbolic_link_is_rejected(tmp_path):
    root = init(tmp_path / "repo")
    (root / "link.local.txt").symlink_to(root / "missing")
    result = run(root)
    assert result.returncode != 0
    assert "link.local.txt" in result.stdout


def test_guard_fails_when_git_index_cannot_be_read(tmp_path):
    root = tmp_path / "not-a-repo"
    root.mkdir()
    result = run(root, GIT_CEILING_DIRECTORIES=str(tmp_path))
    assert result.returncode != 0


def test_install_build_and_tests_match_publishing_workflow():
    pr = load()
    nightly = load(ROOT / ".github" / "workflows" / "nightly.yml")
    for key, value in nightly["env"].items():
        assert pr["env"][key] == value
    build = nightly["jobs"]["build"]["steps"]
    steps = job()["steps"]
    expected = [s for s in build[1:] if not s.get("uses", "").startswith("actions/upload-artifact@")]
    assert expected[0]["uses"].startswith("actions/setup-python@")
    actual = [s for s in steps[1:] if s.get("name") not in (
        CLEAN, "Check that repository records are not in the built site")]
    assert actual == expected
    runs = "\n".join(s.get("run", "") for s in actual)
    for command in ("uv sync --frozen", "uv run pytest -q", "uv run pwatch dq",
                    "uv run pwatch render --check", "uv run pwatch site build",
                    "uv run pwatch site check"):
        assert command in runs


@pytest.mark.parametrize("path", [None, "itil", "changes", ".github", "private", "drafts", "STATUS.md"])
def test_built_site_rejects_repository_records(tmp_path, path):
    from pwatch.site import JEKYLL_CONFIG

    out = tmp_path / "_site"
    out.mkdir()
    (out / "_config.yml").write_text(JEKYLL_CONFIG, encoding="utf-8")
    binary = tmp_path / "bin"
    binary.mkdir()
    uv = binary / "uv"
    uv.write_text('#!/usr/bin/env bash\nshift 1\nexec "$@"\n', encoding="utf-8")
    uv.chmod(0o755)
    if path:
        (out / path).write_text("synthetic", encoding="utf-8")
    env = os.environ["PATH"]
    result = run(tmp_path, "Check that repository records are not in the built site",
                 PATH=str(binary) + os.pathsep + env)
    assert (result.returncode == 0) == (path is None), result.stdout + result.stderr
    cfg = yaml.safe_load(JEKYLL_CONFIG)
    for name in ("changes/", "tests/", ".github/"):
        assert name in cfg["exclude"]


def test_publishing_preserves_site_workflows_and_change_records(tmp_path):
    import re
    import shlex

    if shutil.which('rsync') is None:
        pytest.skip('rsync is not installed')
    nightly = load(ROOT / ".github" / "workflows" / "nightly.yml")
    script = "\n".join(s.get("run", "") for s in nightly["jobs"]["publish"]["steps"])
    lines = [line.strip() for line in script.splitlines() if re.match(r"rsync\s", line.strip())]
    assert len(lines) == 1
    argv = shlex.split(lines[0])
    src, dest = tmp_path / "built", tmp_path / "site"
    src.mkdir()
    kept = [".github/workflows/pr-check.yml", ".github/CODEOWNERS", "changes/CHANGE.md"]
    for name in kept:
        p = dest / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("keep " + name, encoding="utf-8")
    (src / "index.html").write_text("new", encoding="utf-8")
    (src / ".github").mkdir()
    (src / ".github" / "unexpected").write_text("do not copy", encoding="utf-8")
    (dest / "stale.html").write_text("stale", encoding="utf-8")
    subprocess.run(argv[:-2] + [str(src) + "/", str(dest) + "/"], check=True, capture_output=True)
    for name in kept:
        assert (dest / name).read_text(encoding="utf-8") == "keep " + name
    assert not (dest / ".github" / "unexpected").exists()
    assert (dest / "index.html").read_text(encoding="utf-8") == "new"
    assert not (dest / "stale.html").exists()
