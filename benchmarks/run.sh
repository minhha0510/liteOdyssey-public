#!/usr/bin/env bash
# Use the same managed Python as the plugin, without shell activation.
set -euo pipefail
BENCHMARK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="$(bash "$BENCHMARK_DIR/../plugins/liteodyssey/scripts/setup.sh")"
SCRIPT_NAME="${1:-validate_cases.py}"
if [[ $# -gt 0 ]]; then shift; fi
case "$SCRIPT_NAME" in
  prepare_case.py|validate_cases.py|score_predictions.py) ;;
  *) echo "Choose prepare_case.py, validate_cases.py, or score_predictions.py." >&2; exit 2 ;;
esac
export PYTHONDONTWRITEBYTECODE=1
exec "$PYTHON_BIN" "$BENCHMARK_DIR/$SCRIPT_NAME" "$@"
