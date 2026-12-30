"""CHG-PW-008: the nightly workflow's publish gate and evidence steps, and the log recorder."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import time
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "nightly.yml"


def wf() -> dict:
    doc = yaml.safe_load(WF.read_text(encoding="utf-8"))
    doc["on"] = doc.pop(True, doc.get("on"))  # YAML 1.1 reads the key `on` as True
    return doc


def test_triggers_are_nightly_cron_and_manual_only() -> None:
    on = wf()["on"]
    assert set(on) == {"schedule", "workflow_dispatch"}
    assert on["schedule"] == [{"cron": "0 9 * * 1"}]
    assert on["workflow_dispatch"] in (None, {})  # no inputs that could force a publish


def test_publish_is_gated_on_flag_main_and_green_build() -> None:
    jobs = wf()["jobs"]
    cond = jobs["publish"]["if"]
    assert "vars.PW_PUBLISH_ENABLED == 'true'" in cond
    assert "github.ref == 'refs/heads/main'" in cond
    assert "needs.build.result == 'success'" in cond
    assert " || " not in cond
    steps = jobs["publish"]["steps"]
    assert "PW_SITE_DEPLOY_KEY is not set" in steps[0]["run"] and "exit 1" in steps[0]["run"]
    # publishing goes through scripts/publish-site.sh, which never pushes main directly
    # before the site repository's pull-request check has passed.
    script_jobs = [n for n, j in jobs.items() if any("scripts/publish-site.sh" in (s.get("run") or "") for s in j["steps"])]
    assert script_jobs == ["publish"]
    assert not any("HEAD:main" in (s.get("run") or "") for j in jobs.values() for s in j["steps"])


def test_default_permissions_read_only_and_only_record_job_writes() -> None:
    doc = wf()
    assert doc["permissions"] == {"contents": "read"}
    scoped = {n for n, j in doc["jobs"].items() if j.get("permissions")}
    assert scoped == {"record", "publish"}
    assert doc["jobs"]["record"]["permissions"] == {"contents": "write"}
    # the publish job reads the site repository's check runs and writes nothing here.
    assert doc["jobs"]["publish"]["permissions"] == {"contents": "read", "actions": "read"}
    assert "permissions" not in doc["jobs"]["live-check"]


def test_checkouts_outside_publish_do_not_persist_credentials() -> None:
    for name in ("live-check", "record"):
        co = [s for s in wf()["jobs"][name]["steps"] if str(s.get("uses", "")).startswith("actions/checkout@")]
        assert co and all((s.get("with") or {}).get("persist-credentials") is False for s in co), name


def test_build_checkout_does_not_persist_but_publish_checkout_does() -> None:
    # CHG-PW-009: the build job never pushes, so its checkout drops the token. The publish
    # job's checkouts persist no credential: the publishing step loads the deploy key from
    # the environment for its pushes and removes it afterwards.
    jobs = wf()["jobs"]

    def checkouts(name: str) -> list[dict]:
        return [s for s in jobs[name]["steps"] if str(s.get("uses", "")).startswith("actions/checkout@")]

    build = checkouts("build")
    assert build and all((s.get("with") or {}).get("persist-credentials") is False for s in build)
    publish = checkouts("publish")
    assert len(publish) == 2
    site = [s for s in publish if (s.get("with") or {}).get("repository") == "GrokForum/politicianwatch-site"]
    assert len(site) == 1
    w = site[0]["with"]
    assert w["persist-credentials"] is False and "secrets.PW_SITE_DEPLOY_KEY" in w["ssh-key"]
    step = [s for s in jobs["publish"]["steps"] if "publish-site.sh" in (s.get("run") or "")][0]
    assert step["env"]["PW_SITE_DEPLOY_KEY"] == "${{ secrets.PW_SITE_DEPLOY_KEY }}"
    script = (ROOT / "scripts" / "publish-site.sh").read_text(encoding="utf-8")
    assert "StrictHostKeyChecking=yes" in script and "trap cleanup EXIT" in script
    own = [s for s in publish if s is not site[0]]
    assert own[0]["with"]["persist-credentials"] is False
    assert "publish-site.sh" in "\n".join(s.get("run") or "" for s in jobs["publish"]["steps"])


def _publish_step_uses_upload(step: dict) -> bool:
    """True when a step's `uses` contains 'upload', matched case-insensitively."""
    return "upload" in str(step.get("uses") or "").lower()


