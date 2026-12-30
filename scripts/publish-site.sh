#!/usr/bin/env bash
# publish a checked site commit to GrokForum/politicianwatch-site.
#
# Run from the root of the checked-out site repository, after the publishing commit has
# been made on top of the site's main. The script:
#   1. refuses to continue unless origin is the site repository and the commit is a
#      fast-forward of the site's main that leaves .github/ unchanged;
#   2. pushes the commit to a publishing branch publish/<run id>-<attempt> (never forced);
#      the site repository opens a pull request from that branch to main;
#   3. waits until the site repository's pull-request check "pr-check / build-and-test"
#      has completed with success for exactly that commit, from a push run;
#   4. waits until an open pull request from that branch to main has exactly that commit
#      as its head;
#   5. checks again that the site's main has not moved and .github/ is unchanged;
#   6. merges the pull request by fast-forwarding the site's main to exactly that checked
#      commit (never forced). GitHub marks the pull request merged when its head reaches
#      main. The push uses the publishing deploy key, so GitHub Pages rebuilds the site;
#      a merge made with a workflow token would not start a Pages build.
# Any failed, cancelled, missing or timed-out check, a missing pull request, a moved main,
# a changed .github/, or an unexpected remote stops the run before main is updated. Nothing is published
# unless every step succeeds.
set -euo pipefail

SITE_REPO="GrokForum/politicianwatch-site"
CHECK_NAME="pr-check / build-and-test"
CHECK_WORKFLOW=".github/workflows/pr-check.yml"
WAIT_SECONDS="${PW_CHECK_WAIT_SECONDS:-1200}"
POLL_SECONDS="${PW_CHECK_POLL_SECONDS:-20}"

fail() { echo "::error::$*; site main not updated" >&2; exit 1; }

[[ "${GITHUB_RUN_ID:-}" =~ ^[0-9]+$ ]] || fail "GITHUB_RUN_ID is missing or not numeric"
[[ "${GITHUB_RUN_ATTEMPT:-}" =~ ^[0-9]+$ ]] || fail "GITHUB_RUN_ATTEMPT is missing or not numeric"
[[ "$WAIT_SECONDS" =~ ^[0-9]+$ ]] || fail "PW_CHECK_WAIT_SECONDS is not numeric"
[[ "$POLL_SECONDS" =~ ^[0-9]+$ ]] || fail "PW_CHECK_POLL_SECONDS is not numeric"
command -v gh >/dev/null 2>&1 || fail "gh is not available to read the check result"

# When the deploy key is supplied, use it for this run only, with GitHub's pinned host key.
key_dir=""
cleanup() { if [ -n "$key_dir" ]; then rm -rf "$key_dir"; fi; }
trap cleanup EXIT
if [ -n "${PW_SITE_DEPLOY_KEY:-}" ]; then
  key_dir="$(mktemp -d)"
  chmod 700 "$key_dir"
  printf '%s\n' "$PW_SITE_DEPLOY_KEY" > "$key_dir/key"
  chmod 600 "$key_dir/key"
  printf '%s\n' "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl" > "$key_dir/known_hosts"
  export GIT_SSH_COMMAND="ssh -i $key_dir/key -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$key_dir/known_hosts"
fi

url="$(git config --get remote.origin.url)"
case "$url" in
  "git@github.com:${SITE_REPO}.git" | "ssh://git@github.com/${SITE_REPO}.git" | "https://github.com/${SITE_REPO}.git" | "https://github.com/${SITE_REPO}") ;;
  *) fail "origin is not ${SITE_REPO}" ;;
esac

candidate="$(git rev-parse HEAD)"
stage="publish/${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
owner="${SITE_REPO%%/*}"

git_dir_tree() { git rev-parse --quiet --verify "$1:.github" || echo "absent"; }

check_main_unchanged() {
  git fetch --quiet origin main || fail "cannot fetch the site's main"
  local main
  main="$(git rev-parse origin/main)"
  if [ "$main" != "$base" ]; then
    fail "the site's main moved from ${base} to ${main} during publishing"
  fi
  if [ "$(git_dir_tree "$candidate")" != "$(git_dir_tree "$main")" ]; then
    fail "the publishing commit changes .github/ in the site repository"
  fi
}

