#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p dist
git archive --format=zip --prefix=fintech-equity-research/ -o dist/research.zip HEAD -- \
  .mcp.json CONTRIBUTING.md LICENSE NOTICE.md SECURITY.md FORMAT.md README*.md SKILL.md requirements.txt \
  anthropic-equity-research-skills assets commands config docs mcp-server prompts scripts skills
cd dist
unzip -tq research.zip
sha256sum research.zip > research.zip.sha256
