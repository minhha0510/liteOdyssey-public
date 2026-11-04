#!/usr/bin/env bash
# Install the local plugin through the selected host's native marketplace flow.
set -euo pipefail
RELEASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="$RELEASE_DIR/plugins/liteodyssey"

case "${1:-}" in
  codex|claude) host_name="$1" ;;
  -h|--help) echo "Usage: bash install.sh codex | bash install.sh claude"; exit 0 ;;
  *) echo "Usage: bash install.sh codex | bash install.sh claude" >&2; exit 2 ;;
esac
command -v "$host_name" >/dev/null 2>&1 || {
  echo "Install $host_name first, then run this command again." >&2
  exit 2
}

bash "$PLUGIN_DIR/scripts/liteodyssey" doctor
"$host_name" plugin marketplace add "$RELEASE_DIR"
if [[ "$host_name" == "codex" ]]; then
  codex plugin add liteodyssey@liteodyssey
else
  claude plugin install liteodyssey@liteodyssey
fi
echo 'Installation complete. Start a new chat and ask: Use liteOdyssey to review this case.'