git fetch --quiet origin main || fail "cannot fetch the site's main"
base="$(git rev-parse origin/main)"
[ "$candidate" != "$base" ] || fail "the publishing commit is the same as the site's main"
git merge-base --is-ancestor "$base" "$candidate" || fail "the publishing commit is not a fast-forward of the site's main"
check_main_unchanged

# Push the commit to a publishing branch that main's rules do not cover. A plain push: an existing
# branch with that name makes the push fail instead of being overwritten.
git push --quiet origin "${candidate}:refs/heads/${stage}" || fail "cannot push the publishing branch ${stage}"
echo "Staged ${candidate} on ${stage}; waiting for \"${CHECK_NAME}\"."

deadline=$((SECONDS + WAIT_SECONDS))
while :; do
  runs=""
  if ! runs="$(gh api --method GET "repos/${SITE_REPO}/actions/runs" \
        -f head_sha="$candidate" -f event=push -f per_page=100 \
        --jq '.workflow_runs[] | [.id, .path, .head_sha, .event, .status, (.conclusion // "")] | @tsv' 2>&1)"; then
    echo "Cannot read check runs yet: ${runs}"
    runs=""
    api_failed=1
  else
    api_failed=0
  fi
  latest_id=0
  latest_status=""
  latest_conclusion=""
  while IFS=$'\t' read -r id path sha event status conclusion; do
    [ -n "${id:-}" ] || continue
    [ "$path" = "$CHECK_WORKFLOW" ] || continue
    [ "$sha" = "$candidate" ] || continue
    [ "$event" = "push" ] || continue
    if [[ "$id" =~ ^[0-9]+$ ]] && [ "$id" -gt "$latest_id" ]; then
      latest_id="$id"
      latest_status="$status"
      latest_conclusion="$conclusion"
    fi
  done <<< "$runs"

  if [ "$api_failed" = 0 ] && [ "$latest_id" != 0 ] && [ "$latest_status" = "completed" ]; then
    if [ "$latest_conclusion" = "success" ]; then
      echo "Check \"${CHECK_NAME}\" passed for ${candidate} (run ${latest_id})."
      break
    fi
    fail "check \"${CHECK_NAME}\" for ${candidate} finished with \"${latest_conclusion}\""
  fi
  if [ "$SECONDS" -ge "$deadline" ]; then
    fail "check \"${CHECK_NAME}\" for ${candidate} did not succeed within ${WAIT_SECONDS} seconds"
  fi
  sleep "$POLL_SECONDS"
done

# Require an open pull request from the publishing branch to main whose head is exactly
# the checked commit.
pr_number=""
deadline=$((SECONDS + WAIT_SECONDS))
while :; do
  prs=""
  if prs="$(gh api --method GET "repos/${SITE_REPO}/pulls"         -f head="${owner}:${stage}" -f base=main -f state=open -f per_page=100 \
        --jq '.[] | [.number, .head.sha, .head.ref, .base.ref, .state] | @tsv' 2>&1)"; then
    while IFS=$'	' read -r number head_sha head_ref base_ref state; do
      [ -n "${number:-}" ] || continue
      if [[ "$number" =~ ^[0-9]+$ ]] && [ "$head_sha" = "$candidate" ] && [ "$head_ref" = "$stage" ] \
          && [ "$base_ref" = "main" ] && [ "$state" = "open" ]; then
        pr_number="$number"
      fi
    done <<< "$prs"
  else
    echo "Cannot read pull requests yet: ${prs}"
  fi
  [ -z "$pr_number" ] || break
  if [ "$SECONDS" -ge "$deadline" ]; then
    fail "no open pull request from ${stage} to main with head ${candidate} within ${WAIT_SECONDS} seconds"
  fi
  sleep "$POLL_SECONDS"
done
echo "Pull request #${pr_number} is open from ${stage} to main at ${candidate}."

check_main_unchanged
git push origin "${candidate}:refs/heads/main" || fail "fast-forward merge of pull request #${pr_number} was rejected"
git fetch --quiet origin main || fail "cannot confirm the site's main after publishing"
[ "$(git rev-parse origin/main)" = "$candidate" ] || fail "the site's main is not ${candidate} after publishing"
echo "Merged pull request #${pr_number}: ${SITE_REPO} main is now ${candidate}."
