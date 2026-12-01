# CHG-PW-022 — Preserve licence files during nightly publish

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner GO on 1 December 2026 (t930u), relayed by the orchestrator: patch the nightly publish so the 03:30 SAST nightly does not wipe `LICENSE`, `LICENSE-DATA` and `COMMERCIAL.md` from `politicianwatch-site`. The 30 Nov 2026 nightly `cd2e6796` had deleted them because rsync only kept `CNAME` and `README.md`; a later deploy `5b73286e` restored them. That instruction covers this DEV branch only. |
| Author / builder | author bot |
| Reviewers | two reviewers |
| Change authority | Owner (GO on the exact head to push or merge). Push and merge need a separate owner GO naming the exact head. |
| Type | Standard — low (publish rsync preserve list only; no profile facts, no site-output change, no change to the publish gate) |
| Environment | DEV. The publish gate and `PW_PUBLISH_ENABLED` are unchanged. Nothing is deployed to `politicianwatch-site`. Because nightly publish is already enabled, a later merge GO for this head must also cover the next nightly (or a same-day) publish to `politicianwatch-site`. |
| CIs affected | Nightly publish step in `.github/workflows/nightly.yml` (rsync from `_site/` to the checked-out `politicianwatch-site`). No other workflow or script. |
| Linked records | CHG-PW-008 (nightly build and gated publish). The licence files themselves were added to `politicianwatch-sa` and restored on `politicianwatch-site` outside this change. |
| Branch | `politicianwatch-sa` `dev/chg-pw-022-nightly-licence-preserve`, from `origin/main` `eab0af16b72250ae436cb2d5013d13675e290880` |
| Pre-change commit (rollback SHA) | `eab0af16b72250ae436cb2d5013d13675e290880` (CHG-PW-019/020/021 squash of 1 Dec 2026 14:37:50 SAST, reviewed head `ece104e76c87d6275e93264d3cb67cd5ae917325`; parent licence commit `7833957fdaf2e9b96aa7c62f8e1242f4fa8a28da`) |
| Numbering | Next free `CHG-PW` number after 021. `itil/changes` on `origin/main` has 001–021. No other `022` branch or record was present in this repository when this branch was created. |

## What changes

1. **`.github/workflows/nightly.yml` publish step.** The rsync that copies `_site/` over the checked-out `politicianwatch-site` already used `--delete` and excluded `.git`, `CNAME` and `README.md`. It now also excludes `LICENSE`, `LICENSE-DATA` and `COMMERCIAL.md`. `--delete-excluded` is not added, so excluded names already on the destination are kept. The exact command is:

   ```
   rsync -a --delete --exclude .git --exclude CNAME --exclude README.md --exclude LICENSE --exclude LICENSE-DATA --exclude COMMERCIAL.md _site/ site-repo/
   ```

   The step name now says that CNAME, README, and licence files are kept. The publish `if` (main, green build, `PW_PUBLISH_ENABLED == 'true'`), the site-publish environment, the deploy-key fail-closed check, and the push to `politicianwatch-site` `main` are unchanged.

2. **`tests/test_nightly_workflow.py`.** A test reads `nightly.yml`, extracts the rsync argv, and requires those exact exclude patterns, `-a`, `--delete`, and the absence of `--delete-excluded`. A second test runs that same argv (only the source and destination paths substituted) against a temporary destination that already holds `CNAME`, `README.md`, `LICENSE`, `LICENSE-DATA`, `COMMERCIAL.md` and a `.git` directory, plus a stale page. It asserts that the five preserved root files and `.git` survive byte-for-byte with unchanged mtimes, that stale files are removed, and that built site files are copied. If the `rsync` binary is missing the second test is skipped; it was present and the test ran it.

3. **Records.** This RFC, STATUS, and the change log.

## What stays

The publish gate, `PW_PUBLISH_ENABLED`, the site-publish environment, the deploy-key check, checkout pins, job permissions, live-check and record jobs, `scripts/record-nightly.sh`, CNAME, DNS, Pages settings, robots, noindex, the DRAFT banner, profile data, the site builder, and `politicianwatch-site` itself (this change does not publish). Other `--exclude` names already present (`.git`, `CNAME`, `README.md`) stay. No site output is committed.

## POPIA

Workflow exclude list and a synthetic rsync fixture only. No personal details, new profile facts, or new sources are added. The licence files already on the site repository are not edited.

## How to revert

On this branch, revert the implementation commit. After a later squash-merge: `git revert <squash commit>`; `main` returns to `eab0af16b72250ae436cb2d5013d13675e290880` for this change. A revert would restore the previous rsync exclude list (`.git`, `CNAME`, `README.md` only). If a later nightly then ran with that older list, `LICENSE`, `LICENSE-DATA` and `COMMERCIAL.md` would again be deleted from `politicianwatch-site`. Do not publish after such a revert until a follow-up restores the preserve list.

## Testing (evidence)

Recorded in the STATUS history row and the PR body draft (written outside the repo):

- `uv run pytest -q`: 156 passed in 15.52s (two new tests; collected count was 154 before this change). The live rsync test ran `rsync` 3.5.0 and passed; it was not skipped.
- `actionlint` and `zizmor --offline` on `nightly.yml`, and `gitleaks`: recorded in the PR body draft.
- Review kit on the committed head versus `origin/main`.

## Seen, not touched

- STATUS Current bullets and change-log outcomes for CHG-PW-019, CHG-PW-020 and CHG-PW-021 still describe those RFCs as awaiting a push and merge GO, even though they landed on `origin/main` as the squash `eab0af16b72250ae436cb2d5013d13675e290880` on 1 Dec 2026 14:37:50 SAST. Those records are left as they stand.
- CHG-PW-008 still describes the publish rsync as keeping only `CNAME` and `README.md`. That closed record is not rewritten.
- rsync `-a` still uses the default size-and-mtime quick check (no `--checksum`). A same-size content change can be skipped when the destination mtime is newer. The workflow checks out `politicianwatch-site` after it downloads the build artifact, so that edge case already existed and is not changed here. The new test uses different file sizes so the built files are actually transferred.
- `scripts/record-nightly.sh` is unchanged.
- The `politicianwatch-site` repository is not modified or published as part of this change.
- Indexing policy, robots, DRAFT banner, CSP, CNAME, DNS, Pages settings, and the publish gate.

## Approval

The owner's instruction as relayed covers this DEV branch only. Push and merge need a separate owner GO naming the exact head.
