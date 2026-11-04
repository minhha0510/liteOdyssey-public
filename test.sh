#!/usr/bin/env bash
set -euo pipefail
RELEASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="$(bash "$RELEASE_DIR/plugins/liteodyssey/scripts/setup.sh")"
export PYTHONDONTWRITEBYTECODE=1
exec "$PYTHON_BIN" -m unittest discover -s "$RELEASE_DIR/tests" -v
