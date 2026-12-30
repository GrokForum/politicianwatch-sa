"""CHG-PW-059: the weekly refresh lands on main only through a pull request whose check passed."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "refresh-pr.sh"
REPO_URL = "https://github.com/GrokForum/politicianwatch-sa.git"
BRANCH = "refresh/2026-12-28"

FAKE_GH = r'''#!/usr/bin/env bash
# Fake gh for tests: records calls and answers from files in $FAKE_GH_DIR.
echo "$@" >> "$FAKE_GH_LOG"
case "$1 $2" in
  "pr list")
    if [ -f "$FAKE_GH_DIR/created" ] || [ -f "$FAKE_GH_DIR/existing" ]; then echo 12; fi ;;
  "pr create")
    touch "$FAKE_GH_DIR/created" ;;
  "pr view")
    if [[ "$*" == *"state --jq"* ]] || [[ "$*" == *"--jq .state"* ]]; then
      if [ -f "$FAKE_GH_DIR/merged" ]; then echo MERGED; else echo OPEN; fi
      exit 0
    fi
    n=$(cat "$FAKE_GH_DIR/views" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$FAKE_GH_DIR/views"
    f="$FAKE_GH_DIR/view.$n"; [ -f "$f" ] || f="$FAKE_GH_DIR/view.default"
    [ -f "$f" ] && cat "$f" ;;
  "pr merge")
    if [ -f "$FAKE_GH_DIR/merge-refused" ]; then exit 1; fi
    touch "$FAKE_GH_DIR/merged" ;;
esac
exit 0
'''


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout.strip()


class Repo:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.remote = tmp / "sa.git"
        self.work = tmp / "sa"
        seed = tmp / "seed"
        seed.mkdir()
        git(seed, "init", "-q", "-b", "main")
        (seed / "data").mkdir()
        (seed / "data" / "refresh.json").write_text('{"refreshed": "old"}\n')
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "seed")
        git(tmp, "clone", "-q", "--bare", str(seed), str(self.remote))
        git(tmp, "clone", "-q", str(self.remote), str(self.work))
        git(self.work, "remote", "set-url", "origin", REPO_URL)
        git(self.work, "config", f"url.{self.remote}.insteadOf", REPO_URL)
        self.base = git(self.work, "rev-parse", "HEAD")
        git(self.work, "checkout", "-q", "-b", BRANCH)
        (self.work / "data" / "refresh.json").write_text('{"refreshed": "new"}\n')
        git(self.work, "commit", "-q", "-am", "Weekly data refresh")
        self.head = git(self.work, "rev-parse", "HEAD")

    def remote_ref(self, ref: str) -> str | None:
        r = subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref], cwd=self.remote,
                           capture_output=True, text=True)
        return r.stdout.strip() or None

    def view(self, conclusion: str | None, status: str = "COMPLETED", *, state: str = "OPEN",
             head: str | None = None) -> str:
        rollup = [] if conclusion is None and status == "NONE" else [
            {"name": "pr-check / build-and-test", "status": status, "conclusion": conclusion or ""}]
        return json.dumps({"state": state, "headRefOid": head or self.head, "statusCheckRollup": rollup})


def run(repo: Repo, views: list[str], *args: str, files: tuple[str, ...] = ()) -> subprocess.CompletedProcess:
    tmp = repo.tmp
    bindir = tmp / "bin"
    bindir.mkdir(exist_ok=True)
    (bindir / "gh").write_text(FAKE_GH)
    (bindir / "gh").chmod(0o755)
    fake = tmp / "gh-state"
    fake.mkdir(exist_ok=True)
    for i, v in enumerate(views, start=1):
        (fake / f"view.{i}").write_text(v)
    if views:
        (fake / "view.default").write_text(views[-1])
    for f in files:
        (fake / f).write_text("")
    env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}", FAKE_GH_DIR=str(fake),
               FAKE_GH_LOG=str(tmp / "gh.log"), PW_CHECK_WAIT_SECONDS="3", PW_CHECK_POLL_SECONDS="1")
    return subprocess.run(["bash", str(SCRIPT), *args], cwd=repo.work, env=env,
                          capture_output=True, text=True, timeout=60)


def calls(repo: Repo) -> str:
    p = repo.tmp / "gh.log"
    return p.read_text() if p.exists() else ""


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def test_refresh_opens_pr_waits_for_check_and_squash_merges_matching_head(repo: Repo) -> None:
    r = run(repo, [repo.view("", "IN_PROGRESS"), repo.view("SUCCESS")])
    assert r.returncode == 0, r.stdout + r.stderr
    assert repo.remote_ref(f"refs/heads/{BRANCH}") == repo.head
    assert repo.remote_ref("refs/heads/main") == repo.base  # only the fake merge API is called
    log = calls(repo)
    assert "pr create" in log
    assert f"pr merge 12 --repo GrokForum/politicianwatch-sa --squash --match-head-commit {repo.head}" in log


@pytest.mark.parametrize("conclusion", ["FAILURE", "CANCELLED", "TIMED_OUT", "SKIPPED", "NEUTRAL",
                                        "ACTION_REQUIRED", "STARTUP_FAILURE", "STALE"])
def test_check_that_does_not_succeed_is_not_merged(repo: Repo, conclusion: str) -> None:
    r = run(repo, [repo.view(conclusion)])
    assert r.returncode != 0
    assert "pr merge" not in calls(repo)


def test_missing_check_times_out_without_merge(repo: Repo) -> None:
    r = run(repo, [repo.view(None, "NONE")])
    assert r.returncode != 0
    assert "did not succeed" in r.stderr
    assert "pr merge" not in calls(repo)


def test_changed_pull_request_head_is_not_merged(repo: Repo) -> None:
    r = run(repo, [repo.view("SUCCESS", head=repo.base)])
    assert r.returncode != 0
    assert "pr merge" not in calls(repo)


def test_closed_pull_request_is_not_merged(repo: Repo) -> None:
    r = run(repo, [repo.view("SUCCESS", state="CLOSED")])
    assert r.returncode != 0
    assert "pr merge" not in calls(repo)


def test_refused_merge_fails(repo: Repo) -> None:
    r = run(repo, [repo.view("SUCCESS")], files=("merge-refused",))
    assert r.returncode != 0


def test_refuses_to_run_on_main(repo: Repo) -> None:
    git(repo.work, "checkout", "-q", "main")
    r = run(repo, [repo.view("SUCCESS")])
    assert r.returncode != 0
    assert "not main" in r.stderr
    assert repo.remote_ref("refs/heads/main") == repo.base


def test_refuses_uncommitted_changes(repo: Repo) -> None:
    (repo.work / "data" / "refresh.json").write_text("{}")
    r = run(repo, [repo.view("SUCCESS")])
    assert r.returncode != 0
    assert repo.remote_ref(f"refs/heads/{BRANCH}") is None


def test_refuses_unexpected_origin(repo: Repo) -> None:
    git(repo.work, "remote", "set-url", "origin", "https://github.com/GrokForum/other.git")
    r = run(repo, [repo.view("SUCCESS")])
    assert r.returncode != 0
    assert "origin is not" in r.stderr


def test_refuses_branch_behind_main(repo: Repo) -> None:
    other = repo.tmp / "other"
    git(repo.tmp, "clone", "-q", str(repo.remote), str(other))
    (other / "README.x").write_text("x\n")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "other")
    git(other, "push", "-q", "origin", "HEAD:main")
    r = run(repo, [repo.view("SUCCESS")])
    assert r.returncode != 0
    assert "not up to date" in r.stderr


def test_script_never_pushes_main_or_forces() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert "HEAD:main" not in text and ":refs/heads/main" not in text
    assert "--force" not in text and "--admin" not in text
    assert "--match-head-commit" in text
