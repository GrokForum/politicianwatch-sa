# CHG-PW-038 — publish rsync uses `--checksum` and keeps the site repo's `tests/`

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner GO, 8 December 2026, 15:03 SAST: fix the publish step in this repository, merge after two passes, and re-publish with indexing off. This change is the pull request only; merge and re-publish are separate steps. |
| Type | Standard-low (publish copy flags only; no data, schema or page-content change) |
| Environment | DEV. Pull request only. No merge, publish or dispatch in this change. |
| Branch | `fix/chg-pw-038-publish-rsync` from `origin/main` `0073487dad9e91f3526e050639ff781724304615` |
| Pre-change commit (rollback SHA) | `0073487dad9e91f3526e050639ff781724304615` |
| Numbering | `CHG-PW-038`: next number after 037. |

## Problem

The publish job of nightly run 48047026890 (8 December 2026) copied the build artifact over `politicianwatch-site` and pushed site commit `843e0ed1`. The build artifact held 269 profile pages, all stamped 7 December 2026, 10:45 SAST. After the copy, the site repo had 134 profile pages with that stamp and 135 with the 5 December 2026, 11:19 SAST stamp and footer `Build B20261205T091942Z`. The live check then failed on those 135 pages ("missing or incorrect site-wide health line").

- The 135 pages are not orphans. The build still produces every one of them, and the home page links all 269.
- Each stale page is byte-identical to the pre-publish site commit `3888b7a8`. It differs from the new build only in the health-line stamp and the footer build id, 20 bytes, and the byte length is unchanged.
- The publish copy is `rsync -a --delete`. Without `--checksum`, rsync uses a quick check and skips a file when its size and modification time match, even if the content differs. A local replay of the same rsync from the artifact onto `3888b7a8` copied all 269 profile pages when the modification times differed, and copied none of them when source and destination modification times were set equal.
- The same `--delete` removed `tests/test_health_line_limits.py` from `politicianwatch-site`, because the build output has no `tests/` and `tests/` was not excluded.

## What changes

`.github/workflows/nightly.yml`, publish step "Copy the build over the site repo ... and push":

```
rsync -a --checksum --delete --exclude .git --exclude CNAME --exclude README.md --exclude LICENSE --exclude LICENSE-DATA --exclude COMMERCIAL.md --exclude changes/ --exclude tests/ _site/ site-repo/
```

- `--checksum` makes rsync compare a checksum of every file whose size matches, so a same-size content change is copied whatever the modification times are.
- `--exclude tests/` keeps files under `tests/` that are already on `politicianwatch-site`. `--delete` does not remove excluded names unless `--delete-excluded` is set, and that flag stays absent.
- Every existing exclude is kept: `.git`, `CNAME`, `README.md`, `LICENSE`, `LICENSE-DATA`, `COMMERCIAL.md`, `changes/`.

`tests/test_nightly_workflow.py`:

- The pinned exclude list now ends with `tests/`, and the flag test requires `--checksum`.
- New test `test_publish_rsync_updates_same_size_same_mtime_pages_and_keeps_site_tests`: a profile page of the same byte length with a different stamp and build id, source and destination set to the same modification time, plus a `tests/` file only on the destination. The workflow's own rsync command must copy the new page and keep the destination `tests/` file.

Not changed: the publish gate (`PW_PUBLISH_ENABLED`, environment `site-publish`), the deploy key, the build, `data/refresh.json`, site content, and `politicianwatch-site` itself.

## Risk

- `--checksum` reads every file on both sides to compute checksums. The site is about 280 files, so the extra time is small.
- `--exclude tests/` means a `tests/` directory produced by a future build would not be copied to the site repo. The current build produces none.
- Excluding `tests/` does not restore the deleted `tests/test_health_line_limits.py`. Restoring it needs a separate forward commit on `politicianwatch-site`, taking the file from `3888b7a8`. Once restored, `--exclude tests/` keeps it through later publishes.

## Rollback

`git revert` this change on `main`, which restores the previous rsync line. Pre-change commit `0073487dad9e91f3526e050639ff781724304615`. A revert does not undo a publish that already ran; the site repo has its own history.

## Test plan

1. Full `pytest` suite green.
2. `tests/test_nightly_workflow.py`: flag test requires `--checksum` and the `tests/` exclude; the new same-size, same-mtime test passes.
3. Mutation checks: remove `--checksum` from the workflow and the new test fails because the old page stays; remove `--exclude tests/` and the new test fails because the destination `tests/` file is deleted.
4. After merge and a re-publish (separate owner-approved steps): every live profile page shows the `data/refresh.json` stamp, and `tests/` is present on `politicianwatch-site` if it has been restored.
