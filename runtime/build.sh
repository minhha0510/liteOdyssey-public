#!/usr/bin/env bash
# Acquire or verify reference data with a portable process-group timeout.
set -euo pipefail

RUNTIME_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$RUNTIME_DIR/OMIMs"
MODE="refresh"
BUILD_TIMEOUT="${LITEODYSSEY_BUILD_TIMEOUT:-900}"

usage() {
  cat <<'EOF'
Usage:
  build.sh [--data-dir DIR]
  build.sh --verify [--data-dir DIR]
  build.sh --clingen-only

Refresh requires curl and OMIM_API_KEY (or OMIM_DOWNLOAD_KEY). The active
Python environment enforces the wall-clock limit; GNU timeout is not required.
--verify and --clingen-only make no network requests.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --data-dir)
      [[ $# -ge 2 ]] || { echo "--data-dir requires a value" >&2; exit 2; }
      DATA_DIR="$2"
      shift 2
      ;;
    --verify) MODE="verify"; shift ;;
    --clingen-only) MODE="clingen-only"; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ "$MODE" == "refresh" ]]; then
  [[ "$BUILD_TIMEOUT" =~ ^[1-9][0-9]*$ ]] || {
    echo "LITEODYSSEY_BUILD_TIMEOUT must be a positive integer" >&2
    exit 2
  }
  python3 "$RUNTIME_DIR/scripts/run_with_timeout.py" "$BUILD_TIMEOUT" \
    bash "$RUNTIME_DIR/scripts/fetch_reference_data.sh" --data-dir "$DATA_DIR"
  unset OMIM_API_KEY OMIM_DOWNLOAD_KEY
elif [[ "$MODE" == "verify" ]]; then
  bash "$RUNTIME_DIR/scripts/fetch_reference_data.sh" --verify --data-dir "$DATA_DIR"
fi

python3 "$RUNTIME_DIR/bin/dx-clingen" batch --genes "MECP2,FKBP10" >/dev/null
echo "ClinGen local snapshot verified"
if [[ "$MODE" != "clingen-only" ]]; then
  echo "OMIM/HPO reference-data $MODE completed"
fi
