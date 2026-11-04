#!/usr/bin/env bash
# Acquire the local reference data required by dx-omim.
# Three OMIM files are downloaded under the caller's personal access; the public
# mim2gene.txt mapping is fetched from OMIM's unauthenticated static endpoint.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUNTIME_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
DATA_DIR="$RUNTIME_DIR/OMIMs"
MODE="fetch"

usage() {
  cat <<'EOF'
Usage:
  fetch_reference_data.sh [--data-dir DIR]
  fetch_reference_data.sh --verify [--data-dir DIR]
  fetch_reference_data.sh --help

Fetch mode requires OMIM_DOWNLOAD_KEY or OMIM_API_KEY in the environment. It downloads the
current HPO annotation file, follows its declared hp.json release, generates
phenotype_mapping.json deterministically, downloads three authenticated OMIM
bulk files plus public mim2gene.txt, and archives previously installed data
before the new files are moved into place.

Verify mode is local and makes no network requests.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --data-dir)
      [[ $# -ge 2 ]] || { echo "--data-dir requires a value" >&2; exit 2; }
      DATA_DIR="$2"
      shift 2
      ;;
    --verify)
      MODE="verify"
      shift
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "$MODE" == "verify" ]]; then
  exec python3 "$SCRIPT_DIR/verify_reference_data.py" --data-dir "$DATA_DIR"
fi

python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else "Python 3.9 or newer is required")'

KEY_SOURCE=""
KEY=""
if [[ -n "${OMIM_DOWNLOAD_KEY:-}" ]]; then
  KEY_SOURCE="OMIM_DOWNLOAD_KEY"
  KEY="$OMIM_DOWNLOAD_KEY"
elif [[ -n "${OMIM_API_KEY:-}" ]]; then
  KEY_SOURCE="OMIM_API_KEY"
  KEY="$OMIM_API_KEY"
fi
unset OMIM_DOWNLOAD_KEY OMIM_API_KEY
if [[ -z "$KEY" ]]; then
  echo "OMIM_DOWNLOAD_KEY or OMIM_API_KEY is required. Obtain personal download access at https://omim.org/downloads." >&2
  exit 2
fi
if [[ ! "$KEY" =~ ^[A-Za-z0-9_-]+$ ]]; then
  echo "$KEY_SOURCE has an unexpected format; refusing the download." >&2
  exit 2
fi

mkdir -p "$DATA_DIR"
STAGING_DIR="$(mktemp -d "${TMPDIR:-/tmp}/liteodyssey-reference.XXXXXX")"
cleanup() {
  rm -rf "$STAGING_DIR"
}
trap cleanup EXIT

HPOA_URL="https://purl.obolibrary.org/obo/hp/hpoa/phenotype.hpoa"
echo "Fetching current HPO annotations..."
curl -fsSL --retry 3 --output "$STAGING_DIR/phenotype.hpoa" "$HPOA_URL"

HPO_JSON_URL="$(sed -n 's/^#hpo-version:[[:space:]]*//p' "$STAGING_DIR/phenotype.hpoa" | head -n 1)"
if [[ -z "$HPO_JSON_URL" ]]; then
  echo "phenotype.hpoa did not declare a #hpo-version hp.json URL." >&2
  exit 1
fi
HPO_JSON_URL="${HPO_JSON_URL/#http:/https:}"
python3 - "$HPO_JSON_URL" <<'PY'
import re
import sys

url = sys.argv[1]
pattern = r"https://purl\.obolibrary\.org/obo/hp/releases/\d{4}-\d{2}-\d{2}/hp\.json"
if not re.fullmatch(pattern, url):
    raise SystemExit("Refusing unexpected #hpo-version URL")
PY

echo "Fetching matching HPO ontology..."
curl -fsSL --retry 3 --output "$STAGING_DIR/hp.json" "$HPO_JSON_URL"
python3 "$SCRIPT_DIR/generate_hpo_mapping.py" \
  --hp-json "$STAGING_DIR/hp.json" \
  --output "$STAGING_DIR/phenotype_mapping.json"

download_with_private_url() {
  local source_url="$1"
  local output_path="$2"
  {
    printf 'fail\n'
    printf 'location\n'
    printf 'silent\n'
    printf 'show-error\n'
    printf 'proto = "=https"\n'
    printf 'proto-redir = "=https"\n'
    printf 'connect-timeout = 30\n'
    printf 'max-time = 300\n'
    printf 'retry = 5\n'
    printf 'retry-all-errors\n'
    printf 'retry-delay = 5\n'
    printf 'retry-max-time = 120\n'
    printf 'url = "%s"\n' "$source_url"
    printf 'output = "%s"\n' "$output_path"
  } | curl --config -
}

echo "Fetching authenticated OMIM bulk files..."
for name in genemap2.txt morbidmap.txt mimTitles.txt; do
  echo "  $name"
  download_with_private_url \
    "https://data.omim.org/downloads/$KEY/$name" \
    "$STAGING_DIR/$name"
  sleep 2
done

echo "Fetching public OMIM mim2gene mapping..."
curl -fsSL --retry 3 --output "$STAGING_DIR/mim2gene.txt" \
  "https://www.omim.org/static/omim/data/mim2gene.txt"

python3 "$SCRIPT_DIR/verify_reference_data.py" \
  --data-dir "$STAGING_DIR" \
  --write-manifest \
  --hpoa-url "$HPOA_URL" \
  --hp-json-url "$HPO_JSON_URL"

archive_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
archive_dir="$DATA_DIR/.archive/$archive_stamp"
for name in genemap2.txt morbidmap.txt mim2gene.txt mimTitles.txt phenotype.hpoa hp.json phenotype_mapping.json reference_data_manifest.json; do
  if [[ -e "$DATA_DIR/$name" ]]; then
    mkdir -p "$archive_dir"
    mv "$DATA_DIR/$name" "$archive_dir/$name"
  fi
done

for name in genemap2.txt morbidmap.txt mim2gene.txt mimTitles.txt phenotype.hpoa hp.json phenotype_mapping.json reference_data_manifest.json; do
  mv "$STAGING_DIR/$name" "$DATA_DIR/$name"
done

python3 "$SCRIPT_DIR/verify_reference_data.py" --data-dir "$DATA_DIR"
echo "Reference data installed and verified in $DATA_DIR"
