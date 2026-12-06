#!/usr/bin/env sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || { echo "Python 3 is required. Set PYTHON=python if your command is named python." >&2; exit 127; }
exec "$PYTHON" scripts/bootstrap_env.py "$@"
