#!/usr/bin/env bash
# Run locally for the reviewed PR corresponding to this checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
pr=${1:?Provide the reviewed pull request number}
[[ "$pr" =~ ^[0-9]+$ ]]
test -z "$(git status --porcelain)"
sha=$(git rev-parse HEAD)
branch=$(git branch --show-current)
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
test "$repo" = fredtai/fintech-equity-research
gh pr checks "$pr" --watch --interval 8
gh pr view "$pr" --json state,isDraft,isCrossRepository,headRefName,headRefOid,baseRefName,mergeStateStatus,reviewDecision,statusCheckRollup |
  jq -e --arg sha "$sha" --arg branch "$branch" '
    .state == "OPEN" and .baseRefName == "main" and .headRefName == $branch and
    .headRefOid == $sha and .isDraft == false and .isCrossRepository == false and
    .mergeStateStatus == "CLEAN" and (.reviewDecision == "" or .reviewDecision == "APPROVED") and
    ([.statusCheckRollup[] | select(.workflowName == "Research checks" and .conclusion == "SUCCESS") | .name]
      | contains(["verify (3.11)", "verify (3.12)", "package"]))'
git fetch origin main
git merge-base --is-ancestor FETCH_HEAD "$sha"
tag=$(python3 ci/version.py)
latest=$(gh api "repos/$repo/releases/latest" --jq .tag_name)
test "$latest" != "$tag"
test "$(printf '%s\n' "$latest" "$tag" | sort -V | tail -1)" = "$tag"
existing=$(git ls-remote --tags origin "refs/tags/$tag")
test -z "$existing"
gh pr merge "$pr" --merge --match-head-commit "$sha"
