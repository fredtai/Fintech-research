#!/usr/bin/env bash
# Publish the exact verified artifact for the tested main commit.
set -euo pipefail
cd "$(dirname "$0")/.."
test "$GITHUB_REF" = refs/heads/main
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
tag=$(python3 ci/version.py)
test "$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)" = "$GITHUB_SHA"
latest=$(gh api "repos/$GITHUB_REPOSITORY/releases/latest" --jq .tag_name)
if [[ "$tag" == "$latest" ]]; then
  echo "Already published $tag. Retaining the existing release."
  exit 0
fi
test "$(printf '%s\n' "$latest" "$tag" | sort -V | tail -1)" = "$tag"
existing=$(gh api "repos/$GITHUB_REPOSITORY/git/matching-refs/tags/$tag" --jq ".[] | select(.ref == \"refs/tags/$tag\") | .ref")
test -z "$existing"
cd dist
sha256sum -c research.zip.sha256
asset="fintech-equity-research_${tag}.zip"
mv research.zip "$asset"
sha256sum "$asset" > "$asset.sha256"
demo="research-demo.html"
unzip -p "$asset" fintech-equity-research/docs/index.html > "$demo"
cmp "$demo" ../docs/index.html
sha256sum "$demo" > "$demo.sha256"
global="global-workbench.html"
unzip -p "$asset" fintech-equity-research/docs/global.html > "$global"
cmp "$global" ../docs/global.html
sha256sum "$global" > "$global.sha256"
gh release create "$tag" --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" --title "$tag — Fintech Equity Research" \
  --generate-notes --notes-start-tag "$latest" "$asset" "$asset.sha256" "$demo" "$demo.sha256" "$global" "$global.sha256"
test "$(gh api "repos/$GITHUB_REPOSITORY/commits/$tag" --jq .sha)" = "$GITHUB_SHA"
for file in "$asset" "$asset.sha256" "$demo" "$demo.sha256" "$global" "$global.sha256"; do
  digest=$(sha256sum "$file" | cut -d ' ' -f1)
  remote=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$tag" --jq ".assets[] | select(.name == \"$file\") | .digest")
  test "$remote" = "sha256:$digest"
done
