#!/usr/bin/env bash
# CHG-PW-059: land a weekly data refresh on main through a pull request.
#
# Usage: scripts/refresh-pr.sh [branch]
#
# Run from the repository root on a refresh branch (default: the current branch) whose
# commits are already committed. The script:
#   1. refuses to run on main, with uncommitted changes, or unless origin is this repository;
#   2. pushes the branch to origin (never forced) and opens a pull request to main if none
#      is open for the branch;
#   3. waits until the pull-request check "pr-check / build-and-test" has completed with
#      success for exactly the branch head;
#   4. squash-merges the pull request with --match-head-commit, so a changed head is refused.
# A failed, cancelled, missing or timed-out check, or a closed pull request, stops the run
# before main changes. The script never pushes to main and never uses a bypass.
set -euo pipefail

REPO="GrokForum/politicianwatch-sa"
CHECK_NAME="pr-check / build-and-test"
WAIT_SECONDS="${PW_CHECK_WAIT_SECONDS:-1800}"
POLL_SECONDS="${PW_CHECK_POLL_SECONDS:-30}"

fail() { echo "refresh-pr: $*; main not changed" >&2; exit 1; }

[[ "$WAIT_SECONDS" =~ ^[0-9]+$ ]] || fail "PW_CHECK_WAIT_SECONDS is not numeric"
[[ "$POLL_SECONDS" =~ ^[0-9]+$ ]] || fail "PW_CHECK_POLL_SECONDS is not numeric"
command -v gh >/dev/null 2>&1 || fail "gh is not available"

branch="${1:-$(git rev-parse --abbrev-ref HEAD)}"
[ "$branch" != "main" ] && [ "$branch" != "HEAD" ] || fail "run this on a refresh branch, not main"
git check-ref-format --branch "$branch" >/dev/null 2>&1 || fail "invalid branch name"
[ "$(git rev-parse --abbrev-ref HEAD)" = "$branch" ] || fail "check out ${branch} first"
[ -z "$(git status --porcelain)" ] || fail "uncommitted changes; commit them on the branch first"

url="$(git config --get remote.origin.url)"
case "$url" in
  "git@github.com:${REPO}.git" | "ssh://git@github.com/${REPO}.git" | "https://github.com/${REPO}.git" | "https://github.com/${REPO}") ;;
  *) fail "origin is not ${REPO}" ;;
esac

git fetch --quiet origin main || fail "cannot fetch origin main"
head="$(git rev-parse HEAD)"
[ "$head" != "$(git rev-parse origin/main)" ] || fail "the branch has no commits beyond main"
git merge-base --is-ancestor origin/main "$head" || fail "the branch is not up to date with origin main; merge main into it first"

git push --quiet origin "HEAD:refs/heads/${branch}" || fail "cannot push ${branch}"

pr="$(gh pr list --repo "$REPO" --head "$branch" --base main --state open --json number --jq '.[0].number // empty')" \
  || fail "cannot list pull requests"
if [ -z "$pr" ]; then
  gh pr create --repo "$REPO" --base main --head "$branch" \
    --title "Weekly data refresh (${branch})" \
    --body "Weekly data refresh from ${branch}. It reaches main only after the pull-request check passes on this head." \
    >/dev/null || fail "cannot open the pull request"
  pr="$(gh pr list --repo "$REPO" --head "$branch" --base main --state open --json number --jq '.[0].number // empty')" \
    || fail "cannot list pull requests"
fi
[[ "$pr" =~ ^[0-9]+$ ]] || fail "no open pull request for ${branch}"
echo "Pull request #${pr} is open for ${branch} at ${head}; waiting for \"${CHECK_NAME}\"."

deadline=$((SECONDS + WAIT_SECONDS))
while :; do
  view="$(gh pr view "$pr" --repo "$REPO" --json state,headRefOid,statusCheckRollup 2>/dev/null \
    | python3 -c '
import json, sys
name = sys.argv[1]
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
rows = []
for c in d.get("statusCheckRollup") or []:
    if c.get("name") == name or c.get("context") == name:
        rows.append(c.get("conclusion") or c.get("state") or "")
print("\t".join([d.get("state") or "", d.get("headRefOid") or "", ",".join(rows)]))
' "$CHECK_NAME" || true)"
  state=""; pr_head=""; checks=""
  IFS=$'\t' read -r state pr_head checks <<< "$view" || true
  if [ "$state" = "MERGED" ]; then
    echo "Pull request #${pr} is already merged."
    exit 0
  fi
  if [ -n "$state" ] && [ "$state" != "OPEN" ]; then
    fail "pull request #${pr} is ${state}"
  fi
  if [ -n "$pr_head" ] && [ "$pr_head" != "$head" ]; then
    fail "pull request #${pr} head is ${pr_head}, not ${head}"
  fi
  if [ "$state" = "OPEN" ] && [ "$pr_head" = "$head" ] && [ -n "$checks" ]; then
    IFS=',' read -r -a results <<< "$checks"
    pending=0
    for c in "${results[@]}"; do
      case "$c" in
        SUCCESS) ;;
        "" | PENDING | QUEUED | IN_PROGRESS | EXPECTED | WAITING | REQUESTED) pending=1 ;;
        *) fail "check \"${CHECK_NAME}\" on pull request #${pr} is ${c}" ;;
      esac
    done
    if [ "$pending" = 0 ]; then
      echo "Check \"${CHECK_NAME}\" passed on ${head}."
      break
    fi
  fi
  if [ "$SECONDS" -ge "$deadline" ]; then
    fail "check \"${CHECK_NAME}\" on pull request #${pr} did not succeed within ${WAIT_SECONDS} seconds"
  fi
  sleep "$POLL_SECONDS"
done

git fetch --quiet origin main || fail "cannot fetch origin main"
git merge-base --is-ancestor origin/main "$head" || fail "main moved and the branch is no longer up to date"
gh pr merge "$pr" --repo "$REPO" --squash --match-head-commit "$head" || fail "merge of pull request #${pr} was refused"
merged="$(gh pr view "$pr" --repo "$REPO" --json state --jq .state)" || fail "cannot confirm the merge"
[ "$merged" = "MERGED" ] || fail "pull request #${pr} is ${merged} after the merge attempt"
echo "Merged pull request #${pr} into main."
