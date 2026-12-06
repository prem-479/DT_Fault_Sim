#!/usr/bin/env bash
set -euo pipefail
ROOT="$(pwd)"
if [[ ! -f "$ROOT/l/Fault_Simluator_Assembly.STEP" || ! -f "$ROOT/src/web_server.py" || ! -f "$ROOT/web/viewer.html" ]]; then
  echo "Run this from the project root containing l/, src/ and web/." >&2
  exit 2
fi
if [[ -f "$ROOT/.venv/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "$ROOT/.venv/bin/activate"
fi
python scripts/validate_release.py
python scripts/audit_step_units.py
python scripts/generate_reference_suite.py
python scripts/complete_geometry.py
python scripts/validate_project.py
python scripts/validate_api.py
exec uvicorn src.web_server:app --host 127.0.0.1 --port 8000