def test_publish_job_does_not_upload_artifacts() -> None:
    # The inline `# zizmor: ignore[artipacked]` on the publish checkout
    # (.github/workflows/nightly.yml ~line 99) is valid only because this job
    # uploads no artifacts. A later step whose `uses` contains "upload"
    # (any casing or action name, e.g. Actions/Upload-Artifact@v4) would
    # re-open that risk.
    steps = wf()["jobs"]["publish"]["steps"]
    assert [s for s in steps if _publish_step_uses_upload(s)] == []


def test_publish_upload_guard_matches_any_upload_uses_case_insensitively() -> None:
    assert _publish_step_uses_upload({"uses": "Actions/Upload-Artifact@v4"})
    assert _publish_step_uses_upload({"uses": "example/upload-pages-artifact@v1"})
    assert not _publish_step_uses_upload({"uses": "actions/checkout@abc"})
    assert not _publish_step_uses_upload({"run": "echo upload"})


def test_publish_runs_in_the_site_publish_environment() -> None:
    job = wf()["jobs"]["publish"]
    assert job["environment"] == "site-publish"
    assert "secrets.PW_SITE_DEPLOY_KEY" in job["steps"][0]["env"]["KEY"]


def test_publish_commits_use_the_publisher_identity() -> None:
    steps = wf()["jobs"]["publish"]["steps"]
    script = "\n".join(s.get("run", "") for s in steps)
    assert 'git config user.name "PoliticianWatch publisher"' in script
    assert 'git config user.email "319833888+GrokForum@users.noreply.github.com"' in script
    assert script.count("git config user.name") == 1
    assert script.count("git config user.email") == 1
    assert "github-actions[bot]" not in script
    assert "politicianwatch-nightly" not in script


def test_record_job_is_the_only_nightly_log_writer() -> None:
    jobs = wf()["jobs"]
    users = [n for n, j in jobs.items() if any("record-nightly.sh" in (s.get("run") or "") for s in j["steps"])]
    assert users == ["record"]
    rec = jobs["record"]
    assert rec["needs"] == "live-check"
    assert rec["if"] == "${{ always() && github.ref == 'refs/heads/main' }}"


def test_record_job_skips_runs_not_on_main() -> None:
    # CHG-PW-009: a workflow_dispatch run from another branch must not write to nightly-log.
    cond = wf()["jobs"]["record"]["if"]
    assert "github.ref == 'refs/heads/main'" in cond and "always()" in cond
    assert "||" not in cond


def test_build_runs_tests_dq_render_site_build_and_check() -> None:
    runs = " ".join(s.get("run") or "" for s in wf()["jobs"]["build"]["steps"])
    for cmd in ("pytest", "pwatch dq", "pwatch render --check", "pwatch site build", "pwatch site check"):
        assert cmd in runs


def test_live_check_always_runs_and_records() -> None:
    job = wf()["jobs"]["live-check"]
    assert job["if"] == "${{ always() }}" and job["needs"] == ["build", "publish"]
    runs = " ".join(s.get("run") or "" for s in job["steps"])
    assert "pwatch live-check" in runs
    uploads = [s for s in job["steps"] if str(s.get("uses", "")).startswith("actions/upload-artifact@")]
    assert uploads and uploads[0]["with"]["retention-days"] == 90


def test_actions_are_pinned_to_commit_shas() -> None:
    for job in wf()["jobs"].values():
        for s in job["steps"]:
            if "uses" in s:
                ref = s["uses"].split("@", 1)[1]
                assert len(ref) == 40 and all(c in "0123456789abcdef" for c in ref), s["uses"]


