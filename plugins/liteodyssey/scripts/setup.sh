#!/usr/bin/env bash
# Print the managed Python path; setup progress goes to stderr.
set -euo pipefail
PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_DIR="${LITEODYSSEY_INSTALL_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/liteodyssey}"
ENV_DIR="$STATE_DIR/python-0.1.0"

if [[ -x "$ENV_DIR/bin/python" ]] && \
   [[ -f "$ENV_DIR/liteodyssey-requirements.txt" ]] && \
   cmp -s "$PLUGIN_DIR/requirements.txt" "$ENV_DIR/liteodyssey-requirements.txt" && \
   "$ENV_DIR/bin/python" -c 'import requests' >/dev/null 2>&1; then
  printf '%s\n' "$ENV_DIR/bin/python"
  exit 0
fi

if command -v uv >/dev/null 2>&1; then
  UV_BIN="$(command -v uv)"
elif [[ -x "$STATE_DIR/uv/uv" ]]; then
  UV_BIN="$STATE_DIR/uv/uv"
else
  command -v curl >/dev/null 2>&1 || { echo "Install curl, then retry setup." >&2; exit 2; }
  mkdir -p "$STATE_DIR"
  echo "Preparing liteOdyssey's setup utility..." >&2
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 \
    https://astral.sh/uv/install.sh | UV_UNMANAGED_INSTALL="$STATE_DIR/uv" sh >&2
  UV_BIN="$STATE_DIR/uv/uv"
fi

mkdir -p "$STATE_DIR"
if [[ ! -x "$ENV_DIR/bin/python" ]]; then
  echo "Preparing liteOdyssey's Python environment..." >&2
  "$UV_BIN" venv --quiet --managed-python --python 3.13 "$ENV_DIR" >&2
fi
"$UV_BIN" pip install --quiet --python "$ENV_DIR/bin/python" -r "$PLUGIN_DIR/requirements.txt" >&2
cp "$PLUGIN_DIR/requirements.txt" "$ENV_DIR/liteodyssey-requirements.txt"
printf '%s\n' "$ENV_DIR/bin/python"
