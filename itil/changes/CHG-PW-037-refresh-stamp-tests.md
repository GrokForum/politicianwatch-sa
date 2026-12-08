# CHG-PW-037 — pin refresh-stamp tests to `data/refresh.json`

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner GO, 8 December 2026, 12:52 SAST. Build and draft pull request only. |
| Type | Standard-low (test fix; no data, schema or publish change) |
| Environment | DEV. Draft pull request only. No merge or deploy in this change. |
| Branch | `dev/fix-refresh-stamp-tests-2026-12-08` from `origin/main` `1ce018e7b370d4fe54bdc1d5668424bb7a18687c` |
| Pre-change commit (rollback SHA) | `1ce018e7b370d4fe54bdc1d5668424bb7a18687c` |
| Numbering | `CHG-PW-037`: next number after 036. |

## What changes

The scheduled publish on 8 December 2026 failed two tests that still hard-code the 5 December 2026, 11:19 SAST stamp, while `data/refresh.json` records 7 December 2026, 10:45 SAST.

- `tests/test_health_line.py` (`test_default_refresh_is_the_recorded_data_time_not_the_build_clock`)
- `tests/test_site.py` (`test_manifest_and_jekyll_config`)

Both now read the stamp from `data/refresh.json` through `load_refresh()`. Only those test-file changes are carried over from the earlier held commit. No other file from that pull request is included. `data/refresh.json` is not changed.

## Rollback

Leave the pull request unmerged, or `git revert` this commit. Pre-change commit `1ce018e7b370d4fe54bdc1d5668424bb7a18687c`.

## Review follow-up

`tests/test_site.py` (`test_manifest_and_jekyll_config`) no longer checks that the text `changes/` appears somewhere in `_config.yml`. The file comment already contains `changes/`, so that substring check would still pass if the `- changes/` exclude entry were removed. The test now parses the YAML `exclude` list and requires `README.md` and `changes/` to be entries in that list.