def test_record_script_appends_to_nightly_log_branch(tmp_path: Path) -> None:
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--quiet", "--bare", str(remote)], check=True)
    rec = tmp_path / "result.json"
    rec.write_text(json.dumps({"night_sast": "2026-11-19", "result": "red"}), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_"))}
    env.update(PW_LOG_REMOTE=str(remote), GITHUB_RUN_ID="111", GIT_CONFIG_GLOBAL="/dev/null")
    for run_id in ("111", "222"):
        env["GITHUB_RUN_ID"] = run_id
        subprocess.run(["bash", str(ROOT / "scripts" / "record-nightly.sh"), str(rec)], check=True, env=env, capture_output=True)
    log = subprocess.run(["git", "--git-dir", str(remote), "show", "nightly-log:nightly/log.jsonl"], check=True, capture_output=True, text=True).stdout
    assert [json.loads(x)["result"] for x in log.splitlines()] == ["red", "red"]
    files = subprocess.run(["git", "--git-dir", str(remote), "ls-tree", "-r", "--name-only", "nightly-log"], check=True, capture_output=True, text=True).stdout.split()
    assert "nightly/2026-11-19-111.json" in files and "nightly/2026-11-19-222.json" in files
    branches = subprocess.run(["git", "--git-dir", str(remote), "branch", "--list"], check=True, capture_output=True, text=True).stdout.split()
    assert branches == ["nightly-log"]
    who = subprocess.run(["git", "--git-dir", str(remote), "log", "--format=%an <%ae>|%cn <%ce>", "nightly-log"], check=True, capture_output=True, text=True).stdout.split("\n")
    assert set(filter(None, who)) == {"PoliticianWatch publisher <319833888+GrokForum@users.noreply.github.com>|PoliticianWatch publisher <319833888+GrokForum@users.noreply.github.com>"}


# CHG-PW-022: nightly publish must keep licence files already on politicianwatch-site.
# The 30 Nov 2026 nightly deleted LICENSE, LICENSE-DATA and COMMERCIAL.md because rsync
# only excluded .git, CNAME and README.md. --delete does not remove excluded names
# unless --delete-excluded is also set, so that flag must stay absent.
PRESERVED_SITE_ROOT = ("CNAME", "README.md", "LICENSE", "LICENSE-DATA", "COMMERCIAL.md")
# CHG-PW-038: tests/ on politicianwatch-site holds tests/test_health_line_limits.py, which the
# 8 Dec 2026 publish deleted because the build has no tests/ and --delete was not excluding it.
PRESERVED_RSYNC_EXCLUDES = (".git",) + PRESERVED_SITE_ROOT + ("changes/", "tests/", ".github/")


def publish_rsync_argv() -> list[str]:
    """The single rsync command in nightly.yml, split the same way the shell would."""
    lines = [
        ln.strip()
        for ln in WF.read_text(encoding="utf-8").splitlines()
        if re.match(r"rsync\s", ln.strip())
    ]
    assert len(lines) == 1, lines
    return shlex.split(lines[0])


def rsync_exclude_patterns(argv: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] == "--exclude" and i + 1 < len(argv):
            out.append(argv[i + 1])
            i += 2
        elif argv[i].startswith("--exclude="):
            out.append(argv[i].split("=", 1)[1])
            i += 1
        else:
            i += 1
    return out


def test_publish_rsync_excludes_licence_files_cname_readme_and_git() -> None:
    argv = publish_rsync_argv()
    assert argv[0] == "rsync"
    assert "-a" in argv
    assert "--delete" in argv
    assert "--delete-excluded" not in argv
    # CHG-PW-038: without --checksum, rsync's size-and-mtime quick check skips files whose
    # content changed but whose size did not, when the mtimes also match.
    assert "--checksum" in argv
    assert rsync_exclude_patterns(argv) == list(PRESERVED_RSYNC_EXCLUDES)
    assert argv[-2:] == ["_site/", "site-repo/"]
    script = "\n".join(s.get("run") or "" for s in wf()["jobs"]["publish"]["steps"])
    assert "CNAME, README, licence files, changes/ and .github/ kept" in "\n".join(
        s.get("name") or "" for s in wf()["jobs"]["publish"]["steps"]
    )
    assert "--exclude LICENSE-DATA" in script
    assert "--exclude COMMERCIAL.md" in script


def test_publish_rsync_keeps_preserved_files_and_deletes_stale(tmp_path: Path) -> None:
    if shutil.which("rsync") is None:
        pytest.skip("rsync is not installed")
    argv = publish_rsync_argv()
    src = tmp_path / "site"
    dest = tmp_path / "site-repo"

    dest.mkdir()
    (dest / ".git").mkdir()
    (dest / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    tokens = {
        "CNAME": "politicianwatch.grokforum.site\n",
        "README.md": "SITE README TOKEN-README\n",
        "LICENSE": "SITE LICENSE TOKEN-LICENSE\n",
        "LICENSE-DATA": "SITE LICENSE-DATA TOKEN-DATA\n",
        "COMMERCIAL.md": "SITE COMMERCIAL TOKEN-COMMERCIAL\n",
    }
    for name, body in tokens.items():
        (dest / name).write_text(body, encoding="utf-8")
    (dest / "changes").mkdir()
    keep = dest / "changes" / "RFC-KEEP.md"
    keep.write_text("SITE CHANGES TOKEN-CHANGES\n", encoding="utf-8")
    (dest / "index.html").write_text("OLD HOME\n", encoding="utf-8")
    (dest / "stale-page.html").write_text("DELETE ME\n", encoding="utf-8")
    (dest / "old-dir").mkdir()
    (dest / "old-dir" / "gone.html").write_text("DELETE ME TOO\n", encoding="utf-8")

    preserved = [dest / ".git" / "HEAD", *(dest / n for n in PRESERVED_SITE_ROOT), dest / "changes" / "RFC-KEEP.md"]
    past = time.time() - 3600
    for path in preserved:
        os.utime(path, (past, past))
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in preserved}

    # Write the build after the destination, with different sizes, so rsync's
    # default size-and-mtime quick check actually transfers the built files.
    (src / "profiles" / "example").mkdir(parents=True)
    (src / "index.html").write_text("NEW HOME FROM THIS BUILD\n", encoding="utf-8")
    (src / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    (src / "profiles" / "example" / "index.html").write_text("NEW PROFILE FROM THIS BUILD\n", encoding="utf-8")
    # A build that also contained licence-named files must not overwrite the site copies.
    (src / "LICENSE").write_text("FROM THE BUILD — must not land\n", encoding="utf-8")
    (src / "README.md").write_text("BUILD README — must not land\n", encoding="utf-8")

    cmd = argv[:-2] + [str(src) + "/", str(dest) + "/"]
    subprocess.run(cmd, check=True, capture_output=True, text=True)

    for path, (data, mtime_ns) in before.items():
        assert path.read_bytes() == data
        assert path.stat().st_mtime_ns == mtime_ns
    assert (dest / "index.html").read_text(encoding="utf-8") == "NEW HOME FROM THIS BUILD\n"
    assert (dest / "robots.txt").read_text(encoding="utf-8") == "User-agent: *\nDisallow: /\n"
    assert (dest / "profiles" / "example" / "index.html").read_text(encoding="utf-8") == "NEW PROFILE FROM THIS BUILD\n"
    assert not (dest / "stale-page.html").exists()
    assert not (dest / "old-dir").exists()
    # Source licence-named files were excluded, not copied over the site copies.
    assert (dest / "LICENSE").read_text(encoding="utf-8") == tokens["LICENSE"]
    assert (dest / "README.md").read_text(encoding="utf-8") == tokens["README.md"]
    assert (dest / "changes" / "RFC-KEEP.md").read_text(encoding="utf-8") == "SITE CHANGES TOKEN-CHANGES\n"


def test_publish_rsync_updates_same_size_same_mtime_pages_and_keeps_site_tests(tmp_path: Path) -> None:
    """CHG-PW-038: the 8 Dec 2026 publish left 135 of 269 profile pages on the 5 Dec stamp.

    Those pages had the same size as the new build (the stamp and build id changed but the
    byte length did not). With matching mtimes, rsync's quick check skipped them. The same
    run's --delete removed the site repo's tests/test_health_line_limits.py.
    """
    if shutil.which("rsync") is None:
        pytest.skip("rsync is not installed")
    argv = publish_rsync_argv()
    src = tmp_path / "site"
    dest = tmp_path / "site-repo"
    (src / "profiles" / "example").mkdir(parents=True)
    (dest / "profiles" / "example").mkdir(parents=True)
    old_page = '<time datetime="2026-12-05T11:19:42+02:00">5 December 2026, 11:19 SAST</time> B20261205T091942Z\n'
    new_page = '<time datetime="2026-12-07T10:45:37+02:00">7 December 2026, 10:45 SAST</time> B20261208T111042Z\n'
    assert len(old_page.encode()) == len(new_page.encode())
    (dest / "profiles" / "example" / "index.html").write_text(old_page, encoding="utf-8")
    (src / "profiles" / "example" / "index.html").write_text(new_page, encoding="utf-8")
    (dest / "tests").mkdir()
    site_test = dest / "tests" / "test_health_line_limits.py"
    site_test.write_text("SITE TESTS TOKEN\n", encoding="utf-8")

    same = 1_765_188_642  # one fixed second for source and destination
    for path in (src / "profiles" / "example" / "index.html", dest / "profiles" / "example" / "index.html"):
        os.utime(path, (same, same))

    cmd = argv[:-2] + [str(src) + "/", str(dest) + "/"]
    subprocess.run(cmd, check=True, capture_output=True, text=True)

    assert (dest / "profiles" / "example" / "index.html").read_text(encoding="utf-8") == new_page
    assert site_test.read_text(encoding="utf-8") == "SITE TESTS TOKEN\n"


def test_nightly_site_build_does_not_set_data_refresh_to_build_time() -> None:
    """The health line follows data/refresh.json; a nightly must not stamp the build clock."""
    build = next(s for s in wf()["jobs"]["build"]["steps"] if (s.get("name") or "") == "Build site")
    script = build.get("run") or ""
    assert "PW_DATA_REFRESHED" not in script
    assert "datetime.now" not in script



def github_guard_script() -> str:
    """The case-insensitive .github guard lines from the publish step."""
    script = "\n".join(s.get("run") or "" for s in wf()["jobs"]["publish"]["steps"])
    start = script.index("github_paths=\"$(find _site -iname '.github'")
    end = script.index("fi\n", start) + 3
    return "set -eu\n" + script[start:end] + "echo copied\n"


def test_github_guard_runs_before_rsync() -> None:
    script = "\n".join(s.get("run") or "" for s in wf()["jobs"]["publish"]["steps"])
    assert script.index("find _site -iname '.github'") < script.index("rsync -a")


@pytest.mark.parametrize("name", [".github", ".GitHub", ".GITHUB", ".gItHuB"])
def test_github_guard_refuses_any_letter_case(tmp_path: Path, name: str) -> None:
    (tmp_path / "_site" / name).mkdir(parents=True)
    (tmp_path / "_site" / name / "evil.yml").write_text("x\n")
    r = subprocess.run(["bash", "-c", github_guard_script()], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode != 0
    assert "nothing published" in r.stdout
    assert "copied" not in r.stdout


def test_github_guard_allows_a_build_without_github(tmp_path: Path) -> None:
    (tmp_path / "_site" / "profiles").mkdir(parents=True)
    (tmp_path / "_site" / "github.html").write_text("x\n")
    r = subprocess.run(["bash", "-c", github_guard_script()], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "copied" in r.stdout
