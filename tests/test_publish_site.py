"""the publishing script stages the site commit, waits for the site
repository's pull-request check, and fast-forwards the site's main only to that checked commit."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "publish-site.sh"
WF = ROOT / ".github" / "workflows" / "nightly.yml"
SITE_URL = "git@github.com:GrokForum/politicianwatch-site.git"
CHECK_PATH = ".github/workflows/pr-check.yml"

FAKE_GH = """#!/usr/bin/env bash
# Fake gh for tests: records the call and prints the next queued response.
# Calls to the pull-request list use response.pr.<n>; workflow-run calls use response.<n>.
__HOOK__
echo "$@" >> "$FAKE_GH_LOG"
kind=runs
case "$*" in *"/pulls"*) kind=pr ;; esac
n=$(cat "$FAKE_GH_DIR/count.$kind" 2>/dev/null || echo 0)
n=$((n + 1))
echo "$n" > "$FAKE_GH_DIR/count.$kind"
if [ "$kind" = pr ]; then prefix="response.pr"; else prefix="response"; fi
if [ -f "$FAKE_GH_DIR/fail.$kind.$n" ]; then echo "HTTP 502" >&2; exit 1; fi
f="$FAKE_GH_DIR/$prefix.$n"
[ -f "$f" ] || f="$FAKE_GH_DIR/$prefix.default"
[ -f "$f" ] && cat "$f"
exit 0
"""


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout.strip()


class Site:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.remote = tmp / "site.git"
        self.work = tmp / "site-repo"
        seed = tmp / "seed"
        seed.mkdir()
        git(seed, "init", "-q", "-b", "main")
        (seed / ".github" / "workflows").mkdir(parents=True)
        (seed / ".github" / "workflows" / "pr-check.yml").write_text("name: Pull request check\n")
        (seed / "index.html").write_text("old\n")
        git(seed, "add", "-A")
        git(seed, "commit", "-q", "-m", "seed")
        git(tmp, "clone", "-q", "--bare", str(seed), str(self.remote))
        git(tmp, "clone", "-q", str(self.remote), str(self.work))
        # origin reports the real site URL, but every fetch and push goes to the local bare repo.
        git(self.work, "remote", "set-url", "origin", SITE_URL)
        git(self.work, "config", f"url.{self.remote}.insteadOf", SITE_URL)
        self.base = git(self.work, "rev-parse", "HEAD")
        (self.work / "index.html").write_text("new\n")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", "Nightly publish test")
        self.candidate = git(self.work, "rev-parse", "HEAD")

    def remote_ref(self, ref: str) -> str | None:
        r = subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref], cwd=self.remote,
                           capture_output=True, text=True)
        return r.stdout.strip() or None

    def advance_main(self) -> str:
        other = self.tmp / "other"
        git(self.tmp, "clone", "-q", str(self.remote), str(other))
        (other / "moved.txt").write_text("moved\n")
        git(other, "add", "-A")
        git(other, "commit", "-q", "-m", "other change")
        git(other, "push", "-q", "origin", "HEAD:main")
        return git(other, "rev-parse", "HEAD")


def run_line(site: Site, status: str, conclusion: str, *, run_id: int = 10,
             path: str = CHECK_PATH, event: str = "push", sha: str | None = None) -> str:
    return "\t".join([str(run_id), path, sha or site.candidate, event, status, conclusion]) + "\n"


def pr_line(site: Site, *, number: int = 7, sha: str | None = None, head: str = "publish/4242-1",
            base: str = "main", state: str = "open") -> str:
    return "\t".join([str(number), sha or site.candidate, head, base, state]) + "\n"


def run_script(site: Site, responses: list[str], *, fail_calls: tuple[int, ...] = (),
               pr_responses: list[str] | None = None,
               env_extra: dict[str, str] | None = None,
               gh_hook: str = "") -> subprocess.CompletedProcess:
    tmp = site.tmp
    bindir = tmp / "bin"
    bindir.mkdir(exist_ok=True)
    gh = bindir / "gh"
    gh.write_text(FAKE_GH.replace("__HOOK__", gh_hook))
    gh.chmod(0o755)
    fake = tmp / "gh-responses"
    fake.mkdir(exist_ok=True)
    for i, resp in enumerate(responses, start=1):
        (fake / f"response.{i}").write_text(resp)
    (fake / "response.default").write_text(responses[-1] if responses else "")
    prs = pr_responses if pr_responses is not None else [pr_line(site)]
    for i, resp in enumerate(prs, start=1):
        (fake / f"response.pr.{i}").write_text(resp)
    (fake / "response.pr.default").write_text(prs[-1] if prs else "")
    for n in fail_calls:
        (fake / f"fail.runs.{n}").write_text("")
    env = dict(os.environ)
    env.update({
        "PATH": f"{bindir}:{env['PATH']}",
        "FAKE_GH_DIR": str(fake),
        "FAKE_GH_LOG": str(tmp / "gh.log"),
        "GITHUB_RUN_ID": "4242",
        "GITHUB_RUN_ATTEMPT": "1",
        "PW_CHECK_WAIT_SECONDS": "3",
        "PW_CHECK_POLL_SECONDS": "1",
    })
    env.update(env_extra or {})
    return subprocess.run(["bash", str(SCRIPT)], cwd=site.work, env=env,
                          capture_output=True, text=True, timeout=60)


@pytest.fixture
def site(tmp_path: Path) -> Site:
    return Site(tmp_path)


def test_success_stages_then_fast_forwards_main_to_the_checked_commit(site: Site) -> None:
    r = run_script(site, [run_line(site, "in_progress", ""), run_line(site, "completed", "success")])
    assert r.returncode == 0, r.stdout + r.stderr
    assert site.remote_ref("refs/heads/main") == site.candidate
    assert site.remote_ref("refs/heads/publish/4242-1") == site.candidate
    log = (site.tmp / "gh.log").read_text()
    assert f"head_sha={site.candidate}" in log and "event=push" in log


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out", "skipped", "neutral",
                                        "action_required", "startup_failure", "stale"])
def test_check_that_does_not_succeed_leaves_main_unchanged(site: Site, conclusion: str) -> None:
    r = run_script(site, [run_line(site, "completed", conclusion)])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


def test_missing_check_times_out_and_leaves_main_unchanged(site: Site) -> None:
    r = run_script(site, [""])
    assert r.returncode != 0
    assert "did not succeed within" in r.stderr
    assert site.remote_ref("refs/heads/main") == site.base


def test_check_still_running_at_deadline_leaves_main_unchanged(site: Site) -> None:
    r = run_script(site, [run_line(site, "in_progress", "")])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


def test_api_errors_never_count_as_success(site: Site) -> None:
    r = run_script(site, [run_line(site, "completed", "success")], fail_calls=tuple(range(1, 12)))
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


@pytest.mark.parametrize("field", ["path", "event", "sha"])
def test_success_from_another_workflow_event_or_commit_is_ignored(site: Site, field: str) -> None:
    kwargs = {"path": ".github/workflows/other.yml"} if field == "path" else \
        {"event": "workflow_dispatch"} if field == "event" else {"sha": site.base}
    r = run_script(site, [run_line(site, "completed", "success", **kwargs)])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


def test_later_failed_rerun_overrides_earlier_success(site: Site) -> None:
    both = run_line(site, "completed", "success", run_id=10) + run_line(site, "completed", "failure", run_id=11)
    r = run_script(site, [both])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


def test_main_moved_before_publishing_leaves_main_unchanged(site: Site) -> None:
    moved = site.advance_main()
    r = run_script(site, [run_line(site, "completed", "success")])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == moved
    assert site.remote_ref("refs/heads/publish/4242-1") is None


def test_main_moved_while_waiting_leaves_main_unchanged(site: Site) -> None:
    hook = (
        f"if [ ! -e '{site.tmp}/moved-once' ]; then touch '{site.tmp}/moved-once'; "
        f"w=$(mktemp -d); git clone -q '{site.remote}' \"$w/o\"; "
        "(cd \"$w/o\" && echo moved > moved.txt && git add -A && "
        "git -c user.name=t -c user.email=t@example.invalid commit -q -m moved && "
        "git push -q origin HEAD:main); fi"
    )
    r = run_script(site, [run_line(site, "completed", "success")], gh_hook=hook)
    assert (site.tmp / "moved-once").exists(), "the hook did not run"
    assert r.returncode != 0, r.stdout + r.stderr
    assert "moved from" in r.stderr
    assert site.remote_ref("refs/heads/main") != site.candidate


def test_changed_github_directory_is_refused_before_publishing(site: Site) -> None:
    git(site.work, "reset", "-q", "--hard", site.base)
    (site.work / ".github" / "workflows" / "pr-check.yml").write_text("name: changed\n")
    git(site.work, "commit", "-q", "-am", "change workflow")
    site.candidate = git(site.work, "rev-parse", "HEAD")
    r = run_script(site, [run_line(site, "completed", "success")])
    assert r.returncode != 0
    assert ".github/" in r.stderr
    assert site.remote_ref("refs/heads/main") == site.base
    assert site.remote_ref("refs/heads/publish/4242-1") is None


def test_unexpected_origin_is_refused(site: Site) -> None:
    git(site.work, "remote", "set-url", "origin", "git@github.com:GrokForum/other-site.git")
    r = run_script(site, [run_line(site, "completed", "success")])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


@pytest.mark.parametrize("missing", ["GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"])
def test_missing_run_identifiers_fail_closed(site: Site, missing: str) -> None:
    r = run_script(site, [run_line(site, "completed", "success")], env_extra={missing: ""})
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


def test_existing_publishing_branch_with_other_content_is_not_overwritten(site: Site) -> None:
    tree = git(site.remote, "rev-parse", f"{site.base}^{{tree}}")
    unrelated = git(site.remote, "commit-tree", tree, "-m", "unrelated")
    git(site.remote, "update-ref", "refs/heads/publish/4242-1", unrelated)
    r = run_script(site, [run_line(site, "completed", "success")])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/publish/4242-1") == unrelated
    assert site.remote_ref("refs/heads/main") == site.base


def wf() -> dict:
    doc = yaml.safe_load(WF.read_text(encoding="utf-8"))
    doc["on"] = doc.pop(True, doc.get("on"))
    return doc


def test_workflow_publishes_only_through_the_checked_script() -> None:
    jobs = wf()["jobs"]
    script = "\n".join(s.get("run") or "" for s in jobs["publish"]["steps"])
    assert "bash ../publisher/scripts/publish-site.sh" in script
    for name, job in jobs.items():
        for step in job["steps"]:
            run = step.get("run") or ""
            assert "HEAD:main" not in run, name
            commands = [ln for ln in run.splitlines() if not ln.strip().startswith("#")]
            assert not any("git push" in ln for ln in commands), name
    text = SCRIPT.read_text(encoding="utf-8")
    assert "--force" not in text and "--force-with-lease" not in text
    assert not re.search(r"git push[^\n]*\s-f\b", text)
    assert 'git push origin "${candidate}:refs/heads/main"' in text


def test_workflow_checks_out_the_script_without_credentials_and_reads_checks_only() -> None:
    doc = wf()
    job = doc["jobs"]["publish"]
    assert job["permissions"] == {"contents": "read", "actions": "read"}
    co = [s for s in job["steps"] if (s.get("with") or {}).get("path") == "publisher"]
    assert len(co) == 1
    assert co[0]["with"]["persist-credentials"] is False
    assert "repository" not in co[0]["with"]
    step = [s for s in job["steps"] if "publish-site.sh" in (s.get("run") or "")][0]
    assert step["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert job["timeout-minutes"] >= 25
    assert doc["permissions"] == {"contents": "read"}
    writers = {n for n, j in doc["jobs"].items() if (j.get("permissions") or {}).get("contents") == "write"}
    assert writers == {"record"}


def test_success_requires_the_open_pull_request(site: Site) -> None:
    r = run_script(site, [run_line(site, "completed", "success")], pr_responses=["", pr_line(site)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Pull request #7 is open" in r.stdout
    assert site.remote_ref("refs/heads/main") == site.candidate
    log = (site.tmp / "gh.log").read_text()
    assert "head=GrokForum:publish/4242-1" in log and "base=main" in log


def test_missing_pull_request_times_out_and_leaves_main_unchanged(site: Site) -> None:
    r = run_script(site, [run_line(site, "completed", "success")], pr_responses=[""])
    assert r.returncode != 0
    assert "no open pull request" in r.stderr
    assert site.remote_ref("refs/heads/main") == site.base


@pytest.mark.parametrize("kwargs", [
    {"sha": "base"},
    {"head": "publish/1-1"},
    {"base": "other"},
    {"state": "closed"},
])
def test_pull_request_that_does_not_match_is_ignored(site: Site, kwargs: dict) -> None:
    if kwargs.get("sha") == "base":
        kwargs = {"sha": site.base}
    r = run_script(site, [run_line(site, "completed", "success")], pr_responses=[pr_line(site, **kwargs)])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base


def test_pull_request_api_errors_never_count_as_open(site: Site) -> None:
    fake_fail = site.tmp / "gh-responses"
    fake_fail.mkdir(exist_ok=True)
    for n in range(1, 12):
        (fake_fail / f"fail.pr.{n}").write_text("")
    r = run_script(site, [run_line(site, "completed", "success")], pr_responses=[pr_line(site)])
    assert r.returncode != 0
    assert site.remote_ref("refs/heads/main") == site.base
