#!/usr/bin/env bash
# Inspect the packages actually installed for this interpreter, including transitives.
set -euo pipefail
audit_env=$(mktemp -d)
python -m venv "$audit_env"
"$audit_env/bin/python" -m pip install --quiet pip-audit==2.10.1
PIPAPI_PYTHON_LOCATION="$(command -v python)" "$audit_env/bin/pip-audit" --strict --progress-spinner off --path "$(python -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
