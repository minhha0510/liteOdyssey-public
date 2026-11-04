#!/usr/bin/env python3
"""Build or verify a credential-free reference-data manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


RUNTIME_FILES = (
    "genemap2.txt",
    "morbidmap.txt",
    "mim2gene.txt",
    "mimTitles.txt",
    "phenotype.hpoa",
    "phenotype_mapping.json",
)
MANIFEST_FILES = RUNTIME_FILES + ("hp.json",)
OMIM_HEADERS = {
    "genemap2.txt": "# Chromosome\tGenomic Position Start",
    "morbidmap.txt": "# Phenotype\tGene/Locus And Other Related Symbols",
    "mimTitles.txt": "# Prefix\tMIM Number\tPreferred Title; symbol",
    "mim2gene.txt": "# MIM Number\tMIM Entry Type",
}


def file_metrics(path: Path) -> dict[str, Any]:
    digest = hashlib.sha256()
    lines = 0
    last = b""
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
            lines += chunk.count(b"\n")
            last = chunk[-1:] if chunk else last
    if path.stat().st_size and last != b"\n":
        lines += 1
    return {"bytes": path.stat().st_size, "lines": lines, "sha256": digest.hexdigest()}


def omim_metadata(path: Path) -> dict[str, str]:
    if path.stat().st_size < 10_000:
        raise ValueError(f"OMIM file is implausibly small: {path.name}")
    header = path.read_bytes()[:8192].decode("utf-8")
    if "<html" in header.lower() or "<!doctype html" in header.lower():
        raise ValueError(f"OMIM response appears to be HTML: {path.name}")
    if OMIM_HEADERS[path.name] not in header:
        raise ValueError(f"Expected OMIM column header missing: {path.name}")
    match = re.search(r"^# Generated: (\d{4}-\d{2}-\d{2})$", header, re.MULTILINE)
    if not match:
        raise ValueError(f"OMIM generated-date header missing: {path.name}")
    date.fromisoformat(match.group(1))
    return {"omim_generated_date": match.group(1)}


def hpo_metadata(data_dir: Path) -> dict[str, Any]:
    hpoa = data_dir / "phenotype.hpoa"
    mapping_path = data_dir / "phenotype_mapping.json"
    version = ""
    hp_json_url = ""
    annotated_ids: set[str] = set()
    with hpoa.open(encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#version:"):
                version = line.split(":", 1)[1].strip()
            elif line.startswith("#hpo-version:"):
                hp_json_url = line.split(":", 1)[1].strip().replace(
                    "http://purl.obolibrary.org", "https://purl.obolibrary.org"
                )
            elif not line.startswith("#") and not line.startswith("database_id"):
                columns = line.rstrip("\n").split("\t")
                if len(columns) > 3 and columns[3].startswith("HP:"):
                    annotated_ids.add(columns[3])

    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict) or len(mapping) < 10000:
        raise ValueError("phenotype_mapping.json is not a complete flat HPO label map")
    invalid = [key for key, value in mapping.items() if not key.startswith("HP:") or not isinstance(value, str)]
    if invalid:
        raise ValueError("phenotype_mapping.json contains invalid entries")
    missing = sorted(annotated_ids - mapping.keys())
    if missing:
        raise ValueError(
            f"phenotype_mapping.json is missing {len(missing)} HPO IDs used by phenotype.hpoa"
        )
    return {
        "release": version,
        "hp_json_url": hp_json_url,
        "mapping_entries": len(mapping),
        "annotated_hpo_ids": len(annotated_ids),
        "missing_annotated_hpo_ids": 0,
    }


def build_manifest(data_dir: Path, hpoa_url: str, hp_json_url: str) -> dict[str, Any]:
    files = {}
    for name in MANIFEST_FILES:
        path = data_dir / name
        if not path.is_file() or path.stat().st_size == 0:
            raise FileNotFoundError(f"Required reference file missing or empty: {name}")
        files[name] = file_metrics(path)
        if name in {"genemap2.txt", "morbidmap.txt", "mimTitles.txt"}:
            files[name].update(omim_metadata(path))
            files[name]["source_host"] = "data.omim.org"
            files[name]["access"] = "licensed-user-download"
        elif name == "mim2gene.txt":
            files[name].update(omim_metadata(path))
            files[name]["source_host"] = "www.omim.org"
            files[name]["source_url"] = "https://www.omim.org/static/omim/data/mim2gene.txt"
            files[name]["access"] = "public-unauthenticated"
        elif name == "phenotype.hpoa":
            files[name]["source_url"] = hpoa_url
        elif name == "hp.json":
            files[name]["source_url"] = hp_json_url
        else:
            files[name]["generated_from"] = "hp.json"

    hpo = hpo_metadata(data_dir)
    if hpo["hp_json_url"] != hp_json_url:
        raise ValueError("Downloaded hp.json URL does not match phenotype.hpoa #hpo-version")
    return {
        "schema_version": 1,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "credential_recorded": False,
        "hpo": hpo,
        "files": files,
    }


def atomic_write(path: Path, payload: dict[str, Any]) -> None:
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False, prefix=f".{path.name}."
    ) as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp_name = handle.name
    os.replace(temp_name, path)


def verify_manifest(data_dir: Path) -> dict[str, Any]:
    manifest_path = data_dir / "reference_data_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("credential_recorded") is not False:
        raise ValueError("Manifest credential boundary is absent or invalid")
    for name in MANIFEST_FILES:
        expected = manifest.get("files", {}).get(name)
        if not expected:
            raise ValueError(f"Manifest entry missing: {name}")
        actual = file_metrics(data_dir / name)
        for field in ("bytes", "lines", "sha256"):
            if actual[field] != expected.get(field):
                raise ValueError(f"Manifest mismatch for {name}: {field}")
        if name in OMIM_HEADERS:
            actual_omim = omim_metadata(data_dir / name)
            if actual_omim["omim_generated_date"] != expected.get("omim_generated_date"):
                raise ValueError(f"Manifest mismatch for {name}: omim_generated_date")
    hpo = hpo_metadata(data_dir)
    for field in ("release", "hp_json_url", "mapping_entries", "annotated_hpo_ids"):
        if hpo[field] != manifest.get("hpo", {}).get(field):
            raise ValueError(f"Manifest mismatch for HPO field: {field}")
    return {"verified": True, "data_dir": str(data_dir), "files": len(MANIFEST_FILES), "hpo": hpo}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--write-manifest", action="store_true")
    parser.add_argument("--hpoa-url")
    parser.add_argument("--hp-json-url")
    args = parser.parse_args()

    if args.write_manifest:
        if not args.hpoa_url or not args.hp_json_url:
            parser.error("--write-manifest requires --hpoa-url and --hp-json-url")
        manifest = build_manifest(args.data_dir, args.hpoa_url, args.hp_json_url)
        atomic_write(args.data_dir / "reference_data_manifest.json", manifest)
    result = verify_manifest(args.data_dir)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
