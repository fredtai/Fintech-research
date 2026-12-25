#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -m pip check
python ci/catalog.py --check
python ci/evaluate.py
python -m ruff check --isolated --select E9,F scripts mcp-server tests ci
python -m coverage run --source=scripts,mcp-server -m unittest discover -s tests -v
python -m coverage run --append --source=scripts,mcp-server scripts/valuation.py --demo > /dev/null
python -m coverage run --append --source=scripts,mcp-server scripts/forensic.py --demo-healthy > /dev/null
python -m coverage run --append --source=scripts,mcp-server scripts/forensic.py --demo-manipulative > /dev/null
python -m coverage report -m --fail-under=90
